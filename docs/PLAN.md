# Product build plan

## Pipeline core
1. **Step 01 — Pipeline foundation (done).** Configure data paths, stream indexes and feeds, extract compact timeline records, load cast supplements, and cache one series; acceptance: synthetic tests cover all record types, rollbacks, timing, loadouts, and cache reuse.
2. **Step 02 — Feed and round validation.** Verify event ordering, valid sessions, round types, and map bounds; acceptance: hand-written fixtures establish expected values and malformed records are handled safely.

## Aggregates
3. **Step 03 — Utility habits.** Cluster early casts by agent, ability, cast location, and aim; acceptance: known synthetic casts form expected habits and respect minimum-count and occasional thresholds.
4. **Step 04 — Operator profile.** Aggregate Operator kills, first kills, players, sides, and map spots; acceptance: synthetic rounds produce exact player shares and spot counts.
5. **Step 05 — Site hits and confidence.** Summarize planted sites by round type and calculate Wilson intervals; acceptance: fixture counts and interval bounds match hand-calculated results.
6. **Step 06 — Aggregate data output.** Build team/map/side summaries and coarse map footprints; acceptance: output contains only aggregate JSON with sample counts.

## Web app
7. **Step 07 — Scouting dashboard.** Add team, map, and side selectors with the canvas map and scouting summaries; acceptance: a local build renders aggregate data without a backend.
8. **Step 08 — Analyst details.** Show utility habits, Op spots, site splits, counts, and confidence labels; acceptance: every displayed percentage includes its numerator and denominator.

## Scouting sheet
9. **Step 09 — Printable one-page sheet.** Present top habits, Op players, and site splits for the selected matchup; acceptance: browser print output fits one readable page.

## Polish
10. **Step 10 — Coverage, accessibility, and release checks.** Validate target event coverage, responsive layout, and data licensing; acceptance: project tests pass, no raw data is tracked, and all user-facing claims show sample sizes.