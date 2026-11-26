# Tells: product brief

Entry for the Cloud9 x JetBrains "Sky's The Limit" hackathon, Category 1: VALORANT Tactical Scouting, Utility Placement & Operator Profiler. Deadline Jan 12, 2027.

## The problem
A VALORANT coach preparing for an opponent spends hours scrubbing VODs to answer a few questions: where does their utility go in the first seconds of a round, who holds the Operator and from where, which site do they hit on pistol and eco rounds, and how sure can I be of each of those. Tells answers them from GRID match data in seconds, and every claim shows its sample size.

## Users
Analysts and coaches of pro and Game Changers teams (Cloud9, Cloud9 GC). They know the game deeply, read a lot of numbers, and print or screenshot scouting sheets for players.

## What it does
Pick an opponent team, a map and a side. Tells shows:

1. **Utility habits.** Ability casts in the first 30 seconds after the barriers drop, grouped into habits: same agent, same ability, cast from roughly the same spot with roughly the same aim. Each habit shows where it is cast from, the aim direction, how often it happens (rounds with the habit / rounds played on that side, for example "37 of 135 attack rounds, 27%"), and when (median and middle-50% seconds after the barrier drop). A habit is only shown if it occurs in at least 5 rounds; habits under 20% of rounds are marked "occasional".
2. **Operator profile.** Which players get Operator kills, their share of the team's Operator kills, how many of those were the round's first kill, where the kills were taken from (grouped spots on the map), split by side.
3. **Site hits.** On attack: which site the bomb was planted on and at what time, split by round type (pistol, eco, full buy) with counts.
4. **Confidence.** Every number shows n. Percentages carry a 90% Wilson interval in the detail view. Small samples (n < 8) are labelled "thin sample".
5. **Scouting sheet.** A printable one-page summary of the top habits, Operator players and site split for the chosen opponent, map and side.

Maps are drawn from the data itself: a footprint of where players stood across every game on that map (an aggregate density image), not Riot artwork. No Riot logos or art anywhere.

## Data
The official hackathon data lives in a separate local clone of github.com/cloud9esports/stl-hackathon-2026-grid-starter, referenced by the environment variable STL_DATA_DIR (default `../stl-hackathon-2026-grid-starter`). Its README and AGENTS.md explain the formats. Key facts:

- `val/series.csv` indexes VALORANT series; `meta/games.csv`, `meta/rosters.csv`, `meta/teams.csv`, `meta/players.csv` map IDs to names, maps, agents and results. Use games with `session_valid == True` only.
- Feeds `val/events_{seriesId}_grid.jsonl.zst` are zstd JSON Lines (Python 3.13: `pip install zstandard`, `zstandard.open(path, "rt", encoding="utf-8")`). Stream them; never load or decompress whole files to disk.
- Round timeline: `game-started-round` (round number in target.state.sequenceNumber), `round-ended-freezetime` (barrier drop, t = 0), `team-won-round`, `player-completed-plantBomb`.
- `player-used-ability`: actor is the player (state.teamId, state.side), target.id is the ability. Join to `val-ability-supplements/{seriesId}.jsonl.zst` on `grid_event_id == event.id` for the caster's precise `interpolated.position` (cm) and `interpolated.view` (unit aim vector). Use `quality == "ok"` casts; VCT Americas 2025 series are 1 Hz and less precise.
- `player-killed-player`: actor.stateDelta.round.weaponKills names the weapon (for example `operator`); `firstKill` marks the round's first kill; positions are in actor/target state.game.position.
- Agents per player per game come from `meta/rosters.csv` (character_name).
- Round type from team loadout: pistol = rounds 1 and 13; eco/full buy from the team's average loadoutValue at barrier drop (thresholds in config).
- `map.bounds` in the game state gives the playable area for each map.

## Licence rules (must never be broken)
- The data is proprietary. Never commit or deploy raw data, decompressed files, per-event extracts, caches or databases built from it. These live only under the git-ignored `.cache/` folder.
- What the app ships is **aggregate output only**: habit summaries (centroid, mean aim, counts, timing quantiles), Operator spot centroids with counts, site percentages, and the map footprint as a coarse density grid. No individual events.
- Before every commit check `git diff --cached --name-only` for data files.

## Architecture
- `pipeline/` (Python 3.13, package `tells`): streams feeds, builds a compact per-series cache in `.cache/` (git-ignored), then computes aggregates per (team, map, side) and writes JSON to `web/public/data/`. CLI: `python -m tells build [--team NAME ...] [--map MAP ...]`. Tests use pytest with small synthetic fixtures written by hand (never copied from real data).
- `web/` (Vite, React, TypeScript): team/map/side pickers, a canvas map with the footprint, habit markers with aim arrows, Operator spots, site split chart, confidence labels, and a print stylesheet for the scouting sheet. Static build, deployable to Vercel.
- Coverage: teams with at least 4 valid games on a map, across VCT Americas, Masters Toronto and Game Changers NA. Cloud9 and Cloud9 GC are the default selection.

## Quality bar
Coaches will spot nonsense instantly. Every algorithm gets unit tests with fixtures whose answers are known. The UI must look like a serious analyst tool, not a template: dense but calm, readable numbers, no gradients or glowing effects.
