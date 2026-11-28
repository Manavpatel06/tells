# Product build plan

## Pipeline core
1. **Step 01 — Pipeline foundation (done).** Configure data paths, stream indexes and feeds, extract compact timeline records, load cast supplements, and cache one series; acceptance: synthetic tests cover all record types, rollbacks, timing, loadouts, and cache reuse.
2. **Step 02 — Feed and round validation (done).** Fix round-attempt rollback handling, compare completed timeline rounds with metadata scores, normalize side labels, and cache map bounds; acceptance: synthetic rollback, side/loadout, and map-bound fixtures pass, and the 10-series VCT Americas check reports zero mismatches.

## Aggregates
3. **Step 03 — Utility habits (done).** Cluster early casts by agent, ability, cast location, and aim; acceptance: synthetic habits verify round thresholds, timing, players, percentages, Wilson intervals, and sample flags.
4. **Step 04 — Operator profile (done).** Aggregate Operator kills, first kills, players, sides, and map spots; acceptance: synthetic rounds verify player shares, first kills, and the 600 cm/three-kill spot threshold.
5. **Step 05 — Site hits and confidence (done).** Summarize planted sites by round type and calculate Wilson intervals; acceptance: synthetic plant counts, compass centroids, no-plant rounds, and interval bounds pass.
6. **Step 06 — Aggregate data output (done).** Build team/map/side summaries and coarse map footprints; acceptance: the full build writes map and team aggregate JSON with sample counts and no event-level data.

## Web app
7. **Step 07 — Scouting dashboard (done).** Add team, map, and side selectors with the canvas map and scouting summaries; acceptance: a local build renders aggregate data without a backend.
8. **Step 08 — Analyst details (done).** Show utility habits, Op spots, site splits, counts, and confidence labels; acceptance: every displayed percentage includes its numerator and denominator.

## Scouting sheet
9. **Step 09 — Printable one-page sheet (done).** Present top habits, Op players, and site splits for the selected matchup; acceptance: browser print output fits one readable page.

## Polish
10. **Step 10 — Team comparison (done).** Compare two teams on one map with opposite-side summaries, shared-map selection, all-map Operator profiles, attack site splits, responsive layout and a landscape print view; acceptance: URL state, side pairing, shared maps and matchup copy have unit tests, and browser checks render and swap both columns.

## Review fixes
11. **Step 04 — Review fixes.** Split utility habits on timing gaps after spatial clustering, generate all-map Operator profiles and cache current supplement joins; acceptance: synthetic timing, profile and cache tests pass, and no-change rebuilds complete under two minutes.
12. **Web review.** Refine the print sheet, add map/all-map Operator scope, correct singular wording, improve the team picker and habit frequency layout, and move north orientation into the map; acceptance: updated screenshots, browser checks, and one-page landscape print output.