# Step 09: habit detail must open where the user is looking

Read docs/DESIGN.md and .junie/AGENTS.md first.

1. Clicking a habit row opens `section.detail-drawer`, but it is rendered after the whole habit list (about 5,400 px down at 1920 x 1080 with 42 habits), so nothing visible happens. Change it so the detail replaces the list inside the right rail: the rail shows a "Back to habits" button at the top, then the detail (agent and ability, the plain sentence, the interval line, who casts it with counts, timing, and the round-type counts from step 06). Esc or "Back to habits" returns to the list scrolled to the same row, with that row still selected. The map keeps the selected pin highlighted while the detail is open. Arrow keys still move through rows when the list is shown.
2. In the Operator view the map footprint dots look green-tinted in screenshots. Footprint dots must always be `--ink` at the intensity opacity (DESIGN.md); only pins, strokes and Op spots use the side ink.
3. The detail sentence shows "90% range 19.9-31.3%"; round the range to whole percents in the sentence ("20-31%"), keep one decimal only in the interval line.
4. Browser check: click habit 3 for Cloud9 lotus attack and assert the detail is inside the viewport; screenshot `docs/screenshots/cloud9-habit-detail.png` and look at it.

pytest, `npm test`, `npm run build`, `npm run verify:browser` pass. Do not commit.
