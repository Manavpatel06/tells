import argparse
from collections.abc import Sequence

from tells.cache import build_series_cache
from tells.io import load_series_index


def _positive_int(value: str) -> int:
    limit = int(value)
    if limit < 1:
        raise argparse.ArgumentTypeError("limit must be at least 1")
    return limit


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tells")
    subparsers = parser.add_subparsers(dest="command", required=True)
    cache_parser = subparsers.add_parser("cache", help="build per-series caches")
    cache_parser.add_argument("--event", required=True)
    cache_parser.add_argument("--limit", type=_positive_int)
    args = parser.parse_args(argv)

    matching = [
        row
        for row in load_series_index()
        if args.event.casefold() in row.get("event", "").casefold()
    ]
    if args.limit is not None:
        matching = matching[: args.limit]
    for series in matching:
        result = build_series_cache(series["series_id"])
        print(
            f"{series['series_id']}: rounds={len(result['round_starts'])} "
            f"casts={len(result['ability_casts'])} kills={len(result['kills'])} "
            f"plants={len(result['plants'])}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())