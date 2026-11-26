# Step 05: finish the board and write the docs

Read docs/BRIEF.md, docs/DESIGN.md and .junie/AGENTS.md first.

## Fixes
1. In docs/screenshots/cloud9-lotus-attack-utility.png only pin 1 is visible and it has no aim stroke. Find out whether this is the draw-in animation being captured early or a real rendering bug, and fix the cause. The screenshot script must wait for the draw-in to finish (or emulate prefers-reduced-motion) so screenshots show the final board. All top 10 pins with their aim strokes must be visible.
2. Sheet Operator line reads "3 Op kills out of 3 Op kills": write "3 of 3 Op kills, 2 first kills".
3. The "This map / All maps" switch: the selected option must be clearly selected (filled with the side ink, white text), like the Attack/Defense control.
4. Operator view, All maps scope: the map cannot show spots from other maps. Under the map write "Op spots are shown for this map only" and draw this map's spots if any; when there are none on this map, the legend says "No Op spots on this map".
5. Sites view on defense: say "Site hits are measured on attack." like the sheet.

## Docs (plain, specific, no marketing language)
1. `README.md` at the root for judges and coaches:
   - One paragraph: what Tells is and who it is for.
   - Live demo link placeholder line `Live: (link)` near the top; screenshots from docs/screenshots.
   - What it shows (utility habits, Operator profile, site hits, confidence, scouting sheet), with one real example sentence taken from the built data for Cloud9.
   - How to run it: clone this repo and the hackathon data repo side by side, set STL_DATA_DIR, `pip install -e pipeline`, `python -m tells build`, `cd web && npm install && npm run dev`. The web app also runs straight from the aggregate JSON already committed in `web/public/data`.
   - Data and licence: data from GRID via the Cloud9 hackathon data repo, not included here; only aggregate results are committed; MIT licence for the code.
   - Built with: Python, Vite, React, TypeScript, canvas; JetBrains Junie (AI coding agent) built the code from task files in docs/tasks; say briefly how.
2. `docs/METHODOLOGY.md`: how rounds, barrier drop, round types, habit clustering (500 cm, 30 degrees, 4 s time split, k >= 5), Wilson intervals, Operator profiles, site detection and the map footprint are computed; the validation against official scores (`python -m tells check`); known limits (VCT Americas 2025 movement sampled at 1 Hz, no ability landing points in the data, sites named by compass because the data has no callouts, small Op samples per map).

## Verify
`python -m pytest -q`, `npm test`, `npm run build`, `npm run verify:browser` pass. Refresh all screenshots and look at each one.

Do not commit. Do not modify docs/BRIEF.md, docs/DESIGN.md or .junie/AGENTS.md.
