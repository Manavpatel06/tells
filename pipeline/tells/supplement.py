import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tells.config import CACHE_DIR, STL_DATA_DIR
from tells.io import read_jsonl_zst


@dataclass(frozen=True)
class CastGeo:
    x: float
    y: float
    z: float
    view_x: float
    view_y: float
    view_z: float
    quality: str


def load_casts(
    series_id: str,
    data_dir: str | Path | None = None,
    cache_dir: str | Path | None = None,
) -> dict[str, CastGeo]:
    root = Path(data_dir) if data_dir is not None else STL_DATA_DIR
    path = root / "val-ability-supplements" / f"{series_id}.jsonl.zst"
    if not path.exists():
        return {}

    cache_root = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    cache_path = cache_root / "supplements" / f"{series_id}.json"
    source_mtime = path.stat().st_mtime_ns
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if (
                cached.get("cache_version") == 1
                and cached.get("source_mtime_ns") == source_mtime
                and isinstance(cached.get("casts"), dict)
            ):
                return {
                    event_id: CastGeo(**values)
                    for event_id, values in cached["casts"].items()
                }
        except (AttributeError, OSError, TypeError, ValueError):
            pass

    casts: dict[str, CastGeo] = {}
    for record in read_jsonl_zst(path):
        event_id = record.get("grid_event_id")
        interpolated = record.get("interpolated") or {}
        position = interpolated.get("position") or {}
        view = interpolated.get("view") or {}
        if not event_id or not all(key in position for key in ("x", "y", "z")):
            continue
        if not all(key in view for key in ("x", "y", "z")):
            continue
        try:
            casts[str(event_id)] = CastGeo(
                float(position["x"]),
                float(position["y"]),
                float(position["z"]),
                float(view["x"]),
                float(view["y"]),
                float(view["z"]),
                str(record.get("quality", "")),
            )
        except (TypeError, ValueError):
            continue
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "cache_version": 1,
                "source_mtime_ns": source_mtime,
                "casts": {event_id: vars(cast) for event_id, cast in casts.items()},
            },
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    return casts