# Step 01: pipeline foundation

Read docs/BRIEF.md and .junie/AGENTS.md first.

Build the first part of the Python pipeline in `pipeline/` (package `tells`, src layout `pipeline/tells/`, tests in `pipeline/tests/`, `pipeline/pyproject.toml` with zstandard and pytest).

## 1. Write docs/PLAN.md
A short build plan for the whole product in numbered tasks grouped in phases (pipeline core, aggregates, web app, scouting sheet, polish), each task with a one-line acceptance check. Mark tasks of this step as done at the end.

## 2. Modules for this step
- `tells/config.py`: STL_DATA_DIR from the environment (default `../stl-hackathon-2026-grid-starter` resolved from the project root), cache dir `.cache/`, thresholds (habit min rounds 5, occasional below 0.20, early window 30 s, eco and full-buy loadout thresholds 2000 and 3900 credits average per player, thin sample below 8).
- `tells/io.py`: `read_jsonl_zst(path)` generator; `load_series_index()`, `load_games()`, `load_rosters()`, `load_teams()` from the CSVs (valid sessions only for games).
- `tells/timeline.py`: a pure function that takes an iterable of GRID envelopes for one series and yields compact records:
  - `RoundStart(game_id, round_no, barrier_drop_at, team_sides: dict team_id -> side, team_loadout: dict team_id -> average loadoutValue at barrier drop)`
  - `AbilityCast(game_id, round_no, t, player_id, team_id, side, ability, event_id)` where t = seconds after barrier drop (negative or missing barrier drop: skip)
  - `Kill(game_id, round_no, t, killer_id, killer_team_id, side, victim_id, weapon, first_kill, killer_xy, victim_xy)`
  - `Plant(game_id, round_no, t, player_id, team_id, xy)`
  - `RoundEnd(game_id, round_no, winner_team_id)`
  It must handle rollbacks: events whose action starts with `!` undo the matching earlier record (at least `series-!started-game` drops every record of that game id, and `game-!started-round` drops that round). The game id of an event comes from `seriesStateDelta.games[0].id` or the actor/target state; keep a current-game pointer from `series-started-game`.
  Figure out exact field locations by reading the data README and AGENTS.md in STL_DATA_DIR and by inspecting the first and last few envelopes of ONE real feed with a short throwaway script that prints only keys and small values. Do not save real data in the repo.
- `tells/supplement.py`: `load_casts(series_id) -> dict[event_id, CastGeo]` with position x, y, z, view x, y, z and quality, from the ability supplement.
- `tells/cache.py`: `build_series_cache(series_id)` writes the compact records of one series as JSON to `.cache/series/{series_id}.json` (git-ignored) and returns them; skips work if the cache exists and is newer than the feed.
- `tells/__main__.py`: CLI `python -m tells cache --event "VCT Americas" --limit N` that builds caches for matching series and prints a one-line summary per series (rounds, casts, kills, plants).

## 3. Tests (hand-written synthetic fixtures only)
Write fixture envelopes by hand in `pipeline/tests/fixtures/` (a tiny made-up series: 1 game, 2 rounds, a few casts, a kill with weaponKills operator and firstKill true, a plant, one rolled-back round). Test every record type, the t computation, rollback handling, loadout averaging and the cache skip logic.

## 4. Check on real data
Run `python -m tells cache --event "VCT Americas - Stage 2 2025" --limit 3` and paste the summary lines in your final reply. Sanity: each map should have roughly 20 to 30 rounds, hundreds of casts and kills. If numbers look wrong, fix the code.

Do not commit. Do not modify docs/BRIEF.md or .junie/AGENTS.md.
