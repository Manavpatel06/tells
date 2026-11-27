from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from tells.config import THIN_SAMPLE_THRESHOLD
from tells.geometry import cluster_points
from tells.stats import wilson


def _rate(successes: int, trials: int) -> dict[str, Any]:
    low, high = wilson(successes, trials)
    return {
        "count": successes,
        "n": trials,
        "percentage": round(100 * successes / trials, 1) if trials else 0.0,
        "wilson_90": [round(100 * low, 1), round(100 * high, 1)],
        "thin_sample": trials < THIN_SAMPLE_THRESHOLD,
    }


def _is_operator(weapon: Any) -> bool:
    return str(weapon or "").casefold().replace(" ", "") in {"operator", "op"}


def all_map_operator_profiles(
    aggregates: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    teams: dict[str, dict[str, Any]] = {}
    for aggregate in aggregates:
        team = aggregate.get("team")
        map_data = aggregate.get("map")
        sides = aggregate.get("sides")
        if not isinstance(team, Mapping) or not isinstance(map_data, Mapping) or not isinstance(sides, Mapping):
            continue
        team_slug = str(team.get("slug", ""))
        if not team_slug:
            continue
        profile = teams.setdefault(
            team_slug,
            {
                "team": {"name": team.get("name", "Unknown team"), "slug": team_slug},
                "games": 0,
                "maps": set(),
                "sides": {
                    side: {"kills": 0, "first_kills": 0, "players": {}}
                    for side in ("attack", "defense")
                },
            },
        )
        map_name = str(map_data.get("name", "Unknown map"))
        map_slug = str(map_data.get("slug", ""))
        profile["games"] += int(aggregate.get("games", 0))
        profile["maps"].add(map_slug)
        for side in ("attack", "defense"):
            side_data = sides.get(side)
            if not isinstance(side_data, Mapping):
                continue
            operator = side_data.get("operator")
            if not isinstance(operator, Mapping):
                continue
            team_side = profile["sides"][side]
            team_side["kills"] += int(operator.get("kills", 0))
            team_side["first_kills"] += int(operator.get("first_kills", 0))
            players = operator.get("players", [])
            if not isinstance(players, Sequence):
                continue
            for player in players:
                if not isinstance(player, Mapping):
                    continue
                name = str(player.get("name", "Unknown player"))
                player_summary = team_side["players"].setdefault(
                    name,
                    {
                        "name": name,
                        "kills": 0,
                        "first_kills": 0,
                        "rounds_played": 0,
                        "map_counts": {},
                    },
                )
                kills = int(player.get("kills", 0))
                first_kills = int(player.get("first_kills", 0))
                player_summary["kills"] += kills
                player_summary["first_kills"] += first_kills
                player_summary["rounds_played"] += int(player.get("rounds_played", 0))
                map_counts = player_summary["map_counts"]
                map_counts[map_slug] = {
                    "name": map_name,
                    "slug": map_slug,
                    "kills": kills,
                    "first_kills": first_kills,
                }

    result: dict[str, dict[str, Any]] = {}
    for team_slug, team_profile in teams.items():
        side_profiles: dict[str, dict[str, Any]] = {}
        for side, side_data in team_profile["sides"].items():
            total_kills = side_data["kills"]
            players = []
            for player in side_data["players"].values():
                low, high = wilson(player["kills"], total_kills)
                players.append(
                    {
                        **player,
                        "share_percentage": round(100 * player["kills"] / total_kills, 1)
                        if total_kills
                        else 0.0,
                        "share_wilson_90": [round(100 * low, 1), round(100 * high, 1)],
                        "operator_kills_n": total_kills,
                        "thin_sample": total_kills < THIN_SAMPLE_THRESHOLD,
                        "map_counts": sorted(
                            player["map_counts"].values(),
                            key=lambda item: item["name"].casefold(),
                        ),
                    }
                )
            side_profiles[side] = {
                "kills": total_kills,
                "first_kills": side_data["first_kills"],
                "players": sorted(players, key=lambda item: (-item["kills"], item["name"])),
                "spots": [],
            }
        result[team_slug] = {
            "team": team_profile["team"],
            "games": team_profile["games"],
            "maps": len(team_profile["maps"]),
            "sides": side_profiles,
        }
    return result


def operator_profile(
    kills: Sequence[Mapping[str, Any]],
    players_by_game: Mapping[str, Sequence[tuple[str, str, str]]],
    team_rounds: Mapping[str, Sequence[tuple[str, int, str]]],
    team_id: str,
    game_ids: set[str],
    player_names: Mapping[str, str],
    round_context: Mapping[tuple[str, int, str], tuple[str, str]],
) -> dict[str, dict[str, Any]]:
    profiles: dict[str, dict[str, Any]] = {}
    team_players = {
        game_id: {player_id for player_id, _, _ in players}
        for game_id, players in players_by_game.items()
    }
    for side in ("attack", "defense"):
        selected: list[Mapping[str, Any]] = []
        for kill in kills:
            game_id = str(kill.get("game_id", ""))
            if game_id not in game_ids:
                continue
            if not _is_operator(kill.get("weapon")):
                continue
            try:
                round_no = int(kill["round_no"])
            except (KeyError, TypeError, ValueError):
                continue
            killer_id = str(kill.get("killer_id", ""))
            killer_team = str(kill.get("killer_team_id") or "")
            if not killer_team and killer_id in team_players.get(game_id, set()):
                killer_team = team_id
            if killer_team != team_id:
                continue
            observed_side = kill.get("side") or round_context.get(
                (game_id, round_no, team_id), (None, "unknown")
            )[0]
            if str(observed_side or "").casefold() == side:
                selected.append(kill)

        player_kills: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
        for kill in selected:
            player_kills[str(kill.get("killer_id", ""))].append(kill)
        player_rounds: Counter[str] = Counter()
        for game_id, round_no, _ in team_rounds.get(team_id, []):
            if game_id not in game_ids:
                continue
            for player_id, _, _ in players_by_game.get(game_id, []):
                if round_context.get((game_id, round_no, team_id), (None,))[0] == side:
                    player_rounds[player_id] += 1

        total_kills = len(selected)
        players = []
        for player_id, player_events in player_kills.items():
            first_kills = sum(bool(kill.get("first_kill")) for kill in player_events)
            share = _rate(len(player_events), total_kills)
            players.append(
                {
                    "name": player_names.get(player_id, "Unknown player"),
                    "kills": len(player_events),
                    "first_kills": first_kills,
                    "share_percentage": share["percentage"],
                    "share_wilson_90": share["wilson_90"],
                    "operator_kills_n": share["n"],
                    "rounds_played": player_rounds.get(player_id, 0),
                    "thin_sample": share["thin_sample"],
                }
            )

        spots: list[dict[str, Any]] = []
        rows: list[tuple[float, float, int]] = []
        for kill in selected:
            position = kill.get("killer_xy")
            if isinstance(position, (list, tuple)) and len(position) >= 2:
                try:
                    rows.append(
                        (
                            float(position[0]),
                            float(position[1]),
                            int(bool(kill.get("first_kill"))),
                        )
                    )
                except (TypeError, ValueError):
                    continue
        for component in cluster_points([(x, y) for x, y, _ in rows], 600):
            cluster = [rows[index] for index in component]
            if len(cluster) < 3:
                continue
            spots.append(
                {
                    "x": round(sum(item[0] for item in cluster) / len(cluster), 1),
                    "y": round(sum(item[1] for item in cluster) / len(cluster), 1),
                    "kills": len(cluster),
                    "first_kills": sum(item[2] for item in cluster),
                }
            )
        profiles[side] = {
            "kills": total_kills,
            "first_kills": sum(bool(kill.get("first_kill")) for kill in selected),
            "players": sorted(players, key=lambda item: (-item["kills"], item["name"]))[:20],
            "spots": sorted(spots, key=lambda item: -item["kills"])[:100],
        }
    return profiles