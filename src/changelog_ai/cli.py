from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import build_changelog


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="changelog-ai",
        description="Generate changelog markdown from conventional commits.",
    )
    parser.add_argument("--repo", default=".", help="Target git repository path (default: current directory)")
    parser.add_argument("--range", default="", help="Git revision range (e.g. v1.0.0..HEAD)")
    parser.add_argument("--from-latest-tag", action="store_true", help="Auto use <latest-tag>..HEAD when --range is omitted")
    parser.add_argument("--version", default="Unreleased", help="Version heading in markdown")
    parser.add_argument("--date", default="", help="Release date (YYYY-MM-DD). Default: today")
    parser.add_argument("--keep-a-changelog", action="store_true", help="Use Keep a Changelog heading format")
    parser.add_argument("--output", default="", help="Output markdown file path, prints to stdout when omitted")
    parser.add_argument("--append-to", default="", help="Prepend generated section to an existing CHANGELOG file")
    return parser


def _prepend_section(path: Path, section: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        merged = section.rstrip() + "\n\n" + existing.lstrip()
    else:
        merged = section
    path.write_text(merged, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        markdown = build_changelog(
            repo_path=args.repo,
            rev_range=args.range or None,
            version=args.version,
            release_date=args.date or None,
            from_latest_tag=args.from_latest_tag,
            keep_a_changelog=args.keep_a_changelog,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.append_to:
        _prepend_section(Path(args.append_to), markdown)
    elif args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
