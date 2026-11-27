import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

_CACHE_VERSION = 2


def aggregate_fingerprint(
    source_paths: Sequence[str | Path], options: Mapping[str, Any]
) -> str:
    sources = []
    for raw_path in source_paths:
        path = Path(raw_path)
        try:
            stat = path.stat()
            sources.append((str(path.resolve()), stat.st_mtime_ns, stat.st_size))
        except OSError:
            sources.append((str(path.resolve()), None, None))
    payload = json.dumps(
        {"version": _CACHE_VERSION, "options": options, "sources": sources},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_aggregate_cache(
    fingerprint: str, cache_dir: str | Path
) -> dict[str, Any] | None:
    path = Path(cache_dir) / "aggregates" / f"{fingerprint}.json"
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return None
    if (
        not isinstance(payload, dict)
        or payload.get("cache_version") != _CACHE_VERSION
        or payload.get("fingerprint") != fingerprint
        or not isinstance(payload.get("static_data"), dict)
        or not isinstance(payload["static_data"].get("team_maps"), list)
        or not isinstance(payload["static_data"].get("all_maps"), dict)
    ):
        return None
    return payload["static_data"]


def save_aggregate_cache(
    static_data: Mapping[str, Any], fingerprint: str, cache_dir: str | Path
) -> None:
    path = Path(cache_dir) / "aggregates" / f"{fingerprint}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "cache_version": _CACHE_VERSION,
                "fingerprint": fingerprint,
                "static_data": static_data,
            },
            separators=(",", ":"),
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )