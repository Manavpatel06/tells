# Step 07: round types are miscounted

Read .junie/AGENTS.md and docs/METHODOLOGY.md first.

## Problem
Cloud9 lotus attack currently splits 155 rounds into pistol 13, eco 49, half 79, full 14. Pro teams full-buy far more often. A direct check of real feeds shows the team average `loadoutValue` at `round-ended-freezetime` has these percentiles over 320 team-rounds: 10% 850, 20% 2410, 30% 3180, 40% 4090, 50% 4560, 70% 5240, 90% 5830. With the 2000 / 3900 thresholds that is roughly 20% eco and 60% full, not 32% and 9%.

## Likely cause
`round-ended-freezetime` events carry `includesFullState: true`; the complete state is in `event.seriesState` (not `seriesStateDelta`): `seriesState.games[]` (pick the game whose id is the current game) → `teams[]` → `players[]` with `loadoutValue`, plus `teams[].side`. The current code reads the delta first and then falls back to player states observed later in the round (after deaths and pickups), which gives wrong loadouts. Earlier `--diagnose` output showed `starts_with_sides=0` before the participant fallback was added, which confirms the full state was never read.

## Fix
1. Read sides and per-player loadouts at barrier drop from the full `seriesState` of the `round-ended-freezetime` event (fall back to the delta, then to participant states, only when the full state is missing). Keep the fallback order explicit and tested with a synthetic fixture that has a full state.
2. Add to `python -m tells check --diagnose` a line with the round-type distribution per series, and a summary over the checked series.
3. Bump the cache version, rebuild, and report the Cloud9 lotus attack distribution and the overall distribution for VCT Americas - Stage 2 2025 (expect roughly: pistol 8%, eco 15-25%, half 10-20%, full 50-65%). If it is far off, investigate before finishing.
4. Rerun the step 06 report: Cloud9 lotus attack pistol habits and top 3 full-buy habits.

Tests, `npm test`, `npm run build`, `npm run verify:browser` must pass. Refresh screenshots. Do not commit.
