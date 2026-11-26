import json

from tells.aggregate import aggregate_team_map, build_static_data, write_static_data
from tells.geometry import cluster_aim_points, cluster_points, footprint_grid
from tells.operator_profile import operator_profile
from tells.round_type import classify_round
from tells.stats import wilson, wilson_interval
from tells.supplement import CastGeo


def test_round_types_and_wilson_interval() -> None:
    assert classify_round(1, 1000) == "pistol"
    assert classify_round(13, 4200) == "pistol"
    assert classify_round(2, 1999) == "eco"
    assert classify_round(2, 2000) == "half"
    assert classify_round(2, 3900) == "full"
    assert classify_round(2, None) == "unknown"
    low, high = wilson_interval(0, 0)
    assert (low, high) == (0, 0)
    low, high = wilson_interval(5, 10)
    assert 0.25 < low < 0.5 < high < 0.75
    assert wilson(5, 10) == wilson_interval(5, 10)


def test_operator_profile_uses_six_hundred_cm_and_three_kill_minimum() -> None:
    kills = [
        {
            "game_id": "game-1",
            "round_no": 1,
            "killer_id": "player-a",
            "killer_team_id": "team-a",
            "weapon": "operator",
            "first_kill": index == 0,
            "killer_xy": [index * 300, 100],
        }
        for index in range(3)
    ]
    args = (
        {"game-1": [("player-a", "Player A", "Omen")]},
        {"team-a": [("game-1", 1, "attack")]},
        "team-a",
        {"game-1"},
        {"player-a": "Player A"},
        {("game-1", 1, "team-a"): ("attack", "pistol")},
    )
    profile = operator_profile(kills, *args)["attack"]
    assert profile["kills"] == 3
    assert profile["first_kills"] == 1
    assert profile["players"][0]["share_percentage"] == 100
    assert profile["spots"] == [{"x": 300.0, "y": 100.0, "kills": 3, "first_kills": 1}]
    assert operator_profile(kills[:2], *args)["attack"]["spots"] == []


def test_spatial_clustering_and_footprint_grid() -> None:
    assert cluster_points([(0, 0), (3, 4), (20, 0)], 5) == [[0, 1], [2]]
    assert cluster_aim_points(
        [(0, 0, 1, 0), (100, 0, 0.9, 0.1), (100, 0, 0, 1)], 500, 30
    ) == [[0, 1], [2]]
    grid = footprint_grid((0, 0, 10, 10), [(2, 2), (2, 2), (11, 2)], 2, 2)
    assert len(grid) == 4
    assert max(grid) == 255
    assert sum(value > 0 for value in grid) == 1


def _synthetic_aggregate_inputs() -> tuple[
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    dict[str, dict[str, object]],
    dict[str, dict[str, CastGeo]],
]:
    games = [
        {
            "game_id": f"game-{index}",
            "series_id": "series-1",
            "map_name": "Lotus",
            "team1_id": "team-a",
            "team2_id": "team-b",
        }
        for index in range(1, 5)
    ]
    rosters = [
        {
            "game_id": game["game_id"],
            "player_id": player_id,
            "team_id": team_id,
            "character_name": "Omen",
        }
        for game in games
        for player_id, team_id in (("player-a", "team-a"), ("player-b", "team-b"))
    ]
    starts = []
    ends = []
    casts = []
    kills = []
    plants = []
    cast_geos = {}
    cast_rounds = [(1, 1), (1, 2), (2, 1), (2, 2), (3, 1)]
    for game_index, game in enumerate(games, 1):
        game_id = str(game["game_id"])
        for round_no in range(1, 4):
            starts.append(
                {
                    "game_id": game_id,
                    "round_no": round_no,
                    "team_sides": {"team-a": "attack", "team-b": "defense"},
                    "team_loadout": {"team-a": 1000, "team-b": 1000},
                }
            )
            ends.append({"game_id": game_id, "round_no": round_no})
        for cast_game, round_no in cast_rounds:
            if cast_game != game_index:
                continue
            event_id = f"cast-{game_index}-{round_no}"
            casts.append(
                {
                    "game_id": game_id,
                    "round_no": round_no,
                    "t": 10.0,
                    "player_id": "player-a",
                    "team_id": "team-a",
                    "side": "attack",
                    "ability": "smoke",
                    "event_id": event_id,
                }
            )
            cast_geos[event_id] = CastGeo(100, 200, 0, 1, 0, 0, "ok")
        if game_index == 1:
            kills.append(
                {
                    "game_id": game_id,
                    "round_no": 2,
                    "killer_id": "player-a",
                    "killer_team_id": "team-a",
                    "weapon": "operator",
                    "first_kill": True,
                    "killer_xy": [400, 500],
                    "victim_xy": [600, 700],
                }
            )
        for round_no in range(1, 4):
            if (game_index - 1) * 3 + round_no <= 10:
                plants.append(
                    {
                        "game_id": game_id,
                        "round_no": round_no,
                        "team_id": "team-a",
                        "t": 35.0,
                        "xy": [1000 + game_index, 1000],
                    }
                )
    cache = {
        "series-1": {
            "round_starts": starts,
            "round_ends": ends,
            "ability_casts": casts,
            "kills": kills,
            "plants": plants,
            "bounds_by_game": {
                str(game["game_id"]): {
                    "minX": -10000,
                    "minY": -10000,
                    "maxX": 10000,
                    "maxY": 10000,
                }
                for game in games
            },
        }
    }
    teams = [
        {"team_id": "team-a", "team_name": "Synthetic A"},
        {"team_id": "team-b", "team_name": "Synthetic B"},
    ]
    players = [{"player_id": "player-a", "player_name": "Player A"}]
    return games, rosters, players, teams, cache, {"series-1": cast_geos}


def test_aggregate_team_map_and_static_json(tmp_path) -> None:
    games, rosters, players, teams, caches, casts = _synthetic_aggregate_inputs()
    aggregate = aggregate_team_map(
        "team-a",
        "Lotus",
        games,
        rosters,
        players,
        teams,
        caches,
        casts,
        caches["series-1"]["bounds_by_game"],
    )

    assert aggregate is not None
    assert aggregate["games"] == 4
    assert aggregate["sides"]["attack"]["rounds"] == 12
    assert aggregate["sides"]["attack"]["habits"][0]["rounds"] == 5
    assert aggregate["sides"]["attack"]["habits"][0]["n"] == 12
    habit = aggregate["sides"]["attack"]["habits"][0]
    assert (habit["agent"], habit["ability"], habit["timing"]["median"]) == (
        "Omen",
        "smoke",
        10.0,
    )
    assert aggregate["sides"]["attack"]["operator"]["kills"] == 1
    attack_sites = aggregate["sides"]["attack"]["site_hits"]
    assert sum(item["planted"] for item in attack_sites) == 10
    assert aggregate["map"]["sites"][0]["site"] == "north-east site"
    assert len(aggregate["footprint"]["intensity"]) == 96 * 96

    written = build_static_data(games, rosters, players, teams, caches, casts)
    write_static_data(written, tmp_path)
    payload = (tmp_path / "teams" / "synthetic-a" / "lotus.json").read_text(encoding="utf-8")
    assert "event_id" not in payload
    assert "player_id" not in payload
    map_payload = (tmp_path / "maps" / "lotus.json").read_text(encoding="utf-8")
    assert "footprint" in map_payload
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert index["teams"]
    assert index["maps"] == [{"name": "Lotus", "slug": "lotus"}]
    assert index["generated_at"]

    def check_shape(value, key: str | None = None) -> None:
        if isinstance(value, dict):
            for child_key, child in value.items():
                assert child_key not in {"event_id", "grid_event_id", "player_id"}
                check_shape(child, child_key)
        elif isinstance(value, list):
            if key != "intensity":
                assert len(value) <= 200
            for child in value:
                check_shape(child)

    for path in tmp_path.rglob("*.json"):
        check_shape(json.loads(path.read_text(encoding="utf-8")))