import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from tells.geometry import cluster_points
from tells.stats import wilson


def _rate(successes: int, trials: int) -> dict[str, Any]:
    low, high = wilson(successes, trials)
    return {
        "count": successes,
        "n": trials,
        "percentage": round(100 * successes / trials, 1) if trials else 0.0,
        "wilson_90": [round(100 * low, 1), round(100 * high, 1)],
        "thin_sample": trials < 8,
    }


def _quantile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _zone(
    x: float,
    y: float,
    bounds: tuple[float, float, float, float] | None,
) -> str:
    if bounds is None:
        return "unmapped"
    centre_x = (bounds[0] + bounds[2]) / 2
    centre_y = (bounds[1] + bounds[3]) / 2
    angle = math.degrees(math.atan2(y - centre_y, x - centre_x))
    directions = (
        "east",
        "north-east",
        "north",
        "north-west",
        "west",
        "south-west",
        "south",
        "south-east",
    )
    return directions[math.floor((angle + 22.5) / 45) % 8]


def site_hits(
    plants: Sequence[Mapping[str, Any]],
    team_id: str,
    round_context: Mapping[tuple[str, int, str], tuple[str, str]],
    bounds: tuple[float, float, float, float] | None,
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    positioned: list[tuple[float, float, Mapping[str, Any]]] = []
    for plant in plants:
        position = plant.get("xy")
        if isinstance(position, (list, tuple)) and len(position) >= 2:
            try:
                positioned.append((float(position[0]), float(position[1]), plant))
            except (TypeError, ValueError):
                continue

    clusters = cluster_points([(x, y) for x, y, _ in positioned], 1500)
    site_for_plant: dict[int, str] = {}
    site_centres: dict[str, tuple[float, float]] = {}
    site_plant_counts: Counter[str] = Counter()
    zone_counts: Counter[str] = Counter()
    for component in clusters:
        if len(component) < 10:
            continue
        centre_x = sum(positioned[index][0] for index in component) / len(component)
        centre_y = sum(positioned[index][1] for index in component) / len(component)
        zone = _zone(centre_x, centre_y, bounds)
        zone_counts[zone] += 1
        suffix = f" {zone_counts[zone]}" if zone_counts[zone] > 1 else ""
        label = f"{zone} site{suffix}"
        site_centres[label] = (centre_x, centre_y)
        site_plant_counts[label] = len(component)
        for index in component:
            site_for_plant[index] = label

    plants_by_round: dict[tuple[str, int], list[str]] = defaultdict(list)
    planted_rounds: set[tuple[str, int]] = set()
    plant_times: dict[tuple[str, str], list[float]] = defaultdict(list)
    for index, (_, _, plant) in enumerate(positioned):
        if str(plant.get("team_id") or "") != team_id:
            continue
        try:
            round_no = int(plant["round_no"])
        except (KeyError, TypeError, ValueError):
            continue
        game_id = str(plant.get("game_id", ""))
        site = site_for_plant.get(index)
        context = round_context.get((game_id, round_no, team_id))
        if context is None or context[0] != "attack":
            continue
        planted_rounds.add((game_id, round_no))
        if site is None:
            continue
        category = context[1]
        plants_by_round[(game_id, round_no)].append(site)
        try:
            plant_times[(category, site)].append(float(plant.get("t")))
        except (TypeError, ValueError):
            pass

    attacks: dict[str, set[tuple[str, int]]] = defaultdict(set)
    for (game_id, round_no, current_team_id), (side, category) in round_context.items():
        if current_team_id == team_id and side == "attack":
            attacks[category].add((game_id, round_no))

    results: dict[str, dict[str, Any]] = {}
    for category, rounds in attacks.items():
        round_site_counts: Counter[str] = Counter()
        for round_key in rounds:
            round_site_counts.update(set(plants_by_round.get(round_key, [])))
        site_results = []
        for site, count in round_site_counts.most_common():
            centre_x, centre_y = site_centres[site]
            rate = _rate(count, len(rounds))
            times = plant_times[(category, site)]
            site_results.append(
                {
                    "site": site,
                    "x": round(centre_x, 1),
                    "y": round(centre_y, 1),
                    "count": count,
                    "n": len(rounds),
                    "percentage": rate["percentage"],
                    "wilson_90": rate["wilson_90"],
                    "thin_sample": rate["thin_sample"],
                    "median_plant_time": round(_quantile(times, 0.5), 1) if times else None,
                }
            )
        planted = sum(1 for round_key in rounds if round_key in planted_rounds)
        results[category] = {
            "rounds": len(rounds),
            "planted": planted,
            "no_plant": len(rounds) - planted,
            "sites": site_results[:20],
        }

    for category in ("pistol", "eco", "half", "full", "unknown"):
        results.setdefault(
            category, {"rounds": 0, "planted": 0, "no_plant": 0, "sites": []}
        )
    locations = [
        {
            "site": site,
            "x": round(centre[0], 1),
            "y": round(centre[1], 1),
            "plants": site_plant_counts[site],
        }
        for site, centre in site_centres.items()
    ]
    return {"attack": [dict(round_type=kind, **value) for kind, value in results.items()]}, locations