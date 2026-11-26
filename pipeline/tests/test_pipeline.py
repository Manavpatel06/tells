import csv
import json
from pathlib import Path

import pytest
import zstandard

from tells import cache, config
from tells import __main__ as cli
from tells.io import load_games, load_rosters, load_series_index, load_teams, read_jsonl_zst
from tells.supplement import CastGeo, load_casts
from tells.timeline import AbilityCast, Kill, Plant, RoundEnd, RoundStart, timeline


FIXTURES = Path(__file__).parent / "fixtures"


def _fixture_envelopes() -> list[dict[str, object]]:
    return json.loads((FIXTURES / "tiny-series.json").read_text(encoding="utf-8"))


def test_config_defaults_and_thresholds() -> None:
    assert config.STL_DATA_DIR == (
        config.PROJECT_ROOT / ".." / "stl-hackathon-2026-grid-starter"
    ).resolve()
    assert config.CACHE_DIR == config.PROJECT_ROOT / ".cache"
    assert config.HABIT_MIN_ROUNDS == 5
    assert config.OCCASIONAL_THRESHOLD == 0.20
    assert config.EARLY_WINDOW_SECONDS == 30
    assert config.ECO_LOADOUT_THRESHOLD == 2000
    assert config.FULL_BUY_LOADOUT_THRESHOLD == 3900
    assert config.THIN_SAMPLE_THRESHOLD == 8


def test_timeline_extracts_records_and_averages_loadouts() -> None:
    records = list(timeline(_fixture_envelopes()))

    starts = [record for record in records if isinstance(record, RoundStart)]
    casts = [record for record in records if isinstance(record, AbilityCast)]
    kills = [record for record in records if isinstance(record, Kill)]
    plants = [record for record in records if isinstance(record, Plant)]
    ends = [record for record in records if isinstance(record, RoundEnd)]

    assert len(records) == 5
    assert len(starts) == len(casts) == len(kills) == len(plants) == len(ends) == 1
    assert starts[0].game_id == "game-1"
    assert starts[0].round_no == 1
    assert starts[0].barrier_drop_at == "2025-01-01T00:00:10Z"
    assert starts[0].team_sides == {"team-a": "attack", "team-b": "defense"}
    assert starts[0].team_loadout == {"team-a": 2000.0, "team-b": 3900.0}
    assert casts[0].t == 2
    assert casts[0].ability == "flash"
    assert casts[0].event_id == "cast-1"
    assert kills[0].t == 5
    assert kills[0].weapon == "operator"
    assert kills[0].first_kill is True
    assert kills[0].killer_xy == (12.0, 34.0)
    assert kills[0].victim_xy == (56.0, 78.0)
    assert plants[0].t == 10
    assert plants[0].xy == (90.0, 100.0)
    assert ends[0].winner_team_id == "team-a"


def test_timeline_drops_round_and_game_rollbacks() -> None:
    records = list(timeline(_fixture_envelopes()))
    assert {record.game_id for record in records} == {"game-1"}
    assert {record.round_no for record in records} == {1}


def test_ability_casts_without_a_valid_barrier_drop_are_skipped() -> None:
    envelopes = [
        {
            "occurredAt": "2025-01-01T00:00:01Z",
            "events": [
                {
                    "type": "series-started-game",
                    "target": {"type": "game", "id": "game-x"},
                },
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-x"},
                    "target": {"state": {"sequenceNumber": 1}},
                },
            ],
        },
        {
            "occurredAt": "2025-01-01T00:00:02Z",
            "events": [
                {
                    "type": "player-used-ability",
                    "actor": {"id": "p1"},
                    "target": {"id": "flash"},
                }
            ],
        },
    ]
    records = list(timeline(envelopes))
    assert len([record for record in records if isinstance(record, AbilityCast)]) == 0


def test_ability_casts_with_negative_barrier_time_are_skipped() -> None:
    envelopes = [
        {
            "occurredAt": "2025-01-01T00:00:01Z",
            "events": [
                {"type": "series-started-game", "target": {"type": "game", "id": "game-x"}},
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-x"},
                    "target": {"state": {"sequenceNumber": 1}},
                },
            ],
        },
        {
            "occurredAt": "2025-01-01T00:00:10Z",
            "events": [{"type": "round-ended-freezetime"}],
        },
        {
            "occurredAt": "2025-01-01T00:00:11Z",
            "events": [
                {
                    "type": "player-used-ability",
                    "occurredAt": "2025-01-01T00:00:09Z",
                    "actor": {"id": "p1"},
                    "target": {"id": "flash"},
                }
            ],
        },
    ]
    records = list(timeline(envelopes))
    assert len([record for record in records if isinstance(record, AbilityCast)]) == 0


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_csv_loaders_filter_games_to_valid_val_sessions(tmp_path: Path) -> None:
    _write_csv(
        tmp_path / "val" / "series.csv",
        ["series_id", "event", "file"],
        [{"series_id": "10", "event": "Synthetic", "file": "val/feed.zst"}],
    )
    _write_csv(
        tmp_path / "meta" / "games.csv",
        ["title", "series_id", "game_id", "session_valid"],
        [
            {"title": "val", "series_id": "10", "game_id": "good", "session_valid": "True"},
            {"title": "val", "series_id": "10", "game_id": "bad", "session_valid": "false"},
            {"title": "lol", "series_id": "10", "game_id": "other", "session_valid": "True"},
        ],
    )
    _write_csv(
        tmp_path / "meta" / "rosters.csv",
        ["title", "player_id"],
        [{"title": "val", "player_id": "p1"}, {"title": "lol", "player_id": "p2"}],
    )
    _write_csv(
        tmp_path / "meta" / "teams.csv",
        ["title", "team_id"],
        [{"title": "val", "team_id": "t1"}, {"title": "lol", "team_id": "t2"}],
    )

    assert load_series_index(tmp_path)[0]["series_id"] == "10"
    assert [row["game_id"] for row in load_games(tmp_path)] == ["good"]
    assert [row["player_id"] for row in load_rosters(tmp_path)] == ["p1"]
    assert [row["team_id"] for row in load_teams(tmp_path)] == ["t1"]


def test_read_jsonl_zst_streams_json_objects(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.jsonl.zst"
    compressor = zstandard.ZstdCompressor()
    path.write_bytes(compressor.compress(b'{"event": 1}\n{"event": 2}\n'))
    assert list(read_jsonl_zst(path)) == [{"event": 1}, {"event": 2}]


def test_load_casts_joins_supplement_by_grid_event_id(tmp_path: Path) -> None:
    supplement_dir = tmp_path / "val-ability-supplements"
    supplement_dir.mkdir()
    path = supplement_dir / "10.jsonl.zst"
    row = {
        "grid_event_id": "cast-1",
        "interpolated": {
            "position": {"x": 1, "y": 2, "z": 3},
            "view": {"x": 0, "y": 0, "z": 1},
        },
        "quality": "ok",
    }
    path.write_bytes(zstandard.ZstdCompressor().compress((json.dumps(row) + "\n").encode()))
    assert load_casts("10", tmp_path) == {
        "cast-1": CastGeo(1.0, 2.0, 3.0, 0.0, 0.0, 1.0, "ok")
    }
    assert load_casts("missing", tmp_path) == {}


def test_cache_build_and_skip_when_cache_is_newer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data_dir = tmp_path / "data"
    feed = data_dir / "val" / "synthetic.zst"
    feed.parent.mkdir(parents=True)
    feed.touch()
    _write_csv(
        data_dir / "val" / "series.csv",
        ["series_id", "event", "file"],
        [{"series_id": "10", "event": "Synthetic", "file": "val/synthetic.zst"}],
    )
    expected_records = _fixture_envelopes()
    monkeypatch.setattr(cache, "read_jsonl_zst", lambda path: iter(expected_records))

    first = cache.build_series_cache("10", data_dir, tmp_path / "cache")
    assert first["series_id"] == "10"
    assert (tmp_path / "cache" / "series" / "10.json").exists()
    assert len(first["round_starts"]) == 1
    assert len(first["ability_casts"]) == 1

    def should_not_read(path: Path) -> None:
        raise AssertionError("cache should skip feed processing")

    monkeypatch.setattr(cache, "read_jsonl_zst", should_not_read)
    second = cache.build_series_cache("10", data_dir, tmp_path / "cache")
    assert second == first


def test_cli_prints_a_summary_for_matching_series(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(
        cli,
        "load_series_index",
        lambda: [
            {"series_id": "10", "event": "Synthetic Event"},
            {"series_id": "11", "event": "Other Event"},
        ],
    )
    monkeypatch.setattr(
        cli,
        "build_series_cache",
        lambda series_id: {
            "round_starts": [1, 2],
            "ability_casts": [1, 2, 3],
            "kills": [1],
            "plants": [1],
        },
    )

    assert cli.main(["cache", "--event", "synthetic", "--limit", "1"]) == 0
    assert capsys.readouterr().out == "10: rounds=2 casts=3 kills=1 plants=1\n"