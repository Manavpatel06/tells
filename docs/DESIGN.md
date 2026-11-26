# Tells: design spec

## Idea
A film-room whiteboard. Coaches already scout on a board: a map, ink arrows, a ranked list of what the other team keeps doing. Tells is that board, drawn from data. The one memorable thing is the map: the footprint is drawn as a dot matrix (one dot per grid cell, dot size from intensity), and the opponent's habits sit on it as inked pins with tapered aim strokes. Everything around the map is quiet.

Not a gaming site: no neon, no dark "esports" chrome, no Riot art, no gradients, no glow, no glassy cards.

## Tokens
Color (CSS variables):
- `--board` #E9EDF0: cool whiteboard ground (page background)
- `--paper` #F7F9FA: panels and the print sheet
- `--ink` #1C2733: text and the footprint dots (dots at 18-55% opacity by intensity)
- `--attack` #B23A2E: attack-side marks (pins, strokes, bars)
- `--defense` #1E6A86: defense-side marks
- `--mark` #F1CF3F: highlighter, used only behind the currently selected habit row and its pin halo
- `--rule` #C9D1D8: hairlines inside tables only
Only the active side's ink is used on screen at a time. Contrast of text on board and paper is above 7:1.

Type: Archivo variable (self-host with @fontsource-variable/archivo; width axis 62-125).
- Team name: Archivo width 125, weight 700, 40/44 px. It is the page title and the only big type.
- Section and control text: width 100, weight 600, 15/20.
- Body: width 100, weight 400, 15/22, max 70 characters per line.
- Tables and numbers: width 75 (condensed), weight 500, 14/20, `font-variant-numeric: tabular-nums`.
Sentence case everywhere. No all-caps labels, no letter-spaced eyebrows, no monospace.

Spacing: 4 px base; 8, 12, 16, 24, 40. Radius: 2 px on controls, 0 on the map and the sheet. No shadows except a 1 px `--rule` border on panels.

## Layout (desktop, 1280+)
```
+--------------------------------------------------------------------------+
| Sentinels                          [lotus v]   ( Attack | Defense )  Sheet |
| 14 games on lotus, Jan-Aug 2025                                           |
+-------------------------------------------+------------------------------+
|                                           | Utility  Operator  Sites     |
|                                           |------------------------------|
|          MAP CANVAS (square, ~60%)        | 1 Viper  Poison Cloud        |
|   dot-matrix footprint, site letters,     |   37 of 135 rounds  ====|--  |
|   numbered pins + aim strokes             |   median 0.4 s  (0.2-1.1)    |
|                                           | 2 Fade   Prowler             |
|                                           |   34 of 135 ...              |
|                                           | ...                          |
+-------------------------------------------+------------------------------+
| Data: GRID official match data, VCT Americas, Masters, Game Changers NA    |
+--------------------------------------------------------------------------+
```
- Left aligned throughout. The header row holds the team picker (click the team name to open a searchable list), map select, the side segmented control, and "Print sheet".
- The right rail has three views: Utility, Operator, Sites. Rows are ranked by rounds, so the rank number is meaningful.
- Below 900 px the map stacks above the list, full width.

## Map canvas
- Square canvas sized to its container, device-pixel-ratio aware. North up, bounds from the map file.
- Footprint: for each grid cell with intensity > 0 draw a dot, radius 0.5 to 2.2 px scaled by intensity, `--ink` at matching opacity. No fills or contours.
- Sites: a 28 px circle outline in `--ink` 40% with the site name ("north site") next to it in 13 px.
- Utility pins: 18 px circle filled with the side ink, white rank number inside, a tapered stroke 60 px long along the aim direction (3 px at the pin to 0.5 px at the tip). Pin opacity from frequency (occasional habits 45%).
- Operator view: spots as rings whose radius grows with kill count, labelled with the count.
- Hover a pin or a row: both highlight (row gets the `--mark` highlighter, pin gets a `--mark` halo). Click locks the selection. Esc clears.

## Rows and confidence
- Frequency bar 120 px: filled to pct in the side ink, the 90% Wilson interval as a 1 px whisker with end ticks. Text beside it: "37 of 135 rounds".
- Thin sample (n < 8): bar drawn as a hatched outline, text "thin sample".
- Occasional (under 20%): row text at 70% opacity.
- Timing: "median 0.4 s after barrier drop (middle half 0.2-1.1 s)".
- Detail drawer (click a row): who casts it (player names with counts), interval numbers, and a sentence that states the habit in plain words.

## Print sheet
A separate route `/sheet` (and print stylesheet) for one team, one map, both sides: A4 or Letter landscape, paper background, two maps side by side (attack, defense) at 90 mm each with their top 5 pins, under each the top 5 habits as a table, Operator players and the site split. Black and two inks only, prints cleanly in greyscale (pins also carry their number).

## Motion
One moment only: when the team, map or side changes, pins draw in by rank (40 ms stagger, 160 ms each). Respect `prefers-reduced-motion`. No hover animations beyond the highlighter.

## Writing
- Empty state when a team has no map file: "No games on {map} for {team} in this data. Pick another map."
- Footer credits GRID as the data source and says Tells is not endorsed by Riot Games.
- Use coach words: attack, defense, barrier drop, pistol, eco, half buy, full buy, Op.
