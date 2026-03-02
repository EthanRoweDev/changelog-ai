# changelog-ai

Generate release-ready changelog markdown from conventional commits.

## Features

- Conventional Commit parsing (`feat/fix/docs/refactor/test/chore/perf`)
- Breaking change detection (`feat!:` / `fix(scope)!:`)
- Auto range by latest tag (`--from-latest-tag`)
- Safe fallback for shallow repos / short histories
- Optional compare link (auto from `origin` remote)
- Direct append to existing `CHANGELOG.md`

## Quick Start

```bash
cd /root/projects/changelog-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

Generate from latest tag to HEAD:

```bash
python3 -m changelog_ai --repo /path/to/repo --from-latest-tag --version 1.2.0 --date 2026-03-02
```

Generate from custom range and prepend to `CHANGELOG.md`:

```bash
python3 -m changelog_ai --repo /path/to/repo --range v1.1.0..HEAD --version 1.2.0 --append-to /path/to/repo/CHANGELOG.md
```

Keep a Changelog style heading:

```bash
python3 -m changelog_ai --repo /path/to/repo --from-latest-tag --version 1.2.0 --keep-a-changelog
```
