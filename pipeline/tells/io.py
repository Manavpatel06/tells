import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from tells.config import STL_DATA_DIR


def read_jsonl_zst(path: str | Path) -> Iterator[dict[str, Any]]:
    """Stream JSON objects from a zstandard-compressed JSON Lines file."""
    import zstandard

    with zstandard.open(path, "rt", encoding="utf-8") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def _data_dir(data_dir: str | Path | None) -> Path:
    if data_dir is None:
        return STL_DATA_DIR
    return Path(data_dir)


def load_series_index(data_dir: str | Path | None = None) -> list[dict[str, str]]:
    return _read_csv(_data_dir(data_dir) / "val" / "series.csv")


def load_games(data_dir: str | Path | None = None) -> list[dict[str, str]]:
    games = _read_csv(_data_dir(data_dir) / "meta" / "games.csv")
    return [
        game
        for game in games
        if game.get("title", "val").lower() == "val"
        and game.get("session_valid", "true").strip().lower()
        in {"true", "1", "yes"}
    ]


def load_rosters(data_dir: str | Path | None = None) -> list[dict[str, str]]:
    rosters = _read_csv(_data_dir(data_dir) / "meta" / "rosters.csv")
    return [
        roster
        for roster in rosters
        if roster.get("title", "val").lower() == "val"
    ]


def load_teams(data_dir: str | Path | None = None) -> list[dict[str, str]]:
    teams = _read_csv(_data_dir(data_dir) / "meta" / "teams.csv")
    return [team for team in teams if team.get("title", "val").lower() == "val"]


def load_players(data_dir: str | Path | None = None) -> list[dict[str, str]]:
    players = _read_csv(_data_dir(data_dir) / "meta" / "players.csv")
    return [player for player in players if player.get("title", "val").lower() == "val"]