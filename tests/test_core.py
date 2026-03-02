from changelog_ai.core import (
    Commit,
    build_compare_url,
    clamp_head_range,
    normalize_remote_url,
    parse_commits,
    render_markdown,
)


def test_render_markdown_groups_types_and_scope() -> None:
    commits = [
        Commit(sha="a" * 40, subject="feat(ui): add release card"),
        Commit(sha="b" * 40, subject="fix: avoid empty changelog crash"),
        Commit(sha="c" * 40, subject="docs: update usage docs"),
    ]

    parsed = parse_commits(commits)
    md = render_markdown(parsed, version="0.1.0", release_date="2026-03-02")

    assert "## 0.1.0 (2026-03-02)" in md
    assert "### Features" in md
    assert "**ui**: add release card" in md
    assert "### Bug Fixes" in md
    assert "avoid empty changelog crash" in md
    assert "### Documentation" in md


def test_render_markdown_empty() -> None:
    md = render_markdown([], version="Unreleased")
    assert "No conventional commits found" in md


def test_clamp_head_range() -> None:
    assert clamp_head_range("HEAD~20..HEAD", commit_count=3) == "HEAD~2..HEAD"
    assert clamp_head_range("HEAD~1..HEAD", commit_count=1) == "HEAD"
    assert clamp_head_range("v1.0.0..HEAD", commit_count=3) == "v1.0.0..HEAD"


def test_remote_and_compare_url() -> None:
    assert normalize_remote_url("git@github.com:acme/proj.git") == "https://github.com/acme/proj"
    assert normalize_remote_url("https://github.com/acme/proj.git") == "https://github.com/acme/proj"
    assert build_compare_url("https://github.com/acme/proj", "v1.0.0") == "https://github.com/acme/proj/compare/v1.0.0...HEAD"
