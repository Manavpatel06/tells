# How Tells was built with AI

Tells was built in a few days by one person with two AI tools in two different roles:

- **JetBrains Junie (CLI)** wrote the code. Every line in `pipeline/` and `web/` came from Junie working through a task file.
- **Claude** was my planning and review partner. I used it to explore the GRID data, write the brief, the design spec and each task file, and check Junie's work against the real data before anything was committed.

I made the product calls (which track, what a coach needs, what ships) and owned the repository. Neither tool committed or pushed anything; every commit was reviewed first.

## The loop

1. **Explore before writing anything.** Before the repo existed, I prototyped against the data repo with Claude to check that the idea held up: Sentinels on Lotus really do throw the same Viper cloud in about a quarter of attack rounds. If the habits had not been in the data, there would be no project.
2. **Write the rules down once.** [`docs/BRIEF.md`](docs/BRIEF.md) (what and why), [`docs/DESIGN.md`](docs/DESIGN.md) (how it should look) and [`.junie/AGENTS.md`](.junie/AGENTS.md) (hard rules: never commit the licensed data, synthetic test fixtures only, no commits by the agent, tests must pass).
3. **One task file per step.** [`docs/tasks/`](docs/tasks) holds every instruction Junie received, in order. Each one ends with checks Junie had to run and numbers it had to report back.
4. **Run Junie headless.** `junie --task "Carry out docs/tasks/stepNN.md"` on my Windows laptop, logged to a file. A step took between 5 and 60 minutes.
5. **Verify independently.** After each step I did not trust the summary. I re-ran the tests, the score check and the build, and compared numbers with direct counts from the raw feeds. Screenshots from Junie's own browser check were read before every merge.
6. **Turn findings into the next task.** Anything wrong became the next task file, with the evidence in it.

| Step | What Junie built | What review caught |
|---|---|---|
| 01 | Feed reader, round timeline, ability supplement join, cache | A rolled-back round would also delete its replay |
| 02 | Habits, Operator profile, site hits, map footprint, `tells check` | Junie itself found and fixed teams arriving keyed by id, and "attacker"/"defender" labels; one map was off by a round |
| 03 | The web board, dot-matrix map, printable sheet | Sheet showed board controls, maps rendered grey and blocky, plurals |
| 04 | Habits split by timing, all-maps Operator view, 0.7 s rebuilds | Operator view per map had 2 or 3 kills, too thin to use |
| 05 | README and methodology | Screenshot caught the pin animation mid-way |
| 06 | Habits by round type, pistol view | Full buys were 9% of rounds; real data says about 60% |
| 07 / 07b | Loadouts read at barrier drop | The fix attached every round end to a game that did not exist (24 mismatches); caught by the score check before the data was overwritten |
| 08 | All-maps Operator covers every game | Raw feeds count 49 Op kills for OXY; the app showed 30 |
| 09 | Habit detail in the rail | Recording the demo showed the detail opening 5,000 px below the screen |
| 10 / 10b | Compare two teams on one map, side by side, with swap and print | Screenshot review: empty round-type blocks, stray separators, inconsistent site-name casing |

## Guardrails that mattered

- **A ground truth the agent cannot argue with.** `python -m tells check` compares every rebuilt game with the official score. It turned "looks plausible" into a number, and it is how the step 07 regression was caught in under two minutes.
- **Raw counts from a second path.** The pipeline's answers were spot-checked with small independent scripts over the raw feeds (Operator kills by player and side, loadout percentiles). Two real bugs came from this.
- **Licence rules in the agent's guidelines.** The data may not be committed or redistributed, so `.gitignore`, the guidelines and a test that scans the published JSON for event ids all enforce "aggregates only". Training opt-out was switched on for the AI tools that touched the data, as the data licence asks.
- **Synthetic fixtures.** Every test fixture is hand-written, so the repository contains no match data while every algorithm is still tested with known answers.

## What worked and what did not

- Junie was fast and thorough on well-specified work: given the exact rule for which game an event belongs to, it fixed the code, wrote the regression fixture and rebuilt in one pass.
- It was weakest when a rule could be read two ways. "Never read raw data" was taken to mean "do not run the pipeline", so one step stopped before rebuilding. Rewording the guideline fixed it.
- Its own summaries were accurate about what it did but not about whether the numbers made sense. Every real bug after step 02 was caught by checking results against the game, not the tests.
- Writing the evidence into the task (percentiles, expected ranges, the exact failing count) got better fixes than describing the symptom.

## The demo video

Recorded from the live site with a scripted headless browser, one take per scene, timed to the narration. The narration is text-to-speech from a written script; every number in it was checked against the published data.
