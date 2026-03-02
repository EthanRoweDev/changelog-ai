from changelog_ai.cli import build_parser


def test_parser_defaults() -> None:
    parser = build_parser()
    args = parser.parse_args([])
    assert args.repo == "."
    assert args.range == ""
    assert args.version == "Unreleased"
    assert args.from_latest_tag is False
