# Methodology

## Rounds and timing

The pipeline uses valid VAL games (`session_valid == true`) from VCT Americas, Masters and Game Changers NA. It streams GRID event feeds and builds a round timeline from round-start, freezetime-end, round-end, ability, kill and plant events. Rolled-back rounds are discarded; summaries use completed rounds. The `round-ended-freezetime` event marks barrier drop (t = 0), and event times are reported as seconds after it. Team sides and player loadouts come from that event's full series state, falling back to its delta and then participant states when the state is missing.

Pistol rounds are rounds 1 and 13. For other rounds, the team's average player loadout value at barrier drop determines the type: below 2,000 is eco, 3,900 or higher is full buy, and values between those thresholds are half buy. Missing loadout values are unknown.

## Utility habits

Ability casts are considered from 0 through 30 seconds after barrier drop. The cast event is joined to its supplement by GRID event ID; only records with `quality == "ok"` and a nonzero view direction are used. Casts are grouped by side, agent and ability, then spatially clustered when cast origins are within 500 cm and aim directions are within 30 degrees. A spatial cluster is split when consecutive cast times differ by more than four seconds. A habit needs casts in at least five distinct rounds; its frequency uses rounds containing the habit over completed rounds played on that side. The position is the mean cast origin, aim is the normalized mean view direction, and timing is the interpolated first quartile, median and third quartile. Habits under 20% are marked occasional.

Each habit also records its `k`/`n` for pistol, eco, half-buy and full-buy rounds: rounds containing the habit over completed rounds of that type played on the same side. Pistol habits are clustered from pistol casts alone and need casts in at least three distinct rounds; their rates use the team's pistol-round denominator on that side. This lower minimum reflects the two pistol rounds in each game.

Percentages use a two-sided 90% Wilson score interval (z = 1.645). Samples with fewer than eight trials are marked thin. Counts are kept with the rates so percentages can be read in context.

## Operator profile

Kills are identified from the GRID weapon-kill data when the weapon is Operator; the player and side come from the killer and round context, and GRID's first-kill flag identifies first kills. Player shares are that player's Operator kills over the team's Operator kills on that side. Kill locations use the killer's position. Locations within 600 cm are clustered, and a spot is shown only when its cluster has at least three kills; its position is the cluster centroid. The all-maps view combines player totals across maps, while map spots remain limited to the selected map.

## Site hits

Plant events provide the plant position and time. Plant positions within 1,500 cm are clustered; clusters with at least ten plants define sites. Since the data has no map callouts, each site is named by its compass direction from map center, with a number when multiple sites share a direction. A site count is the number of attack rounds of that type with a plant at that site; its percentage uses all completed attack rounds of that type, including rounds without a plant. Plant timing is the median event time. The UI shows pistol, eco, half buy and full buy separately.

## Map footprint

All player positions available from kill participants, plants and ability cast origins across games on the map are binned into a 96 × 96 grid within the map bounds. Cell counts are scaled logarithmically to a 0–255 intensity range and shipped as an aggregate density image, not as individual events.

## Validation and limits

`python -m tells check --event "event name"` compares the number of distinct completed rounds in each game timeline with the total rounds in the official game score and reports mismatches. The event argument can be a substring of the event name; `--limit` and `--series-id` can narrow the check.

VCT Americas 2025 movement is sampled at 1 Hz and is less precise. Ability data has cast origins and aim directions, not ability landing points. Map sites are compass labels because GRID does not provide callouts. Operator samples can be small on an individual map, so show the counts and thin-sample label alongside rates.