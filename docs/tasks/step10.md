# Step 10: compare two teams

Read docs/BRIEF.md, docs/DESIGN.md and .junie/AGENTS.md first. This step is web only; the data files already contain everything needed.

## Why
A coach preparing a match wants their own team and the opponent on one screen: on this map, what does each side do at barrier drop, who holds the Op, where do they plant. Today that means switching teams back and forth.

## What to build
A compare view at `/compare?a=cloud9&b=sentinels&map=lotus&side=attack`:

1. Header: two team pickers (same searchable picker as the board), the map select limited to maps both teams have data for, and the Attack/Defense control. Side means the side of team A; team B is shown on the opposite side automatically (if A attacks, B defends), with a small "Swap sides" button that flips both. Selections live in the URL.
2. Two columns, A on the left in its side ink, B on the right in its side ink. Each column has: the map canvas (same drawing as the board, top 5 pins), then the top 5 habits as compact rows (rank, agent and ability, "k of n rounds, pct", median time), then Operator (all maps scope, top 2 players with "x of y Op kills, z first kills"), then for the attacking team the site split by round type.
3. A short line under the header that states the matchup in plain words, built from the data, for example: "Cloud9 attack vs Sentinels defense on Lotus: 13 and 14 games in this data."
4. When one team has no data on the chosen map, the column shows the empty state from DESIGN.md and the map select explains which maps both teams have.
5. Entry points: a "Compare" button in the board header (next to "Print sheet") that opens compare with the current team as A and the last other team viewed (or the first other team alphabetically) as B; and a "Back to board" link in the compare header.
6. Layout: two equal columns at 1280 px and wider; below 900 px the columns stack (A first). Print stylesheet fits one landscape page.

## Quality
Vitest tests for the URL state, the side pairing and swap, the shared-maps list, and the matchup sentence. `npm test`, `npm run build`, `npm run verify:browser` pass; extend the browser check to open `/compare?a=cloud9&b=sentinels&map=lotus&side=attack`, verify both columns render pins and rows, swap sides, and save `docs/screenshots/compare-cloud9-sentinels-lotus.png`. Look at it and fix anything that does not match DESIGN.md. Add one sentence about compare to README.md "What it shows".

Do not commit. Do not modify docs/BRIEF.md, docs/DESIGN.md or .junie/AGENTS.md. Update docs/PLAN.md.
