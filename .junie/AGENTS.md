# Project guidelines for Tells

Read docs/BRIEF.md before any task. It is the source of truth for scope and the data licence rules.

## Hard rules
- Running the pipeline (`python -m tells check`, `python -m tells build`) on the local data repo is expected and allowed. Never copy raw hackathon data into this project, commit it or deploy it. The data repo is outside this project (STL_DATA_DIR, default `../stl-hackathon-2026-grid-starter`). Derived per-event caches go only in `.cache/`, which is git-ignored. Only aggregate JSON goes to `web/public/data/`.
- Test fixtures are small hand-written synthetic files under `pipeline/tests/fixtures/`, never excerpts of real feeds.
- Do not run `git commit` or `git push`; leave changes staged or unstaged for review.
- Do not print whole GRID envelopes; a full seriesState is huge.

## Code style
- Python 3.13, standard library first; dependencies: zstandard, pytest. Type hints everywhere. Pure functions for every algorithm (clustering, timing, round typing, Wilson interval) so they can be unit tested without data.
- Web: Vite + React + TypeScript, no UI kit. Plain CSS with CSS variables. Canvas for the map.
- Small modules, clear names, no comments that restate the code.
- Every task ends with the tests passing: `python -m pytest -q` in `pipeline/` and `npm test` in `web/` once it exists.

## Writing
- User-facing text is plain, short, and uses VALORANT terms coaches use (attack/defense, barrier drop, pistol, eco, full buy, Op).
- Every percentage shown to a user is shown with its counts.
