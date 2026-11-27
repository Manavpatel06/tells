# Step 08: "All maps" must mean all maps

Read .junie/AGENTS.md first.

The all-maps Operator profile for Cloud9 shows OXY with 30 Op kills on defense (34 for the team). Counting directly over every valid Cloud9 game in the covered events gives OXY 49 and mitch 6. The difference is most likely that `_all.json` only sums maps where the team has a per-map file (at least 4 games). The all-maps profile must use every valid game of the team in the covered events, regardless of the per-map file threshold; `map_counts` lists every map with at least one Op kill.

1. Fix it, with a synthetic test where a team has 5 games on one map and 2 on another and both count in `_all`.
2. Rebuild, then report Cloud9 and Sentinels all-maps Operator totals per player per side.
3. Under the Operator list in All maps scope, state the coverage: "Across {n} games on {m} maps."
4. pytest, `npm test`, `npm run build`, `npm run verify:browser` pass; refresh the all-maps screenshot.

Do not commit.
