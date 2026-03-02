from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import re
import subprocess
from typing import Iterable


COMMIT_PATTERN = re.compile(
    r"^(?P<type>[a-zA-Z]+)(\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s+(?P<subject>.+)$"
)
HEAD_RANGE_PATTERN = re.compile(r"^HEAD~(?P<count>\d+)\.\.HEAD$")

TYPE_LABELS = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "docs": "Documentation",
    "refactor": "Refactor",
    "test": "Tests",
    "chore": "Chore",
    "perf": "Performance",
}


@dataclass(frozen=True)
class Commit:
    sha: str
    subject: str
    body: str = ""


@dataclass(frozen=True)
class ParsedCommit:
    sha: str
    type: str
    scope: str | None
    subject: str
    breaking: bool = False


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        text=True,
        capture_output=True,
    )
    return proc.stdout.strip()


def _git_commit_count(repo: Path) -> int:
    return int(_git(repo, "rev-list", "--count", "HEAD"))


def clamp_head_range(rev_range: str, commit_count: int) -> str:
    match = HEAD_RANGE_PATTERN.match(rev_range.strip())
    if not match:
        return rev_range
    if commit_count <= 1:
        return "HEAD"
    requested = int(match.group("count"))
    safe_n = max(1, min(requested, commit_count - 1))
    return f"HEAD~{safe_n}..HEAD"


def get_latest_tag(repo: Path) -> str | None:
    try:
        tag = _git(repo, "describe", "--tags", "--abbrev=0")
        return tag or None
    except Exception:
        return None


def normalize_remote_url(remote: str) -> str | None:
    value = remote.strip()
    if not value:
        return None

    # git@github.com:owner/repo.git -> https://github.com/owner/repo
    m = re.match(r"^git@([^:]+):(.+?)(?:\.git)?$", value)
    if m:
        host, path = m.groups()
        return f"https://{host}/{path}"

    # ssh://git@github.com/owner/repo.git -> https://github.com/owner/repo
    m = re.match(r"^ssh://git@([^/]+)/(.+?)(?:\.git)?$", value)
    if m:
        host, path = m.groups()
        return f"https://{host}/{path}"

    if value.startswith("http://") or value.startswith("https://"):
        return re.sub(r"\.git$", "", value)

    return None


def get_origin_remote_http(repo: Path) -> str | None:
    try:
        raw = _git(repo, "remote", "get-url", "origin")
    except Exception:
        return None
    return normalize_remote_url(raw)


def build_compare_url(remote_http: str | None, base_ref: str | None, head_ref: str = "HEAD") -> str | None:
    if not remote_http or not base_ref:
        return None
    return f"{remote_http}/compare/{base_ref}...{head_ref}"


def choose_rev_range(repo: Path, rev_range: str | None, from_latest_tag: bool) -> tuple[str, str | None]:
    if rev_range:
        base_ref = rev_range.split("..", 1)[0] if ".." in rev_range else None
        return rev_range, base_ref

    if from_latest_tag:
        latest_tag = get_latest_tag(repo)
        if latest_tag:
            return f"{latest_tag}..HEAD", latest_tag

    count = _git_commit_count(repo)
    if count <= 1:
        return "HEAD", None
    n = min(30, count - 1)
    return f"HEAD~{n}..HEAD", f"HEAD~{n}"


def get_git_commits(repo_path: str | Path, rev_range: str) -> list[Commit]:
    repo = Path(repo_path)
    try:
        safe_range = clamp_head_range(rev_range, _git_commit_count(repo))
    except Exception:
        safe_range = rev_range

    cmd = ["git", "-C", str(repo), "log", safe_range, "--pretty=format:%H%x1f%s%x1f%b%x1e"]
    try:
        proc = subprocess.run(cmd, check=True, text=True, capture_output=True)
    except subprocess.CalledProcessError:
        proc = subprocess.run(
            ["git", "-C", str(repo), "log", "HEAD", "--pretty=format:%H%x1f%s%x1f%b%x1e"],
            check=True,
            text=True,
            capture_output=True,
        )

    chunks = [c for c in proc.stdout.split("\x1e") if c.strip()]
    commits: list[Commit] = []
    for chunk in chunks:
        parts = chunk.strip().split("\x1f")
        if len(parts) < 2:
            continue
        commits.append(Commit(
            sha=parts[0].strip(),
            subject=parts[1].strip(),
            body=parts[2].strip() if len(parts) > 2 else "",
        ))
    return commits


def parse_commit_subject(sha: str, subject: str) -> ParsedCommit | None:
    match = COMMIT_PATTERN.match(subject.strip())
    if not match:
        return None
    return ParsedCommit(
        sha=sha,
        type=match.group("type").lower(),
        scope=match.group("scope"),
        subject=match.group("subject").strip(),
        breaking=bool(match.group("breaking")),
    )


def parse_commits(commits: Iterable[Commit]) -> list[ParsedCommit]:
    return [pc for c in commits if (pc := parse_commit_subject(c.sha, c.subject))]


def render_markdown(
    parsed_commits: Iterable[ParsedCommit],
    version: str = "Unreleased",
    release_date: str | None = None,
    compare_url: str | None = None,
    keep_a_changelog: bool = False,
) -> str:
    buckets: dict[str, list[ParsedCommit]] = {}
    others: list[ParsedCommit] = []
    breakings: list[ParsedCommit] = []

    for commit in parsed_commits:
        if commit.breaking:
            breakings.append(commit)
        if commit.type in TYPE_LABELS:
            buckets.setdefault(TYPE_LABELS[commit.type], []).append(commit)
        else:
            others.append(commit)

    date_part = release_date or date.today().isoformat()
    if version.lower() == "unreleased":
        heading = f"## {version}" if not keep_a_changelog else f"## [{version}]"
    else:
        heading = f"## {version} ({date_part})" if not keep_a_changelog else f"## [{version}] - {date_part}"

    lines: list[str] = [heading, ""]

    if breakings:
        lines.append("### Breaking Changes")
        for item in breakings:
            scope_prefix = f"**{item.scope}**: " if item.scope else ""
            lines.append(f"- {scope_prefix}{item.subject} (`{item.sha[:7]}`)")
        lines.append("")

    for label in TYPE_LABELS.values():
        items = buckets.get(label, [])
        if not items:
            continue
        lines.append(f"### {label}")
        for item in items:
            scope_prefix = f"**{item.scope}**: " if item.scope else ""
            lines.append(f"- {scope_prefix}{item.subject} (`{item.sha[:7]}`)")
        lines.append("")

    if others:
        lines.append("### Others")
        for item in others:
            scope_prefix = f"**{item.scope}**: " if item.scope else ""
            lines.append(f"- {item.type}: {scope_prefix}{item.subject} (`{item.sha[:7]}`)")
        lines.append("")

    if len(lines) == 2:
        lines.extend(["- No conventional commits found.", ""])

    if compare_url:
        lines.append(f"_Compare: {compare_url}_")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def build_changelog(
    repo_path: str | Path,
    rev_range: str | None,
    version: str,
    release_date: str | None = None,
    from_latest_tag: bool = False,
    keep_a_changelog: bool = False,
) -> str:
    repo = Path(repo_path)
    effective_range, base_ref = choose_rev_range(repo, rev_range, from_latest_tag=from_latest_tag)
    commits = get_git_commits(repo_path=repo, rev_range=effective_range)
    parsed = parse_commits(commits)
    compare_url = build_compare_url(get_origin_remote_http(repo), base_ref)
    return render_markdown(
        parsed,
        version=version,
        release_date=release_date,
        compare_url=compare_url,
        keep_a_changelog=keep_a_changelog,
    )
