import os
from pathlib import Path

from tells.aggregation_cache import (
    aggregate_fingerprint,
    load_aggregate_cache,
    save_aggregate_cache,
)


def test_aggregate_cache_uses_source_metadata_and_round_trips(tmp_path: Path) -> None:
    source = tmp_path / "synthetic-input.csv"
    source.write_text("synthetic input\n", encoding="utf-8")
    cache_dir = tmp_path / "cache"
    fingerprint = aggregate_fingerprint([source], {"team": "Synthetic"})
    static_data = {
        "team_maps": [{"team": {"name": "Synthetic"}, "games": 4}],
        "all_maps": {},
    }

    save_aggregate_cache(static_data, fingerprint, cache_dir)

    assert load_aggregate_cache(fingerprint, cache_dir) == static_data
    original = source.stat()
    os.utime(source, ns=(original.st_atime_ns, original.st_mtime_ns + 1_000_000))
    changed = aggregate_fingerprint([source], {"team": "Synthetic"})
    assert changed != fingerprint
    assert load_aggregate_cache(changed, cache_dir) is None