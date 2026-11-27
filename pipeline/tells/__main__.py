import argparse
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tells.aggregation_cache import aggregate_fingerprint, load_aggregate_cache, save_aggregate_cache
from tells.aggregate import build_static_data, game_date_range, write_static_data
from tells.cache import build_series_cache
from tells.config import PROJECT_ROOT, STL_DATA_DIR
from tells.io import load_games, load_players, load_rosters, load_series_index, load_teams
from tells.round_type import classify_round
from tells.supplement import load_casts
from tells.validation import round_score_mismatches

BUILD_OUTPUT_DIR = PROJECT_ROOT / "web" / "public" / "data"
_COVERAGE_EVENTS = ("vct americas", "valorant masters", "game changers na")


def _positive_int(value: str) -> int:
    limit = int(value)
    if limit < 1:
        raise argparse.ArgumentTypeError("limit must be at least 1")
    return limit


def _round_type_distribution(
    round_starts: Sequence[Mapping[str, Any]],
    round_ends: Sequence[Mapping[str, Any]],
) -> dict[str, Counter[str]]:
    completed_rounds: set[tuple[str, int]] = set()
    for record in round_ends:
        try:
            completed_rounds.add((str(record["game_id"]), int(record["round_no"])))
        except (KeyError, TypeError, ValueError):
            continue

    counts = {"attack": Counter(), "defense": Counter()}
    for start in round_starts:
        try:
            game_id = str(start["game_id"])
            round_no = int(start["round_no"])
        except (KeyError, TypeError, ValueError):
            continue
        if (game_id, round_no) not in completed_rounds:
            continue
        sides = start.get("team_sides", {})
        loadouts = start.get("team_loadout", {})
        if not isinstance(sides, Mapping):
            continue
        if not isinstance(loadouts, Mapping):
            loadouts = {}
        for team_id, raw_side in sides.items():
            side = str(raw_side).casefold()
            side = {"attacker": "attack", "defender": "defense"}.get(side, side)
            if side not in counts:
                continue
            try:
                loadout = float(loadouts[str(team_id)])
            except (KeyError, TypeError, ValueError):
                loadout = None
            counts[side][classify_round(round_no, loadout)] += 1
    return counts


def _format_round_type_counts(counts: Counter[str]) -> str:
    types = ("pistol", "eco", "half", "full", "unknown")
    values = ",".join(f"{round_type}={counts[round_type]}" for round_type in types)
    return "{" + values + "}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tells")
    subparsers = parser.add_subparsers(dest="command", required=True)
    cache_parser = subparsers.add_parser("cache", help="build per-series caches")
    cache_parser.add_argument("--event", required=True)
    cache_parser.add_argument("--limit", type=_positive_int)
    check_parser = subparsers.add_parser("check", help="compare timeline rounds with scores")
    check_parser.add_argument("--event", required=True)
    check_parser.add_argument("--limit", type=_positive_int)
    check_parser.add_argument("--series-id")
    check_parser.add_argument("--diagnose", action="store_true")
    build_parser = subparsers.add_parser("build", help="write aggregate static data")
    build_parser.add_argument("--team", action="append")
    build_parser.add_argument("--map", action="append")
    args = parser.parse_args(argv)

    series_index = load_series_index()
    if args.command == "build":
        return _build(series_index, args.team, args.map)

    matching = [row for row in series_index if args.event.casefold() in row.get("event", "").casefold()]
    if args.command == "check" and args.series_id is not None:
        matching = [row for row in matching if row.get("series_id") == args.series_id]
    if args.limit is not None:
        matching = matching[: args.limit]
    if args.command == "check":
        games_by_series: dict[str, list[dict[str, str]]] = {}
        all_games = load_games()
        for game in all_games:
            series_id = game.get("series_id")
            if series_id is not None:
                games_by_series.setdefault(series_id, []).append(game)
        roster_teams: dict[str, set[str]] = defaultdict(set)
        if args.diagnose:
            for roster in load_rosters():
                game_id = roster.get("game_id")
                team_id = roster.get("team_id")
                if game_id and team_id:
                    roster_teams[game_id].add(team_id)
        mismatch_count = 0
        checked_games = 0
        round_type_totals = {"attack": Counter(), "defense": Counter()}
        for series in matching:
            series_id = series["series_id"]
            result = build_series_cache(series_id)
            series_games = games_by_series.get(series_id, [])
            checked_games += len(series_games)
            mismatches = round_score_mismatches(result["round_ends"], series_games)
            if args.diagnose:
                game_ids = {
                    str(game.get("game_id") or game.get("id"))
                    for game in series_games
                    if game.get("game_id") or game.get("id")
                }
                round_game_ids = {
                    str(start.get("game_id"))
                    for start in result["round_starts"]
                    if isinstance(start, dict) and start.get("game_id") is not None
                }
                starts_with_sides = sum(
                    bool(start.get("team_sides"))
                    for start in result["round_starts"]
                    if isinstance(start, dict)
                )
                matching_side_keys = 0
                side_labels: Counter[str] = Counter()
                round_types = _round_type_distribution(
                    result.get("round_starts", []), result.get("round_ends", [])
                )
                for side, counts in round_types.items():
                    round_type_totals[side].update(counts)
                for start in result["round_starts"]:
                    if not isinstance(start, dict):
                        continue
                    game_id = str(start.get("game_id", ""))
                    team_sides = start.get("team_sides", {})
                    if not isinstance(team_sides, dict):
                        continue
                    game = next(
                        (
                            row
                            for row in series_games
                            if str(row.get("game_id") or row.get("id") or "") == game_id
                        ),
                        {},
                    )
                    known_team_ids = set(roster_teams.get(game_id, set()))
                    for field in (
                        "team1_id",
                        "team2_id",
                        "team_a_id",
                        "team_b_id",
                        "team1Id",
                        "team2Id",
                        "teamAId",
                        "teamBId",
                    ):
                        if game.get(field):
                            known_team_ids.add(str(game[field]))
                    matching_side_keys += len(set(team_sides) & known_team_ids)
                    side_labels.update(str(side).casefold() for side in team_sides.values())
                print(
                    f"series {series_id}: games={len(series_games)} "
                    f"matched_games={len(game_ids & round_game_ids)} "
                    f"starts={len(result['round_starts'])} "
                    f"starts_with_sides={starts_with_sides} "
                    f"matching_side_keys={matching_side_keys} "
                    f"side_labels={dict(side_labels)} "
                    f"round_ends={len(result['round_ends'])} "
                    f"round_types_attack={_format_round_type_counts(round_types['attack'])} "
                    f"round_types_defense={_format_round_type_counts(round_types['defense'])}"
                )
            for game_id, timeline_rounds, score_rounds in mismatches:
                mismatch_count += 1
                print(
                    f"{series_id} game={game_id}: timeline={timeline_rounds} "
                    f"score={score_rounds}"
                )
        if args.diagnose:
            print(
                f"round types across {len(matching)} series: "
                f"attack={_format_round_type_counts(round_type_totals['attack'])} "
                f"defense={_format_round_type_counts(round_type_totals['defense'])}"
            )
        print(
            f"checked {len(matching)} series and {checked_games} games; "
            f"{mismatch_count} mismatches"
        )
        return 0

    for series in matching:
        result = build_series_cache(series["series_id"])
        print(
            f"{series['series_id']}: rounds={len(result['round_starts'])} "
            f"casts={len(result['ability_casts'])} kills={len(result['kills'])} "
            f"plants={len(result['plants'])}"
        )
    return 0


def _build(
    series_index: list[dict[str, str]],
    team_names: list[str] | None,
    map_names: list[str] | None,
) -> int:
    included_series = {
        str(row["series_id"]): row
        for row in series_index
        if row.get("event", "").casefold().startswith(_COVERAGE_EVENTS)
    }
    games = [
        row for row in load_games() if row.get("series_id") in included_series
    ]
    game_ids = {row.get("game_id") for row in games}
    rosters = [row for row in load_rosters() if row.get("game_id") in game_ids]
    series_with_games = {
        series_id: row
        for series_id, row in included_series.items()
        if any(game.get("series_id") == series_id for game in games)
    }
    team_filter = sorted(name.casefold() for name in team_names) if team_names else None
    map_filter = sorted(name.casefold() for name in map_names) if map_names else None
    source_paths = [
        STL_DATA_DIR / "val" / "series.csv",
        STL_DATA_DIR / "meta" / "games.csv",
        STL_DATA_DIR / "meta" / "rosters.csv",
        STL_DATA_DIR / "meta" / "players.csv",
        STL_DATA_DIR / "meta" / "teams.csv",
        *(
            STL_DATA_DIR / row["file"]
            for row in series_with_games.values()
        ),
        *(
            STL_DATA_DIR / "val-ability-supplements" / f"{series_id}.jsonl.zst"
            for series_id in series_with_games
        ),
        *Path(__file__).parent.glob("*.py"),
    ]
    fingerprint = aggregate_fingerprint(
        source_paths, {"teams": team_filter, "maps": map_filter}
    )
    static_data = load_aggregate_cache(fingerprint, PROJECT_ROOT / ".cache")
    cache_hit = static_data is not None
    if static_data is None:
        caches = {
            series_id: build_series_cache(series_id)
            for series_id in series_with_games
        }
        casts_by_series = {series_id: load_casts(series_id) for series_id in caches}
        static_data = build_static_data(
            games,
            rosters,
            load_players(),
            load_teams(),
            caches,
            casts_by_series,
            set(team_filter) if team_filter is not None else None,
            set(map_filter) if map_filter is not None else None,
        )
        save_aggregate_cache(static_data, fingerprint, PROJECT_ROOT / ".cache")
    aggregates = static_data["team_maps"]
    write_static_data(static_data, BUILD_OUTPUT_DIR, game_date_range(games))
    print(f"aggregate cache: {'hit' if cache_hit else 'miss'}")
    team_count = len(
        {item["team"]["slug"] for item in aggregates if isinstance(item.get("team"), dict)}
    )
    map_count = len(
        {item["map"]["slug"] for item in aggregates if isinstance(item.get("map"), dict)}
    )
    print(
        f"built {team_count} teams, {map_count} maps, "
        f"{len(aggregates)} team/map files"
    )
    _print_featured_summaries(aggregates, static_data["all_maps"])
    return 0


def _print_featured_summaries(
    aggregates: list[dict[str, object]],
    all_map_profiles: dict[str, dict[str, object]],
) -> None:
    for team_name in ("Cloud9", "Sentinels"):
        aggregate = next(
            (
                item
                for item in aggregates
                if isinstance(item.get("team"), dict)
                and isinstance(item.get("map"), dict)
                and item["team"].get("name", "").casefold() == team_name.casefold()
                and item["map"].get("name", "").casefold() == "lotus"
            ),
            None,
        )
        if aggregate is None:
            continue
        team = aggregate["team"]
        map_data = aggregate["map"]
        sides = aggregate["sides"]
        attack = sides["attack"]
        defense = sides["defense"]
        habits = [
            f"{item['agent']} {item['ability']} {item['rounds']}/{item['n']} "
            f"median={item['timing']['median']}s "
            f"middle={item['timing']['q1']}-{item['timing']['q3']}s"
            for item in attack["habits"][:5]
        ]
        plants = [
            f"{item['round_type']} {site['site']}={site['count']}"
            for item in attack["site_hits"]
            for site in item["sites"][:2]
        ]
        centres = [
            f"{site['site']} ({site['x']}, {site['y']}) n={site['plants']}"
            for site in map_data["sites"]
        ]
        operator_players = [
            f"{side} {player['name']}={player['kills']} kills/{player['first_kills']} first"
            for side in ("attack", "defense")
            for player in sides[side]["operator"]["players"][:3]
        ]
        print(
            f"{team['name']} / {map_data['name'].title()}: games={aggregate['games']}, "
            f"rounds attack/defense={attack['rounds']}/{defense['rounds']}, "
            f"Op kills attack/defense={attack['operator']['kills']}/"
            f"{defense['operator']['kills']}, players="
            f"{'; '.join(operator_players) or 'none'}"
        )
        print(
            f"  top 5 attack habits={'; '.join(habits) or 'none'}; "
            f"attack site hits={'; '.join(plants) or 'none'}; "
            f"map site centers={'; '.join(centres) or 'none'}"
        )
    for team_name in ("Cloud9", "Sentinels"):
        profile = next(
            (
                item
                for item in all_map_profiles.values()
                if isinstance(item.get("team"), dict)
                and item["team"].get("name", "").casefold() == team_name.casefold()
            ),
            None,
        )
        if profile is None:
            continue
        print(
            f"{team_name} all-maps Operator across {profile['games']} games "
            f"on {profile['maps']} maps:"
        )
        for side in ("attack", "defense"):
            players = profile["sides"][side]["players"]
            summaries = []
            for player in players:
                map_counts = ", ".join(
                    f"{item['name']}={item['kills']}"
                    for item in player["map_counts"]
                )
                summary = (
                    f"{player['name']}={player['kills']} kills/"
                    f"{player['first_kills']} first"
                )
                if map_counts:
                    summary += f" ({map_counts})"
                summaries.append(summary)
            print(f"  {side}: {'; '.join(summaries) or 'none'}")


if __name__ == "__main__":
    raise SystemExit(main())