from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tells.config import STL_DATA_DIR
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
    series_id: str, data_dir: str | Path | None = None
) -> dict[str, CastGeo]:
    root = Path(data_dir) if data_dir is not None else STL_DATA_DIR
    path = root / "val-ability-supplements" / f"{series_id}.jsonl.zst"
    if not path.exists():
        return {}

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
    return casts