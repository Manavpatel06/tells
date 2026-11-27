import json
import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypedDict

from tells.geometry import footprint_grid
from tells.footprint import player_positions
from tells.habits import utility_habits
from tells.operator_profile import all_map_operator_profiles, operator_profile
from tells.round_type import classify_round
from tells.site_hits import site_hits as summarize_sites
from tells.supplement import CastGeo


class StaticData(TypedDict):
    team_maps: list[dict[str, Any]]
    all_maps: dict[str, dict[str, Any]]


def _value(row: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def _text(value: Any) -> str | None:
    return str(value) if value not in (None, "") else None


def _game_id(row: Mapping[str, Any]) -> str | None:
    return _text(_value(row, "game_id", "id", "grid_game_id"))


def _series_id(row: Mapping[str, Any]) -> str | None:
    return _text(_value(row, "series_id", "seriesId"))


def _map_name(row: Mapping[str, Any]) -> str | None:
    value = _value(row, "map_name", "map", "map_id", "mapName")
    if isinstance(value, Mapping):
        value = _value(value, "name", "id")
    return _text(value)


def _id_map(rows: Sequence[Mapping[str, Any]], id_keys: tuple[str, ...], name_keys: tuple[str, ...]) -> dict[str, str]:
    result: dict[str, str] = {}
    for row in rows:
        item_id = _text(_value(row, *id_keys))
        name = _text(_value(row, *name_keys))
        if item_id is not None and name is not None:
            result[item_id] = name
    return result


def _bounds_tuple(bounds: Mapping[str, Any] | None) -> tuple[float, float, float, float] | None:
    if not bounds:
        return None
    minimum = bounds.get("min")
    maximum = bounds.get("max")
    min_mapping = minimum if isinstance(minimum, Mapping) else {}
    max_mapping = maximum if isinstance(maximum, Mapping) else {}
    raw_candidates = (
        (_value(bounds, "minX", "min_x", "xMin"), _value(min_mapping, "x")),
        (_value(bounds, "minY", "min_y", "yMin"), _value(min_mapping, "y")),
        (_value(bounds, "maxX", "max_x", "xMax"), _value(max_mapping, "x")),
        (_value(bounds, "maxY", "max_y", "yMax"), _value(max_mapping, "y")),
    )
    candidates = tuple(first if first is not None else fallback for first, fallback in raw_candidates)
    try:
        values = tuple(float(value) for value in candidates)
    except (TypeError, ValueError):
        return None
    return values if values[0] < values[2] and values[1] < values[3] else None


def _get_roster_indices(
    roster_rows: Sequence[Mapping[str, Any]],
) -> tuple[dict[tuple[str, str], Mapping[str, Any]], dict[str, set[str]]]:
    by_game_player: dict[tuple[str, str], Mapping[str, Any]] = {}
    teams_by_game: dict[str, set[str]] = defaultdict(set)
    for row in roster_rows:
        game_id = _text(_value(row, "game_id", "gameId"))
        player_id = _text(_value(row, "player_id", "playerId"))
        team_id = _text(_value(row, "team_id", "teamId"))
        if game_id is None:
            continue
        if player_id is not None:
            by_game_player[(game_id, player_id)] = row
        if team_id is not None:
            teams_by_game[game_id].add(team_id)
    return by_game_player, teams_by_game


def _metadata_team_ids(game: Mapping[str, Any]) -> set[str]:
    keys = (
        "team1_id",
        "team2_id",
        "team_a_id",
        "team_b_id",
        "team1Id",
        "team2Id",
        "teamAId",
        "teamBId",
    )
    return {str(game[key]) for key in keys if game.get(key) not in (None, "")}


def _game_team_names(games: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    result: dict[str, str] = {}
    team_columns = (
        ("team1_id", "team1_name"),
        ("team2_id", "team2_name"),
        ("team_1_id", "team_1_name"),
        ("team_2_id", "team_2_name"),
        ("team_a_id", "team_a_name"),
        ("team_b_id", "team_b_name"),
        ("team1Id", "team1Name"),
        ("team2Id", "team2Name"),
    )
    for game in games:
        for id_key, name_key in team_columns:
            team_id = _text(game.get(id_key))
            name = _text(game.get(name_key))
            if team_id is not None and name is not None:
                result[team_id] = name
    return result


def eligible_team_maps(
    games: Sequence[Mapping[str, Any]],
    rosters: Sequence[Mapping[str, Any]],
    minimum_games: int = 4,
) -> list[tuple[str, str]]:
    _, roster_teams = _get_roster_indices(rosters)
    counts: Counter[tuple[str, str]] = Counter()
    for game in games:
        game_id = _game_id(game)
        map_name = _map_name(game)
        if game_id is None or map_name is None:
            continue
        for team_id in roster_teams.get(game_id, set()) | _metadata_team_ids(game):
            counts[(team_id, map_name)] += 1
    return sorted(key for key, count in counts.items() if count >= minimum_games)


def aggregate_team_map(
    team_id: str,
    map_name: str,
    games: Sequence[Mapping[str, Any]],
    rosters: Sequence[Mapping[str, Any]],
    players: Sequence[Mapping[str, Any]],
    teams: Sequence[Mapping[str, Any]],
    caches: Mapping[str, Mapping[str, Any]],
    casts_by_series: Mapping[str, Mapping[str, CastGeo]],
    bounds_by_game: Mapping[str, Mapping[str, Any]],
    minimum_games: int = 4,
) -> dict[str, Any] | None:
    game_rows = {
        game_id: game
        for game in games
        if (game_id := _game_id(game)) is not None and _map_name(game) == map_name
    }
    roster_by_player, roster_teams = _get_roster_indices(rosters)
    team_game_ids = {
        game_id
        for game_id, game in game_rows.items()
        if team_id in roster_teams.get(game_id, set()) | _metadata_team_ids(game)
    }
    if len(team_game_ids) < minimum_games:
        return None

    team_names = _id_map(teams, ("team_id", "teamId", "id"), ("team_name", "name", "team"))
    player_names = _id_map(players, ("player_id", "playerId", "id"), ("player_name", "name", "nickname"))
    team_name = _game_team_names(tuple(game_rows.values())).get(
        team_id, team_names.get(team_id, "Unknown team")
    )
    roster_player_names = _id_map(
        rosters,
        ("player_id", "playerId"),
        ("player_name", "name", "nickname", "player"),
    )
    player_names.update(roster_player_names)
    player_by_game: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for (game_id, player_id), row in roster_by_player.items():
        if game_id not in game_rows or _text(_value(row, "team_id", "teamId")) != team_id:
            continue
        player_by_game[game_id].append(
            (
                player_id,
                player_names.get(player_id, "Unknown player"),
                _text(_value(row, "character_name", "agent", "characterName")) or "Unknown agent",
            )
        )

    all_map_records: dict[str, list[dict[str, Any]]] = {
        key: []
        for key in ("round_starts", "ability_casts", "kills", "plants", "round_ends")
    }
    game_to_series: dict[str, str] = {}
    game_ids_by_series: dict[str, set[str]] = defaultdict(set)
    for game_id, game in game_rows.items():
        series_id = _series_id(game)
        if series_id is None:
            continue
        game_to_series[game_id] = series_id
        game_ids_by_series[series_id].add(game_id)
    for series_id, series_game_ids in game_ids_by_series.items():
        cache = caches.get(series_id, {})
        for key in all_map_records:
            all_map_records[key].extend(
                record
                for record in cache.get(key, [])
                if str(record.get("game_id", "")) in series_game_ids
            )

    round_starts = [
        record
        for record in all_map_records["round_starts"]
        if str(record.get("game_id", "")) in game_rows
    ]
    completed_rounds = {
        (str(record.get("game_id", "")), int(record.get("round_no", 0)))
        for record in all_map_records["round_ends"]
    }
    round_context: dict[tuple[str, int, str], tuple[str, str]] = {}
    team_loadouts: dict[tuple[str, int], Mapping[str, Any]] = {}
    for start in round_starts:
        game_id = str(start.get("game_id", ""))
        round_no = int(start.get("round_no", 0))
        if (game_id, round_no) not in completed_rounds:
            continue
        team_sides = start.get("team_sides", {})
        loadouts = start.get("team_loadout", {})
        if not isinstance(loadouts, Mapping):
            loadouts = {}
        team_loadouts[(game_id, round_no)] = loadouts
        if not isinstance(team_sides, Mapping):
            continue
        for raw_team_id, raw_side in team_sides.items():
            current_team_id = str(raw_team_id)
            side = str(raw_side).casefold()
            category = classify_round(round_no, _float_or_none(loadouts.get(raw_team_id)))
            round_context[(game_id, round_no, current_team_id)] = (side, category)

    def add_observed_side(
        game_id: str, round_no: int, current_team_id: str | None, side: Any
    ) -> None:
        if (
            current_team_id is None
            or side is None
            or (game_id, round_no) not in completed_rounds
        ):
            return
        normalized_side = str(side).casefold()
        if normalized_side not in {"attack", "defense"}:
            return
        loadout = team_loadouts.get((game_id, round_no), {}).get(current_team_id)
        category = classify_round(round_no, _float_or_none(loadout))
        round_context.setdefault(
            (game_id, round_no, current_team_id), (normalized_side, category)
        )

    for cast in all_map_records["ability_casts"]:
        game_id = str(cast.get("game_id", ""))
        try:
            round_no = int(cast["round_no"])
        except (KeyError, TypeError, ValueError):
            continue
        player_id = str(cast.get("player_id", ""))
        roster = roster_by_player.get((game_id, player_id), {})
        current_team_id = _text(cast.get("team_id")) or _text(
            _value(roster, "team_id", "teamId")
        )
        add_observed_side(game_id, round_no, current_team_id, cast.get("side"))
    for kill in all_map_records["kills"]:
        game_id = str(kill.get("game_id", ""))
        try:
            round_no = int(kill["round_no"])
        except (KeyError, TypeError, ValueError):
            continue
        player_id = str(kill.get("killer_id", ""))
        roster = roster_by_player.get((game_id, player_id), {})
        current_team_id = _text(kill.get("killer_team_id")) or _text(
            _value(roster, "team_id", "teamId")
        )
        add_observed_side(game_id, round_no, current_team_id, kill.get("side"))
    for plant in all_map_records["plants"]:
        game_id = str(plant.get("game_id", ""))
        try:
            round_no = int(plant["round_no"])
        except (KeyError, TypeError, ValueError):
            continue
        player_id = str(plant.get("player_id", ""))
        roster = roster_by_player.get((game_id, player_id), {})
        current_team_id = _text(plant.get("team_id")) or _text(
            _value(roster, "team_id", "teamId")
        )
        add_observed_side(game_id, round_no, current_team_id, "attack")

    known_teams_by_game = {
        game_id: roster_teams.get(game_id, set()) | _metadata_team_ids(game)
        for game_id, game in game_rows.items()
    }
    for game_id, round_no in completed_rounds:
        known_teams = known_teams_by_game.get(game_id, set())
        if len(known_teams) != 2:
            continue
        known_sides = {
            current_team_id: context[0]
            for (record_game, record_round, current_team_id), context in round_context.items()
            if record_game == game_id and record_round == round_no
        }
        if len(known_sides) != 1:
            continue
        observed_team, side = next(iter(known_sides.items()))
        if side not in {"attack", "defense"}:
            continue
        opponent = next(team for team in known_teams if team != observed_team)
        opponent_side = "defense" if side == "attack" else "attack"
        loadout = team_loadouts.get((game_id, round_no), {}).get(opponent)
        category = classify_round(round_no, _float_or_none(loadout))
        round_context[(game_id, round_no, opponent)] = (opponent_side, category)

    team_rounds: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    for (game_id, round_no, current_team_id), (side, _) in round_context.items():
        team_rounds[current_team_id].append((game_id, round_no, side))

    team_side_rounds = Counter(
        side for game_id, _, side in team_rounds.get(team_id, []) if game_id in team_game_ids
    )
    team_side_round_types: dict[str, Counter[str]] = defaultdict(Counter)
    for (game_id, _, current_team_id), (side, round_type) in round_context.items():
        if (
            current_team_id == team_id
            and game_id in team_game_ids
            and round_type in {"pistol", "eco", "half", "full"}
        ):
            team_side_round_types[side][round_type] += 1
    bounds = next(
        (
            parsed
            for game_id in game_rows
            if (parsed := _bounds_tuple(bounds_by_game.get(game_id))) is not None
        ),
        None,
    )

    habits = utility_habits(
        all_map_records["ability_casts"],
        casts_by_series,
        game_to_series,
        roster_by_player,
        player_names,
        round_context,
        team_id,
        team_side_rounds,
        team_side_round_types,
    )
    pistol_habits = utility_habits(
        all_map_records["ability_casts"],
        casts_by_series,
        game_to_series,
        roster_by_player,
        player_names,
        round_context,
        team_id,
        team_side_rounds,
        team_side_round_types,
        minimum_rounds=3,
        round_type_filter="pistol",
    )
    operator = operator_profile(
        all_map_records["kills"],
        player_by_game,
        team_rounds,
        team_id,
        team_game_ids,
        player_names,
        round_context,
    )
    map_plants = all_map_records["plants"]
    site_hits, site_locations = summarize_sites(map_plants, team_id, round_context, bounds)
    positions = player_positions(all_map_records, casts_by_series, game_to_series)
    grid = footprint_grid(bounds, positions) if bounds is not None else []

    return {
        "team": {"name": team_name, "slug": slug(team_name)},
        "map": {
            "name": map_name,
            "slug": slug(map_name),
            "bounds": bounds,
            "sites": site_locations,
        },
        "games": len(team_game_ids),
        "sides": {
            side: {
                "rounds": team_side_rounds.get(side, 0),
                "habits": [habit for habit in habits if habit["side"] == side],
                "pistol_habits": [
                    habit for habit in pistol_habits if habit["side"] == side
                ],
                "operator": operator[side],
                "site_hits": site_hits.get(side, []),
            }
            for side in ("attack", "defense")
        },
        "footprint": {"width": 96, "height": 96, "intensity": grid},
    }


def _float_or_none(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return normalized or "unknown"


def build_static_data(
    games: Sequence[Mapping[str, Any]],
    rosters: Sequence[Mapping[str, Any]],
    players: Sequence[Mapping[str, Any]],
    teams: Sequence[Mapping[str, Any]],
    caches: Mapping[str, Mapping[str, Any]],
    casts_by_series: Mapping[str, Mapping[str, CastGeo]],
    team_filter: set[str] | None = None,
    map_filter: set[str] | None = None,
) -> StaticData:
    team_names = _id_map(teams, ("team_id", "teamId", "id"), ("team_name", "name", "team"))
    team_names.update(_game_team_names(games))
    aggregates: list[dict[str, Any]] = []
    all_map_aggregates: list[dict[str, Any]] = []
    eligible_maps = set(eligible_team_maps(games, rosters))
    bounds_by_game = {
        str(game_id): bounds
        for cache in caches.values()
        for game_id, bounds in cache.get("bounds_by_game", {}).items()
    }
    for team_id, map_name in eligible_team_maps(games, rosters, minimum_games=1):
        team_name = team_names.get(team_id, "Unknown team")
        if team_filter and team_name.casefold() not in team_filter:
            continue
        aggregate = aggregate_team_map(
            team_id,
            map_name,
            games,
            rosters,
            players,
            teams,
            caches,
            casts_by_series,
            bounds_by_game,
            minimum_games=1,
        )
        if aggregate is not None:
            all_map_aggregates.append(aggregate)
            if (team_id, map_name) in eligible_maps and not (
                map_filter and map_name.casefold() not in map_filter
            ):
                aggregates.append(aggregate)
    aggregates.sort(
        key=lambda item: (item["team"]["name"].casefold(), item["map"]["name"].casefold())
    )
    return {
        "team_maps": aggregates,
        "all_maps": all_map_operator_profiles(all_map_aggregates),
    }


def game_date_range(games: Sequence[Mapping[str, Any]]) -> dict[str, str | None]:
    dates = sorted(
        str(value)
        for game in games
        if (
            value := _value(
                game,
                "date",
                "game_date",
                "match_date",
                "start_time",
                "started_at",
                "scheduled_at",
            )
        )
    )
    return {"start": dates[0] if dates else None, "end": dates[-1] if dates else None}


def write_static_data(
    static_data: StaticData,
    output_dir: str | Path,
    date_range: Mapping[str, str | None] | None = None,
) -> None:
    root = Path(output_dir)
    aggregates = static_data["team_maps"]
    all_map_profiles = static_data["all_maps"]
    teams_index: dict[str, dict[str, Any]] = {}
    maps_index: dict[str, dict[str, str]] = {}
    map_payloads: dict[str, dict[str, Any]] = {}
    for aggregate in aggregates:
        team = aggregate["team"]
        map_data = aggregate["map"]
        team_slug = str(team["slug"])
        map_slug = str(map_data["slug"])
        team_entry = teams_index.setdefault(
            team_slug,
            {"name": team["name"], "slug": team_slug, "maps": []},
        )
        team_entry["maps"].append(
            {"name": map_data["name"], "slug": map_slug, "games": aggregate["games"]}
        )
        maps_index.setdefault(map_slug, {"name": map_data["name"], "slug": map_slug})
        map_payloads.setdefault(
            map_slug,
            {
                "name": map_data["name"],
                "slug": map_slug,
                "bounds": map_data["bounds"],
                "sites": map_data["sites"],
                "footprint": aggregate["footprint"],
            },
        )
        data_path = root / "teams" / team_slug / f"{map_slug}.json"
        data_path.parent.mkdir(parents=True, exist_ok=True)
        team_payload = {
            "team": team,
            "map": {"name": map_data["name"], "slug": map_slug},
            "games": aggregate["games"],
            "sides": aggregate["sides"],
        }
        data_path.write_text(
            json.dumps(team_payload, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
    for map_slug, map_payload in map_payloads.items():
        map_path = root / "maps" / f"{map_slug}.json"
        map_path.parent.mkdir(parents=True, exist_ok=True)
        map_path.write_text(
            json.dumps(map_payload, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
    for team_slug, profile in all_map_profiles.items():
        data_path = root / "teams" / team_slug / "_all.json"
        data_path.parent.mkdir(parents=True, exist_ok=True)
        data_path.write_text(
            json.dumps(profile, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
    teams = sorted(teams_index.values(), key=lambda item: item["name"].casefold())
    for team_entry in teams:
        team_entry["maps"].sort(key=lambda item: item["name"].casefold())
    root.mkdir(parents=True, exist_ok=True)
    index = {
        "teams": teams,
        "maps": sorted(maps_index.values(), key=lambda item: item["name"].casefold()),
        "data_date_range": dict(date_range or game_date_range([])),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (root / "index.json").write_text(
        json.dumps(index, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )