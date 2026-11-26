import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from tells.config import CACHE_DIR, STL_DATA_DIR
from tells.io import load_series_index, read_jsonl_zst
from tells.timeline import AbilityCast, Kill, Plant, RoundEnd, RoundStart, timeline


def _record_groups(records: list[Any]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {
        "round_starts": [],
        "ability_casts": [],
        "kills": [],
        "plants": [],
        "round_ends": [],
    }
    record_keys = {
        RoundStart: "round_starts",
        AbilityCast: "ability_casts",
        Kill: "kills",
        Plant: "plants",
        RoundEnd: "round_ends",
    }
    for record in records:
        groups[record_keys[type(record)]].append(asdict(record))
    return groups


def _cached_records(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_series_cache(
    series_id: str,
    data_dir: str | Path | None = None,
    cache_dir: str | Path | None = None,
) -> dict[str, Any]:
    root = Path(data_dir) if data_dir is not None else STL_DATA_DIR
    cache_root = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    series = next(
        (row for row in load_series_index(root) if row.get("series_id") == str(series_id)),
        None,
    )
    if series is None:
        raise ValueError(f"Series {series_id} is not in the VALORANT series index")

    feed_path = root / series["file"]
    cache_path = cache_root / "series" / f"{series_id}.json"
    if cache_path.exists() and cache_path.stat().st_mtime_ns >= feed_path.stat().st_mtime_ns:
        return _cached_records(cache_path)

    records = list(timeline(read_jsonl_zst(feed_path)))
    result: dict[str, Any] = {"series_id": str(series_id), **_record_groups(records)}
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(result, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )
    return _cached_records(cache_path)