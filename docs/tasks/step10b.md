# Step 10b: compare view polish

From docs/screenshots/compare-cloud9-sentinels-lotus.png:

1. Site hits: hide a round-type block when it has 0 rounds (the "Other, 0 rounds, 0 plants" block).
2. No middle dots as separators anywhere in the app (DESIGN.md): "All maps · 0 Op kills" becomes "All maps, 0 Op kills"; "13 rounds · 11 plants" becomes "13 rounds, 11 plants". Search the whole web/src for " · " and fix each one, board and sheet included.
3. "Back to board" in the compare header must look like the other header buttons (same border, ink text), not a blue link.
4. Site names are title-cased in compare ("South Site") but lower case elsewhere ("south site"). Use the lower-case form everywhere.

Tests, `npm run build`, `npm run verify:browser` pass; refresh the compare screenshot. Do not commit.
