# Step 03: the web app

Read docs/BRIEF.md, docs/DESIGN.md, .junie/AGENTS.md and docs/PLAN.md first. docs/DESIGN.md is the visual spec; follow it exactly (tokens, type, layout, map drawing, rows, motion, writing).

Build `web/` with Vite + React + TypeScript (no UI kit, plain CSS with the CSS variables from DESIGN.md, Archivo via @fontsource-variable/archivo). It reads only the JSON in `web/public/data/` produced by the pipeline. Look at the real files there first and write TypeScript types that match them exactly (`src/data/types.ts`) plus a small loader with caching.

## Screens
1. Main view at `/`: header (team picker with search, map select limited to maps the team has data for, Attack/Defense segmented control, "Print sheet" button), the map canvas, and the right rail with Utility, Operator and Sites views as in DESIGN.md. Default selection: Cloud9 on the map where Cloud9 has the most games, attack side.
2. Selection in the URL (`?team=cloud9&map=lotus&side=attack&view=utility`) so a link opens the same board.
3. Habit detail drawer: who casts it with counts, interval numbers, and one plain sentence built from the data, for example "Viper casts Poison Cloud from the attacker side of mid in 37 of 135 attack rounds (27%, 90% range 21-34%), usually 0.4 s after barrier drop."
4. Print sheet at `/sheet?team=..&map=..`: both sides side by side as described in DESIGN.md, with a print stylesheet that fits one landscape page.
5. Empty and error states exactly as worded in DESIGN.md.

## Map canvas (`src/map/`)
Pure functions for coordinate transforms (world cm to canvas px using the map bounds, north up), dot sizing from intensity, pin layout and aim stroke geometry, with unit tests (Vitest). Drawing code calls these. Handle devicePixelRatio and resize.

## Quality
- Vitest tests for data shaping (sorting, labels, the plain sentence, Wilson text formatting) and map math. `npm test` passes, `npm run build` passes with no TypeScript errors.
- Keyboard: every control reachable, visible focus ring in `--ink`, Esc clears selection, arrow keys move through habit rows.
- Responsive to 375 px wide as in DESIGN.md.
- `vercel.json` for a static SPA deploy (rewrite all routes to index.html).
- Run the dev server, open it in a headless browser (Playwright is fine: add it as a dev dependency) and save screenshots of the main view (Cloud9 lotus attack, utility view; Sentinels lotus operator view) and the sheet to `docs/screenshots/`. Look at them and fix anything that does not match DESIGN.md before you finish.

Do not commit. Do not modify docs/BRIEF.md, docs/DESIGN.md or .junie/AGENTS.md. Update docs/PLAN.md. In your final reply list the files created, test counts and the screenshot paths.
