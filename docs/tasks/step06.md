# Step 06: loading state and round-type filter

Read docs/BRIEF.md, docs/DESIGN.md, docs/METHODOLOGY.md and .junie/AGENTS.md first.

## 1. Loading state
While index.json and the team file load, the header currently shows "Tells" and "No games on Lotus", then jumps to the real team. Show nothing misleading while loading: keep the header area at its final height with the team name and game count shown as quiet placeholder bars (`--rule` colour, no animation), and show "No games on {map} for {team} in this data. Pick another map." only after loading has finished and the file is really missing. Add a test for the state logic.

## 2. Habits by round type
Coaches prepare pistol rounds separately. In the pipeline, for every habit also count rounds by round type: for each of pistol, eco, half, full give k (rounds of that type with the habit) and n (rounds of that type the team played on that side). Also compute habits for pistol rounds alone (same clustering, k >= 3 because there are only two pistols per map; mark n < 8 as thin as usual), stored as `pistol_habits` per side.

In the web Utility view add a quiet filter row under the header: "All rounds / Pistol / Eco / Half buy / Full buy". All rounds shows the current list. Pistol shows `pistol_habits`. The other types re-rank the normal habits by their k/n for that type and hide habits with k < 3. Row text uses that type's numbers ("6 of 9 attack pistols"). The URL keeps the filter (`rounds=pistol`). The sheet gains a small "Pistol rounds" table per side under Top habits (top 3).

Update docs/METHODOLOGY.md for the new numbers.

## 3. Verify
Pipeline and web tests for the new logic. Rebuild data. `npm test`, `npm run build`, `npm run verify:browser` pass. Add screenshot `docs/screenshots/cloud9-lotus-attack-pistol.png` and look at it. In the final reply give Cloud9 lotus attack pistol habits (k/n) and the top 3 full-buy habits.

Do not commit. Do not modify docs/BRIEF.md, docs/DESIGN.md or .junie/AGENTS.md.
