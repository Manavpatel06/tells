from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, TypeAlias


@dataclass(frozen=True)
class RoundStart:
    game_id: str
    round_no: int
    barrier_drop_at: str | None
    team_sides: dict[str, str]
    team_loadout: dict[str, float]


@dataclass(frozen=True)
class AbilityCast:
    game_id: str
    round_no: int
    t: float
    player_id: str
    team_id: str | None
    side: str | None
    ability: str | None
    event_id: str | None


@dataclass(frozen=True)
class Kill:
    game_id: str
    round_no: int
    t: float | None
    killer_id: str
    killer_team_id: str | None
    side: str | None
    victim_id: str
    weapon: str | None
    first_kill: bool
    killer_xy: tuple[float, float] | None
    victim_xy: tuple[float, float] | None


@dataclass(frozen=True)
class Plant:
    game_id: str
    round_no: int
    t: float | None
    player_id: str
    team_id: str | None
    xy: tuple[float, float] | None


@dataclass(frozen=True)
class RoundEnd:
    game_id: str
    round_no: int
    winner_team_id: str | None


TimelineRecord: TypeAlias = RoundStart | AbilityCast | Kill | Plant | RoundEnd


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_id(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _nested_game_id(container: Mapping[str, Any]) -> str | None:
    for key in ("game", "gameState"):
        game = _mapping(container.get(key))
        game_id = _as_id(game.get("id") or game.get("gameId"))
        if game_id is not None:
            return game_id
    return _as_id(container.get("gameId"))


def _games_from_state(state: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    games = state.get("games")
    if isinstance(games, Mapping):
        return [_mapping(game) for game in games.values()]
    if isinstance(games, list):
        return [_mapping(game) for game in games]
    return []


def _game_id(event: Mapping[str, Any], current_game_id: str | None) -> str | None:
    for state_key in ("seriesStateDelta", "seriesState"):
        state = _mapping(event.get(state_key))
        games = _games_from_state(state)
        if games:
            candidate = _as_id(games[0].get("id") or games[0].get("gameId"))
            if candidate is not None:
                return candidate

    for participant_key in ("actor", "target"):
        participant = _mapping(event.get(participant_key))
        participant_type = participant.get("type")
        if participant_type == "game":
            game_id = _as_id(participant.get("id"))
            if game_id is not None:
                return game_id
        for state_key in ("state", "stateDelta"):
            state = _mapping(participant.get(state_key))
            game_id = _nested_game_id(state)
            if game_id is not None:
                return game_id
    return current_game_id


def _round_no(event: Mapping[str, Any], current_round: int | None) -> int | None:
    for participant_key in ("target", "actor"):
        participant = _mapping(event.get(participant_key))
        for state_key in ("state", "stateDelta"):
            state = _mapping(participant.get(state_key))
            sequence_number = state.get("sequenceNumber")
            if sequence_number is not None:
                try:
                    return int(sequence_number)
                except (TypeError, ValueError):
                    pass
    return current_round


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _elapsed(event: Mapping[str, Any], envelope: Mapping[str, Any], barrier: str | None) -> float | None:
    barrier_time = _datetime(barrier)
    occurred_at = _datetime(event.get("occurredAt") or envelope.get("occurredAt"))
    if barrier_time is None or occurred_at is None:
        return None
    return (occurred_at - barrier_time).total_seconds()


def _position(participant: Mapping[str, Any]) -> tuple[float, float] | None:
    for state_key in ("state", "stateDelta"):
        state = _mapping(participant.get(state_key))
        candidates = [state, _mapping(state.get("game"))]
        for candidate in candidates:
            position = _mapping(candidate.get("position"))
            if "x" in position and "y" in position:
                try:
                    return float(position["x"]), float(position["y"])
                except (TypeError, ValueError):
                    continue
    return None


def _team_id(participant: Mapping[str, Any]) -> str | None:
    state = _mapping(participant.get("state"))
    state_delta = _mapping(participant.get("stateDelta"))
    return _as_id(
        state.get("teamId")
        or state_delta.get("teamId")
        or participant.get("teamId")
    )


def _first_game_snapshot(event: Mapping[str, Any], game_id: str) -> Mapping[str, Any]:
    for state_key in ("seriesStateDelta", "seriesState"):
        games = _games_from_state(_mapping(event.get(state_key)))
        for game in games:
            if _as_id(game.get("id") or game.get("gameId")) == game_id:
                return game

    for participant_key in ("actor", "target"):
        participant = _mapping(event.get(participant_key))
        for state_key in ("state", "stateDelta"):
            state = _mapping(participant.get(state_key))
            game = _mapping(state.get("game"))
            if _as_id(game.get("id") or game.get("gameId")) == game_id:
                return game
    return {}


def _team_details(event: Mapping[str, Any], game_id: str) -> tuple[dict[str, str], dict[str, float]]:
    sides: dict[str, str] = {}
    loadouts: dict[str, float] = {}
    game = _first_game_snapshot(event, game_id)
    teams = game.get("teams")
    if isinstance(teams, Mapping):
        team_values = teams.values()
    elif isinstance(teams, list):
        team_values = teams
    else:
        return sides, loadouts

    for raw_team in team_values:
        team = _mapping(raw_team)
        team_id = _as_id(team.get("id") or team.get("teamId"))
        if team_id is None:
            continue
        side = team.get("side")
        if isinstance(side, str):
            sides[team_id] = side

        players = team.get("players")
        if isinstance(players, Mapping):
            player_values = players.values()
        elif isinstance(players, list):
            player_values = players
        else:
            player_values = ()
        player_loadouts: list[float] = []
        for raw_player in player_values:
            value = _mapping(raw_player).get("loadoutValue")
            try:
                if value is not None:
                    player_loadouts.append(float(value))
            except (TypeError, ValueError):
                continue
        if player_loadouts:
            loadouts[team_id] = sum(player_loadouts) / len(player_loadouts)
        else:
            try:
                if team.get("loadoutValue") is not None:
                    loadouts[team_id] = float(team["loadoutValue"])
            except (TypeError, ValueError):
                pass
    return sides, loadouts


def _weapon(event: Mapping[str, Any]) -> str | None:
    actor = _mapping(event.get("actor"))
    state_delta = _mapping(actor.get("stateDelta"))
    round_delta = _mapping(state_delta.get("round"))
    weapon_kills = round_delta.get("weaponKills")
    if isinstance(weapon_kills, str):
        return weapon_kills
    if isinstance(weapon_kills, Mapping):
        for weapon, count in weapon_kills.items():
            if count:
                return str(weapon)
    if isinstance(weapon_kills, list) and weapon_kills:
        first = weapon_kills[0]
        if isinstance(first, str):
            return first
        first_mapping = _mapping(first)
        return _as_id(first_mapping.get("weapon") or first_mapping.get("name"))
    return None


def _first_kill(event: Mapping[str, Any]) -> bool:
    actor = _mapping(event.get("actor"))
    state_delta = _mapping(actor.get("stateDelta"))
    round_delta = _mapping(state_delta.get("round"))
    return bool(round_delta.get("firstKill", False))


def timeline(envelopes: Iterable[Mapping[str, Any]]) -> Iterator[TimelineRecord]:
    """Convert one series' GRID envelopes into records, excluding rolled-back events."""
    records: list[TimelineRecord] = []
    start_indices: dict[tuple[str, int], int] = {}
    barriers: dict[tuple[str, int], str] = {}
    current_rounds: dict[str, int] = {}
    removed_rounds: set[tuple[str, int]] = set()
    removed_games: set[str] = set()
    current_game_id: str | None = None

    for envelope in envelopes:
        for event in envelope.get("events", []):
            if not isinstance(event, Mapping):
                continue
            action = event.get("type")
            game_id = _game_id(event, current_game_id)

            if action == "series-started-game":
                current_game_id = game_id
                if game_id is not None:
                    current_rounds.pop(game_id, None)
                continue

            if action == "series-!started-game":
                if game_id is not None:
                    removed_games.add(game_id)
                continue

            if game_id is None:
                continue

            if action == "game-started-round":
                round_no = _round_no(event, None)
                if round_no is None:
                    continue
                current_rounds[game_id] = round_no
                team_sides, team_loadout = _team_details(event, game_id)
                start_indices[(game_id, round_no)] = len(records)
                records.append(
                    RoundStart(game_id, round_no, None, team_sides, team_loadout)
                )
                continue

            if action == "game-!started-round":
                round_no = _round_no(event, current_rounds.get(game_id))
                if round_no is not None:
                    removed_rounds.add((game_id, round_no))
                continue

            round_no = current_rounds.get(game_id)
            if round_no is None:
                continue
            round_key = (game_id, round_no)

            if action == "round-ended-freezetime":
                occurred_at = event.get("occurredAt") or envelope.get("occurredAt")
                barrier_drop_at = occurred_at if isinstance(occurred_at, str) else None
                if barrier_drop_at is not None:
                    barriers[round_key] = barrier_drop_at
                team_sides, team_loadout = _team_details(event, game_id)
                start_index = start_indices.get(round_key)
                if start_index is not None:
                    records[start_index] = RoundStart(
                        game_id,
                        round_no,
                        barrier_drop_at,
                        team_sides or records[start_index].team_sides,
                        team_loadout or records[start_index].team_loadout,
                    )
                continue

            if action == "player-used-ability":
                actor = _mapping(event.get("actor"))
                t = _elapsed(event, envelope, barriers.get(round_key))
                if t is None or t < 0:
                    continue
                target = _mapping(event.get("target"))
                records.append(
                    AbilityCast(
                        game_id,
                        round_no,
                        t,
                        str(actor.get("id", "")),
                        _team_id(actor),
                        _mapping(actor.get("state")).get("side"),
                        _as_id(target.get("id")),
                        _as_id(event.get("id")),
                    )
                )
                continue

            if action == "player-killed-player":
                actor = _mapping(event.get("actor"))
                target = _mapping(event.get("target"))
                records.append(
                    Kill(
                        game_id,
                        round_no,
                        _elapsed(event, envelope, barriers.get(round_key)),
                        str(actor.get("id", "")),
                        _team_id(actor),
                        _mapping(actor.get("state")).get("side"),
                        str(target.get("id", "")),
                        _weapon(event),
                        _first_kill(event),
                        _position(actor),
                        _position(target),
                    )
                )
                continue

            if action == "player-completed-plantBomb":
                actor = _mapping(event.get("actor"))
                records.append(
                    Plant(
                        game_id,
                        round_no,
                        _elapsed(event, envelope, barriers.get(round_key)),
                        str(actor.get("id", "")),
                        _team_id(actor),
                        _position(actor),
                    )
                )
                continue

            if action == "team-won-round":
                actor = _mapping(event.get("actor"))
                winner_team_id = _as_id(actor.get("id")) or _team_id(actor)
                records.append(RoundEnd(game_id, round_no, winner_team_id))

    for record in records:
        key = (record.game_id, record.round_no)
        if record.game_id not in removed_games and key not in removed_rounds:
            yield record