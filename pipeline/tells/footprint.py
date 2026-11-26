from collections.abc import Mapping, Sequence
from typing import Any

from tells.supplement import CastGeo


def player_positions(
    groups: Mapping[str, Sequence[Mapping[str, Any]]],
    casts_by_series: Mapping[str, Mapping[str, CastGeo]],
    game_to_series: Mapping[str, str],
) -> list[tuple[float, float]]:
    positions: list[tuple[float, float]] = []
    for key in ("kills", "plants"):
        for record in groups[key]:
            position_keys = ("killer_xy", "victim_xy") if key == "kills" else ("xy",)
            for position_key in position_keys:
                position = record.get(position_key)
                if isinstance(position, (list, tuple)) and len(position) >= 2:
                    try:
                        positions.append((float(position[0]), float(position[1])))
                    except (TypeError, ValueError):
                        continue
    for record in groups["ability_casts"]:
        game_id = str(record.get("game_id", ""))
        series_id = game_to_series.get(game_id)
        event_id = record.get("event_id")
        if event_id is None or series_id is None:
            continue
        geo = casts_by_series.get(series_id, {}).get(str(event_id))
        if geo is not None:
            positions.append((geo.x, geo.y))
    return positions