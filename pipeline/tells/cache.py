import json
from collections.abc import Iterator, Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from tells.config import CACHE_DIR, STL_DATA_DIR
from tells.io import load_series_index, read_jsonl_zst
from tells.timeline import AbilityCast, Kill, Plant, RoundEnd, RoundStart, timeline

_CACHE_VERSION = 5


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


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _game_bounds(envelope: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for event in envelope.get("events", []):
        if not isinstance(event, Mapping):
            continue
        snapshots: list[Mapping[str, Any]] = []
        for state_key in ("seriesStateDelta", "seriesState"):
            state = _mapping(event.get(state_key))
            games = state.get("games")
            if isinstance(games, Mapping):
                snapshots.extend(_mapping(game) for game in games.values())
            elif isinstance(games, list):
                snapshots.extend(_mapping(game) for game in games)
        for participant_key in ("actor", "target"):
            participant = _mapping(event.get(participant_key))
            for state_key in ("state", "stateDelta"):
                state = _mapping(participant.get(state_key))
                game = _mapping(state.get("game"))
                if game:
                    snapshots.append(game)
        for game in snapshots:
            game_id = game.get("id") or game.get("gameId")
            game_map = _mapping(game.get("map"))
            bounds = _mapping(game_map.get("bounds"))
            if game_id is not None and bounds:
                found[str(game_id)] = dict(bounds)
    return found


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
        cached = _cached_records(cache_path)
        if cached.get("cache_version") == _CACHE_VERSION:
            return cached

    bounds_by_game: dict[str, dict[str, Any]] = {}

    def envelopes_with_bounds() -> Iterator[dict[str, Any]]:
        for envelope in read_jsonl_zst(feed_path):
            bounds_by_game.update(_game_bounds(envelope))
            yield envelope

    records = list(timeline(envelopes_with_bounds()))
    result: dict[str, Any] = {
        "cache_version": _CACHE_VERSION,
        "series_id": str(series_id),
        "bounds_by_game": bounds_by_game,
        **_record_groups(records),
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(result, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )
    return _cached_records(cache_path)