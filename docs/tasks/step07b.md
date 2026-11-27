# Step 07b: game id regression from step 07

Read .junie/AGENTS.md first (the hard rules were clarified: running `python -m tells check` and `python -m tells build` on the local data is expected).

## Regression
After step 07, `python -m tells check --event "VCT Americas - Stage 2 2025" --limit 10 --diagnose` reports `round_ends=0` for every series and 24 mismatches (it was 0 mismatches before). Cause: `_game_id` now prefers the id nested in actor/target state (`state.game.id`). In GRID, a participant's nested per-game object carries the participant's own id (a player's `state.game.id` equals the player id, a team's equals the team id), so `team-won-round` and other events get attached to a non-existent game.

## Correct rule for the game id of an event
1. `seriesStateDelta.games[0].id` when present (the delta only contains the game the event touched).
2. If the actor or target `type` is `game`, its `id`.
3. Otherwise the current game pointer from `series-started-game`.
4. Only if there is no pointer: from the full `seriesState.games`, the game that is started and not finished, else the last game.
Never use ids nested inside player or team states as game ids. Note that a full `seriesState` lists every game of the series, finished ones first, so `games[0]` is wrong from map 2 on; `_first_game_snapshot` already matches by game id, keep that.

Add synthetic tests: a two-map series where map 2's `round-ended-freezetime` carries a full state listing both games, and a `team-won-round` whose team state has a nested `game.id` equal to the team id. Both must attach to the right game.

## Then
1. `python -m tells check --event "VCT Americas - Stage 2 2025" --limit 10 --diagnose` must show 0 mismatches. Paste the round-type summary line. Expected roughly pistol 8%, eco 15-25%, half 10-20%, full 50-65%. If it is far off, investigate the loadout reading before continuing.
2. `python -m tells build` (full rebuild; it may take a while because the cache version changed; run it in the background and poll if a single command would exceed your time limit).
3. Report Cloud9 lotus attack round-type counts, pistol habits, top 3 full-buy habits.
4. pytest, `npm test`, `npm run build`, `npm run verify:browser` pass; refresh screenshots.

Do not commit.
