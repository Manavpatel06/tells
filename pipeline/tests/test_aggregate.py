import json

from tells.aggregate import aggregate_team_map, build_static_data, write_static_data
from tells.geometry import cluster_aim_points, cluster_points, footprint_grid
from tells.habits import utility_habits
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


def test_all_map_operator_profile_combines_counts_and_player_shares() -> None:
    from tells.operator_profile import all_map_operator_profiles

    aggregates = [
        {
            "team": {"name": "Synthetic A", "slug": "synthetic-a"},
            "map": {"name": map_name, "slug": map_slug},
            "sides": {
                "attack": {
                    "operator": {
                        "kills": kills,
                        "first_kills": first_kills,
                        "players": [
                            {
                                "name": "Player A",
                                "kills": kills,
                                "first_kills": first_kills,
                                "rounds_played": 10,
                            }
                        ],
                    }
                },
                "defense": {"operator": {"kills": 0, "first_kills": 0, "players": []}},
            },
        }
        for map_name, map_slug, kills, first_kills in (
            ("Lotus", "lotus", 2, 1),
            ("Ascent", "ascent", 1, 0),
        )
    ]

    attack = all_map_operator_profiles(aggregates)["synthetic-a"]["sides"]["attack"]

    assert attack["kills"] == 3
    assert attack["first_kills"] == 1
    assert attack["players"][0]["share_percentage"] == 100
    assert attack["players"][0]["map_counts"] == [
        {"name": "Ascent", "slug": "ascent", "kills": 1, "first_kills": 0},
        {"name": "Lotus", "slug": "lotus", "kills": 2, "first_kills": 1},
    ]


def test_spatial_clustering_and_footprint_grid() -> None:
    assert cluster_points([(0, 0), (3, 4), (20, 0)], 5) == [[0, 1], [2]]
    assert cluster_aim_points(
        [(0, 0, 1, 0), (100, 0, 0.9, 0.1), (100, 0, 0, 1)], 500, 30
    ) == [[0, 1], [2]]
    grid = footprint_grid((0, 0, 10, 10), [(2, 2), (2, 2), (11, 2)], 2, 2)
    assert len(grid) == 4
    assert max(grid) == 255
    assert sum(value > 0 for value in grid) == 1


def test_utility_habits_split_spatial_clusters_on_time_gaps() -> None:
    casts = []
    casts_by_series = {"series-1": {}}
    rosters = {("game-1", "player-a"): {"team_id": "team-a", "character_name": "Omen"}}
    round_context = {}
    times = [
        0.0,
        0.1,
        0.2,
        0.3,
        4.3,
        4.4,
        4.5,
        4.6,
        4.7,
        10.0,
        10.1,
        10.2,
        10.3,
        10.4,
        15.0,
        15.1,
        15.2,
        15.3,
    ]
    for round_no, elapsed in enumerate(times, 1):
        event_id = f"cast-{round_no}"
        casts.append(
            {
                "game_id": "game-1",
                "round_no": round_no,
                "t": elapsed,
                "player_id": "player-a",
                "team_id": "team-a",
                "side": "attack",
                "ability": "Dark Cover",
                "event_id": event_id,
            }
        )
        casts_by_series["series-1"][event_id] = CastGeo(100, 200, 0, 1, 0, 0, "ok")
        round_context[("game-1", round_no, "team-a")] = ("attack", "pistol")

    habits = utility_habits(
        casts,
        casts_by_series,
        {"game-1": "series-1"},
        rosters,
        {"player-a": "Player A"},
        round_context,
        "team-a",
        {"attack": len(times)},
        {"attack": {"pistol": len(times)}},
    )

    assert len(habits) == 2
    assert [habit["rounds"] for habit in habits] == [9, 5]
    assert [habit["timing"]["median"] for habit in habits] == [4.3, 10.2]


def test_utility_habits_count_round_types_and_cluster_pistols_separately() -> None:
    casts = []
    casts_by_series = {"series-1": {}}
    rosters = {}
    round_context = {}
    game_to_series = {}
    round_type_rounds = {"attack": {"pistol": 4, "eco": 4, "half": 2, "full": 1}}
    seen_by_type = {"pistol": 0, "eco": 0, "half": 0, "full": 0}
    type_rounds = [
        ("pistol", 3),
        ("pistol", 3),
        ("pistol", 3),
        ("eco", 3),
        ("eco", 3),
        ("eco", 3),
        ("half", 2),
        ("half", 2),
        ("full", 1),
    ]
    for game_number, (round_type, cast_count) in enumerate(type_rounds, 1):
        seen_by_type[round_type] += 1
        game_id = f"game-{game_number}"
        game_to_series[game_id] = "series-1"
        rosters[(game_id, "player-a")] = {
            "team_id": "team-a",
            "character_name": "Omen",
        }
        round_context[(game_id, 1, "team-a")] = ("attack", round_type)
        if seen_by_type[round_type] <= cast_count:
            event_id = f"cast-{game_number}"
            casts.append(
                {
                    "game_id": game_id,
                    "round_no": 1,
                    "t": 1.0,
                    "player_id": "player-a",
                    "team_id": "team-a",
                    "side": "attack",
                    "ability": "Dark Cover",
                    "event_id": event_id,
                }
            )
            casts_by_series["series-1"][event_id] = CastGeo(100, 200, 0, 1, 0, 0, "ok")

    habits = utility_habits(
        casts,
        casts_by_series,
        game_to_series,
        rosters,
        {"player-a": "Player A"},
        round_context,
        "team-a",
        {"attack": 11},
        round_type_rounds,
    )
    pistol_habits = utility_habits(
        casts,
        casts_by_series,
        game_to_series,
        rosters,
        {"player-a": "Player A"},
        round_context,
        "team-a",
        {"attack": 11},
        round_type_rounds,
        minimum_rounds=3,
        round_type_filter="pistol",
    )

    assert len(habits) == 1
    assert habits[0]["round_type_counts"] == {
        "pistol": {"k": 3, "n": 4, "percentage": 75.0, "wilson_90": [35.6, 94.2], "thin_sample": True},
        "eco": {"k": 3, "n": 4, "percentage": 75.0, "wilson_90": [35.6, 94.2], "thin_sample": True},
        "half": {"k": 2, "n": 2, "percentage": 100.0, "wilson_90": [42.5, 100.0], "thin_sample": True},
        "full": {"k": 1, "n": 1, "percentage": 100.0, "wilson_90": [27.0, 100.0], "thin_sample": True},
    }
    assert len(pistol_habits) == 1
    assert (pistol_habits[0]["rounds"], pistol_habits[0]["n"]) == (3, 4)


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
    assert aggregate["sides"]["attack"]["habits"][0]["round_type_counts"]["pistol"]["k"] == 3
    assert aggregate["sides"]["attack"]["habits"][0]["round_type_counts"]["pistol"]["n"] == 4
    assert aggregate["sides"]["attack"]["pistol_habits"][0]["rounds"] == 3
    assert aggregate["sides"]["attack"]["pistol_habits"][0]["n"] == 4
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
    all_maps = json.loads(
        (tmp_path / "teams" / "synthetic-a" / "_all.json").read_text(encoding="utf-8")
    )
    assert (all_maps["games"], all_maps["maps"]) == (4, 1)
    assert all_maps["sides"]["attack"]["kills"] == 1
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


def test_all_maps_operator_includes_games_below_map_file_threshold(tmp_path) -> None:
    games, rosters, players, teams, caches, casts = _synthetic_aggregate_inputs()
    cache = caches["series-1"]
    for game_index in range(5, 8):
        game_id = f"game-{game_index}"
        map_name = "Lotus" if game_index == 5 else "Split"
        games.append(
            {
                "game_id": game_id,
                "series_id": "series-1",
                "map_name": map_name,
                "team1_id": "team-a",
                "team2_id": "team-b",
            }
        )
        rosters.extend(
            {
                "game_id": game_id,
                "player_id": player_id,
                "team_id": team_id,
                "character_name": "Omen",
            }
            for player_id, team_id in (("player-a", "team-a"), ("player-b", "team-b"))
        )
        cache["round_starts"].append(
            {
                "game_id": game_id,
                "round_no": 1,
                "team_sides": {"team-a": "attack", "team-b": "defense"},
                "team_loadout": {"team-a": 1000, "team-b": 1000},
            }
        )
        cache["round_ends"].append({"game_id": game_id, "round_no": 1})
        cache["bounds_by_game"][game_id] = {
            "minX": -10000,
            "minY": -10000,
            "maxX": 10000,
            "maxY": 10000,
        }
        if game_index >= 6:
            cache["kills"].append(
                {
                    "game_id": game_id,
                    "round_no": 1,
                    "killer_id": "player-a",
                    "killer_team_id": "team-a",
                    "weapon": "operator",
                    "first_kill": game_index == 6,
                    "killer_xy": [400, 500],
                    "victim_xy": [600, 700],
                }
            )

    static_data = build_static_data(
        games,
        rosters,
        players,
        teams,
        caches,
        casts,
        team_filter={"synthetic a"},
        map_filter={"lotus"},
    )

    assert [(item["map"]["name"], item["games"]) for item in static_data["team_maps"]] == [
        ("Lotus", 5)
    ]
    all_maps = static_data["all_maps"]["synthetic-a"]
    assert (all_maps["games"], all_maps["maps"]) == (7, 2)
    attack = all_maps["sides"]["attack"]
    assert attack["kills"] == 3
    assert attack["players"][0]["map_counts"] == [
        {"name": "Lotus", "slug": "lotus", "kills": 1, "first_kills": 1},
        {"name": "Split", "slug": "split", "kills": 2, "first_kills": 1},
    ]

    write_static_data(static_data, tmp_path)

    assert (tmp_path / "teams" / "synthetic-a" / "lotus.json").exists()
    assert not (tmp_path / "teams" / "synthetic-a" / "split.json").exists()
    payload = json.loads(
        (tmp_path / "teams" / "synthetic-a" / "_all.json").read_text(encoding="utf-8")
    )
    assert (payload["games"], payload["maps"]) == (7, 2)
    assert payload["sides"]["attack"]["kills"] == 3