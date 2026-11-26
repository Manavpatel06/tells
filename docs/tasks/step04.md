# Step 04: review fixes

Read docs/BRIEF.md, docs/DESIGN.md and .junie/AGENTS.md first. Review notes from the current screenshots in docs/screenshots/.

## Pipeline
1. **Split habits by timing.** A cluster can mix a smoke thrown at barrier drop with the same smoke thrown 12 s later (Cloud9 lotus attack habit 1: median 10.6 s, middle half 0.3-14.6 s). After spatial clustering, split each cluster on time: sort cast times and start a new sub-cluster where the gap between consecutive times is larger than 4 s. Keep the k >= 5 rule after splitting. Add tests.
2. **Operator across all maps.** Per map the Op sample is tiny. Add `web/public/data/teams/{slug}/_all.json` with the Operator profile for the team across every map (players, kills, first kills, share with Wilson interval, per-map counts per player), per side. Keep per-map Op data too.
3. **Faster rebuild.** Measure where `python -m tells build` spends its time and make a no-change rebuild take under 2 minutes (for example cache the supplement join per series in `.cache/`, never re-stream feeds whose cache is current). Report before and after times.
Rebuild the data afterwards.

## Web
1. **Sheet route** (`/sheet`): it must not show the board header, map select, side control or the board's buttons. It has its own small toolbar ("Back to board", "Print") that is hidden when printing, with no overlap. Maps on the sheet are drawn exactly like the board map (dot matrix on paper, pins and strokes), each about 90 mm wide on paper, with legend text under the map, not floating beside it. The defense column replaces "Site split / No site hit data" with "Site hits are measured on attack." Fit one A4/Letter landscape page.
2. **Operator view**: add a scope switch "This map / All maps" (default All maps when the team has fewer than 8 Op kills on this map). Show per-map counts in the detail.
3. **Wording**: correct plurals everywhere ("1 Op kill", "1 first kill", "1 round"). Do not join phrases with middle dots; use separate lines or commas, per DESIGN.md. Agent and ability as "Omen, Dark Cover" or two styled spans.
4. **Team picker**: replace the small "v" with a proper disclosure affordance (a chevron icon drawn in CSS or SVG next to the team name, 16 px, aligned to the cap height) and make the whole name a button with a visible focus ring.
5. **Habit rows**: put the percentage right after "62 of 155 rounds" instead of far to the right; keep the bar and whisker under it.
6. **Map legend line** under the board map: "Player footprint" and "Top 10 of 53 utility habits" are fine; drop the lone "North ↑" in the middle and instead draw a small N arrow in the map's top-left corner.

## Verify
Tests for the new pipeline logic and for the plural helper. `npm test`, `npm run build`, `npm run verify:browser` pass. Update the three screenshots, add `docs/screenshots/cloud9-all-maps-operator.png`, and look at each one before finishing. Report the habit list for Cloud9 lotus attack (top 5 with k/n and median and middle half), and the Cloud9 all-maps Operator players.

Do not commit. Do not modify docs/BRIEF.md, docs/DESIGN.md or .junie/AGENTS.md. Update docs/PLAN.md.
