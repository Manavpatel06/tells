import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from tells.config import (
    EARLY_WINDOW_SECONDS,
    HABIT_MIN_ROUNDS,
    OCCASIONAL_THRESHOLD,
    THIN_SAMPLE_THRESHOLD,
)
from tells.geometry import cluster_aim_points
from tells.stats import wilson
from tells.supplement import CastGeo


def _value(row: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def _rate(successes: int, trials: int) -> dict[str, Any]:
    low, high = wilson(successes, trials)
    return {
        "count": successes,
        "n": trials,
        "percentage": round(100 * successes / trials, 1) if trials else 0.0,
        "wilson_90": [round(100 * low, 1), round(100 * high, 1)],
        "thin_sample": trials < THIN_SAMPLE_THRESHOLD,
    }


def _quantile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def split_timing_gaps(
    component: Sequence[int], observations: Sequence[Mapping[str, Any]], gap_seconds: float = 4.0
) -> list[list[int]]:
    ordered = sorted(component, key=lambda index: (float(observations[index]["t"]), index))
    groups: list[list[int]] = []
    current: list[int] = []
    previous_time: float | None = None
    for index in ordered:
        elapsed = float(observations[index]["t"])
        if current and previous_time is not None and elapsed - previous_time > gap_seconds:
            groups.append(current)
            current = []
        current.append(index)
        previous_time = elapsed
    if current:
        groups.append(current)
    return groups


def utility_habits(
    casts: Sequence[Mapping[str, Any]],
    casts_by_series: Mapping[str, Mapping[str, CastGeo]],
    game_to_series: Mapping[str, str],
    rosters: Mapping[tuple[str, str], Mapping[str, Any]],
    player_names: Mapping[str, str],
    round_context: Mapping[tuple[str, int, str], tuple[str, str]],
    team_id: str,
    side_rounds: Mapping[str, int],
    round_type_rounds: Mapping[str, Mapping[str, int]] | None = None,
    minimum_rounds: int = HABIT_MIN_ROUNDS,
    round_type_filter: str | None = None,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for cast in casts:
        game_id = str(cast.get("game_id", ""))
        event_id = cast.get("event_id")
        if not event_id:
            continue
        try:
            round_no = int(cast["round_no"])
            elapsed = float(cast["t"])
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 <= elapsed <= EARLY_WINDOW_SECONDS:
            continue
        player_id = str(cast.get("player_id", ""))
        roster = rosters.get((game_id, player_id), {})
        current_team_id = str(
            cast.get("team_id")
            or _value(roster, "team_id", "teamId")
            or ""
        )
        if current_team_id != team_id:
            continue
        context = round_context.get((game_id, round_no, team_id))
        if context is None:
            continue
        side = cast.get("side") or context[0]
        if not side:
            continue
        round_type = context[1]
        if round_type_filter is not None and round_type != round_type_filter:
            continue
        series_id = game_to_series.get(game_id)
        geo = casts_by_series.get(series_id or "", {}).get(str(event_id))
        if geo is None or geo.quality.casefold() != "ok":
            continue
        if math.hypot(geo.view_x, geo.view_y) == 0:
            continue
        agent = str(
            _value(roster, "character_name", "agent", "characterName") or "Unknown agent"
        )
        ability = str(cast.get("ability") or "Unknown ability")
        normalized_side = str(side).casefold()
        grouped[(normalized_side, agent, ability)].append(
            {
                "game_id": game_id,
                "round_no": round_no,
                "player": player_names.get(player_id, "Unknown player"),
                "x": geo.x,
                "y": geo.y,
                "view_x": geo.view_x,
                "view_y": geo.view_y,
                "t": elapsed,
                "round_type": round_type,
            }
        )

    summaries: list[dict[str, Any]] = []
    for (side, agent, ability), observations in grouped.items():
        points = [
            (item["x"], item["y"], item["view_x"], item["view_y"])
            for item in observations
        ]
        for component in cluster_aim_points(points, 500, 30):
            for timed_component in split_timing_gaps(component, observations):
                cluster = [observations[index] for index in timed_component]
                rounds = {(item["game_id"], item["round_no"]) for item in cluster}
                if len(rounds) < minimum_rounds:
                    continue
                times = [item["t"] for item in cluster]
                mean_x = sum(item["x"] for item in cluster) / len(cluster)
                mean_y = sum(item["y"] for item in cluster) / len(cluster)
                aim_x = sum(
                    item["view_x"] / math.hypot(item["view_x"], item["view_y"])
                    for item in cluster
                )
                aim_y = sum(
                    item["view_y"] / math.hypot(item["view_x"], item["view_y"])
                    for item in cluster
                )
                aim_length = math.hypot(aim_x, aim_y) or 1
                contributors = Counter(item["player"] for item in cluster)
                side_type_rounds = (round_type_rounds or {}).get(side, {})
                round_type_counts: dict[str, dict[str, Any]] = {}
                for round_type in ("pistol", "eco", "half", "full"):
                    type_rounds = {
                        (item["game_id"], item["round_no"])
                        for item in cluster
                        if item["round_type"] == round_type
                    }
                    type_rate = _rate(
                        len(type_rounds), side_type_rounds.get(round_type, 0)
                    )
                    round_type_counts[round_type] = {
                        "k": type_rate["count"],
                        "n": type_rate["n"],
                        "percentage": type_rate["percentage"],
                        "wilson_90": type_rate["wilson_90"],
                        "thin_sample": type_rate["thin_sample"],
                    }
                habit_round_count = len(rounds)
                habit_rounds_n = side_rounds.get(side, 0)
                if round_type_filter is not None:
                    habit_rounds_n = side_type_rounds.get(round_type_filter, 0)
                rate = _rate(habit_round_count, habit_rounds_n)
                summaries.append(
                    {
                        "side": side,
                        "agent": agent,
                        "ability": ability,
                        "x": round(mean_x, 1),
                        "y": round(mean_y, 1),
                        "aim": [round(aim_x / aim_length, 3), round(aim_y / aim_length, 3)],
                        "casts": len(cluster),
                        "rounds": rate["count"],
                        "n": rate["n"],
                        "percentage": rate["percentage"],
                        "wilson_90": rate["wilson_90"],
                        "thin_sample": rate["thin_sample"],
                        "round_type_counts": round_type_counts,
                        "occasional": bool(
                            rate["n"] and rate["count"] / rate["n"] < OCCASIONAL_THRESHOLD
                        ),
                        "timing": {
                            "q1": round(_quantile(times, 0.25), 1),
                            "median": round(_quantile(times, 0.5), 1),
                            "q3": round(_quantile(times, 0.75), 1),
                        },
                        "players": [
                            {"name": name, "casts": count}
                            for name, count in contributors.most_common(20)
                        ],
                    }
                )
    return sorted(
        summaries,
        key=lambda item: (-item["rounds"], item["agent"], item["ability"]),
    )[:200]