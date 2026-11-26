# Step 02: correct rounds, then the scouting aggregates

Read docs/BRIEF.md, .junie/AGENTS.md and docs/PLAN.md first.

## Part A: round rollback bug (do this first)
In `tells/timeline.py`, a `game-!started-round` currently marks the key (game_id, round_no) as removed, so when GRID rolls a round back and then replays it with the same round number, the replay is thrown away too. Fix: a rollback removes only the records collected for that round so far (the abandoned attempt); records from a later replay of the same round number are kept. Add a fixture and test for rollback followed by replay.

Then add `python -m tells check --event "VCT Americas - Stage 2 2025" --limit 10`: for each series compare the number of rounds the timeline produces per game (rounds that have a RoundEnd) with team1_score + team2_score in meta/games.csv, and print mismatches. Make it print zero mismatches. Series 2819676 currently produces 36 rounds where the scores add up to 35: find out why and fix the cause, not the symptom.

## Part B: aggregates (`tells/aggregate.py` plus small helper modules)
Names: agent per (game_id, player_id) from meta/rosters.csv, player names from rosters, team names and map from meta/games.csv. Only valid sessions.

1. **Wilson interval** `wilson(k, n, z=1.645) -> (low, high)`.
2. **Round type** per team per round: `pistol` for rounds 1 and 13; otherwise from the team's average loadout at barrier drop: below 2000 `eco`, 3900 and above `full`, between `half`.
3. **Utility habits** for (team, map, side): casts with 0 <= t <= 30 joined to the ability supplement (quality `ok` only; use x, y and the 2D aim direction from view x, y). Group by (agent, ability), then cluster inside each group: two casts belong together when their positions are within 500 cm and their aim directions within 30 degrees (connected components or DBSCAN, min 1). For each cluster: count distinct rounds it occurs in (k), rounds the team played on that side on that map (n), pct, Wilson interval, centroid x/y, mean aim direction as a unit vector, median and quartiles of t, the player names who cast it with their counts. Keep clusters with k >= 5; flag `occasional` when pct < 0.20 and `thin` when n < 8. Sort by k descending.
4. **Operator profile** for (team, map, side): kills where weapon == "operator" by the team. Per player: Op kills, share of the team's Op kills, Op first kills, rounds played. Spots: cluster killer positions within 600 cm; keep spots with at least 3 kills, with centroid and count.
5. **Site hits** for (team, map), attack side only: plant positions of ALL teams on that map clustered into sites (within 1500 cm, keep clusters with at least 10 plants; expect 2 or 3 per map, 3 on Haven and Lotus). Name sites by compass position of their centroid relative to the map centre, for example "north site", "south-west site". For the team: plants per site per round type with counts, percent, median plant time, and attack rounds without a plant.
6. **Map footprint** per map: a 96 x 96 grid over the map bounds counting every player position seen in kills, casts and plants across all teams; output as an array of 0-255 intensity values (log-scaled) plus the bounds and the site centroids. This is an aggregate image; it must not allow recovering individual events.

## Part C: build command and outputs
`python -m tells build [--team NAME ...] [--map MAP ...]` builds caches as needed, then writes:
- `web/public/data/index.json`: teams (name, slug, games per map), maps, data date range, generated-at.
- `web/public/data/maps/{map}.json`: footprint and sites.
- `web/public/data/teams/{slug}/{map}.json`: habits, operator and sites for attack and defense.
Coverage: events whose name starts with "VCT Americas", "VALORANT Masters" or "Game Changers NA"; a team gets a map file only with at least 4 valid games on that map.

Outputs contain aggregates only: no event ids, no per-event lists, no timestamps of individual events. Add a test that walks a built output and fails if it finds an event id or a list longer than 200 that is not the footprint grid.

## Part D: verify
Unit tests for every function above with hand-made fixtures whose answers you compute by hand. Then run the full build, and in your final reply paste: build time; number of teams and team-map files; for Cloud9 on lotus and for Sentinels on lotus, the top 5 attack habits (agent, ability, k/n, median t) and the Op players; the sites found per map with plant counts. Check these look sensible (for example Sentinels on lotus should show habits in roughly 25-40 of about 135 attack rounds) and fix anything that does not.

Do not commit. Do not modify docs/BRIEF.md or .junie/AGENTS.md. Update docs/PLAN.md.
