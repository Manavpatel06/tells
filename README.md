# Tells

Live: https://tells-eight.vercel.app · Demo video: https://youtu.be/R-x_2PI345E

Tells is a VALORANT scouting board for coaches and analysts preparing for an opponent: it puts early utility habits, Operator profiles and attack site hits on a map, with counts so staff can judge how much evidence supports each pattern.

## What it shows

- **Utility habits:** common early-round casts, with cast location, aim, frequency and timing after barrier drop.
- **Operator profile:** Operator kills and first kills by player, split by side, with map spots where there are enough kills.
- **Site hits:** attack plants by site and round type, including pistol, eco and full buy rounds.
- **Confidence:** counts accompany percentages; detail views show 90% Wilson ranges, and samples under eight are marked thin.
- **Scouting sheet:** a one-page printable summary for both sides.
- **Team comparison:** compare two teams’ utility habits, all-map Op profiles and attack site splits on the same map, with one team shown on each side.

For example, on Lotus attack Cloud9's Viper throws the same Poison Cloud in **39 of 155 rounds (25%, 90% range 20-31%)**, a median **0.7 seconds after barrier drop**. Across 45 Cloud9 games on 10 maps, OXY takes **49 of the team's 55 Operator kills**, all on defense, 16 of them first kills.

## Screenshots

![Cloud9 Lotus attack utility habits](docs/screenshots/cloud9-lotus-attack-utility.png)

![Cloud9 all-maps Operator profile](docs/screenshots/cloud9-all-maps-operator.png)

![Cloud9 Lotus scouting sheet](docs/screenshots/cloud9-lotus-sheet.png)

![Sentinels Lotus Operator profile](docs/screenshots/sentinels-lotus-attack-operator.png)

![Cloud9 and Sentinels Lotus comparison](docs/screenshots/compare-cloud9-sentinels-lotus.png)

## Run it

Clone this project and the hackathon data repository side by side. From the parent directory, for example:

```powershell
git clone https://github.com/Manavpatel06/tells.git tells
git clone https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git
cd tells
$env:STL_DATA_DIR = "..\stl-hackathon-2026-grid-starter"
pip install -e pipeline
python -m tells build
```

Then start the web app:

```powershell
cd web
npm install
npm run dev
```

The web app also runs directly from the aggregate JSON already committed under `web/public/data`; it does not need the data repository unless you are rebuilding the aggregates.

## Data and licence

Match data comes from GRID through the Cloud9 hackathon data repository, which is not included here. Only aggregate results are committed; the raw feeds and per-event caches are not. The code is licensed under MIT; the match data is governed by its separate hackathon licence.

## Built with

Python, Vite, React, TypeScript and Canvas. JetBrains Junie, an AI coding agent, built the code from the task files in `docs/tasks`, implementing each requested step and checking it against the project tests.