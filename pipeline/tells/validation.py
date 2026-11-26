from collections.abc import Mapping, Sequence
from typing import Any

from tells.timeline import RoundEnd


def _game_id(row: Mapping[str, Any]) -> str | None:
    value = row.get("game_id") or row.get("id")
    return str(value) if value is not None else None


def _round_score(row: Mapping[str, Any]) -> int | None:
    score_columns = (
        ("team1_score", "team2_score"),
        ("team_1_score", "team_2_score"),
        ("team1_rounds_won", "team2_rounds_won"),
        ("team_1_rounds_won", "team_2_rounds_won"),
    )
    for left_key, right_key in score_columns:
        try:
            return int(row[left_key]) + int(row[right_key])
        except (KeyError, TypeError, ValueError):
            continue
    return None


def round_score_mismatches(
    round_ends: Sequence[Mapping[str, Any] | RoundEnd],
    games: Sequence[Mapping[str, Any]],
) -> list[tuple[str, int, int]]:
    """Return (game id, timeline rounds, score rounds) for differing totals."""
    rounds_by_game: dict[str, set[int]] = {}
    for record in round_ends:
        if isinstance(record, RoundEnd):
            game_id, round_no = record.game_id, record.round_no
        else:
            game_id = _game_id(record)
            try:
                round_no = int(record["round_no"])
            except (KeyError, TypeError, ValueError):
                continue
        if game_id is not None:
            rounds_by_game.setdefault(game_id, set()).add(round_no)

    mismatches: list[tuple[str, int, int]] = []
    for game in games:
        game_id = _game_id(game)
        score = _round_score(game)
        if game_id is None or score is None:
            continue
        timeline_rounds = len(rounds_by_game.get(game_id, set()))
        if timeline_rounds != score:
            mismatches.append((game_id, timeline_rounds, score))
    return mismatches