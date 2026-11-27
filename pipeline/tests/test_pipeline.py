import csv
import json
from dataclasses import asdict
from pathlib import Path

import pytest
import zstandard

from tells import cache, config
from tells import __main__ as cli
from tells.io import load_games, load_players, load_rosters, load_series_index, load_teams, read_jsonl_zst
from tells import supplement
from tells.supplement import CastGeo, load_casts
from tells.timeline import AbilityCast, Kill, Plant, RoundEnd, RoundStart, timeline
from tells.validation import round_score_mismatches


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


def test_timeline_prefers_barrier_full_state_over_delta_and_later_participants() -> None:
    fixture = json.loads(
        (FIXTURES / "barrier-drop-full-state.json").read_text(encoding="utf-8")
    )

    starts = [record for record in timeline(fixture) if isinstance(record, RoundStart)]

    assert len(starts) == 1
    assert starts[0].team_sides == {"team-a": "attack", "team-b": "defense"}
    assert starts[0].team_loadout == {"team-a": 4500.0, "team-b": 5000.0}


def test_timeline_resolves_game_ids_from_series_state_and_pointer() -> None:
    fixture = json.loads(
        (FIXTURES / "game-id-regression.json").read_text(encoding="utf-8")
    )

    fallback_records = list(timeline(fixture["full_state_fallback"]))
    fallback_starts = [record for record in fallback_records if isinstance(record, RoundStart)]
    assert len(fallback_starts) == 1
    assert fallback_starts[0].game_id == "map-2"
    assert fallback_starts[0].barrier_drop_at == "2025-01-01T00:00:10Z"

    pointer_records = list(timeline(fixture["nested_team_game_id"]))
    round_ends = [record for record in pointer_records if isinstance(record, RoundEnd)]
    assert len(round_ends) == 1
    assert round_ends[0].game_id == "map-2"
    assert round_ends[0].winner_team_id == "team-a"


def test_timeline_falls_back_to_barrier_participants_without_state_snapshot() -> None:
    envelopes = [
        {
            "events": [
                {
                    "type": "series-started-game",
                    "target": {"type": "game", "id": "game-x"},
                },
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-x"},
                    "target": {"state": {"sequenceNumber": 2}},
                },
            ]
        },
        {
            "events": [
                {
                    "type": "round-ended-freezetime",
                    "actor": {
                        "id": "player-a",
                        "state": {"teamId": "team-a", "side": "attacker", "loadoutValue": 2500},
                    },
                    "target": {
                        "id": "player-b",
                        "state": {"teamId": "team-b", "side": "defender", "loadoutValue": 4100},
                    },
                }
            ]
        },
    ]

    starts = [record for record in timeline(envelopes) if isinstance(record, RoundStart)]

    assert starts[0].team_sides == {"team-a": "attack", "team-b": "defense"}
    assert starts[0].team_loadout == {"team-a": 2500.0, "team-b": 4100.0}


def test_timeline_drops_round_and_game_rollbacks() -> None:
    records = list(timeline(_fixture_envelopes()))
    assert {record.game_id for record in records} == {"game-1"}
    assert {record.round_no for record in records} == {1}


def test_timeline_keeps_replayed_round_after_rollback() -> None:
    envelopes = json.loads(
        (FIXTURES / "rollback-replay.json").read_text(encoding="utf-8")
    )
    records = list(timeline(envelopes))

    starts = [record for record in records if isinstance(record, RoundStart)]
    casts = [record for record in records if isinstance(record, AbilityCast)]
    ends = [record for record in records if isinstance(record, RoundEnd)]
    assert len(starts) == len(casts) == len(ends) == 1
    assert starts[0].barrier_drop_at == "2025-02-01T00:00:20Z"
    assert casts[0].event_id == "replay-cast"
    assert casts[0].t == 2


def test_timeline_rollback_targets_an_earlier_round() -> None:
    envelopes = [
        {
            "events": [
                {"type": "series-started-game", "target": {"type": "game", "id": "game-1"}},
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-1"},
                    "target": {"state": {"sequenceNumber": 1}},
                },
            ]
        },
        {
            "events": [
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-1"},
                    "target": {"state": {"sequenceNumber": 2}},
                },
                {
                    "type": "game-!started-round",
                    "actor": {"type": "game", "id": "game-1"},
                    "target": {"state": {"sequenceNumber": 1}},
                },
            ]
        },
    ]
    records = list(timeline(envelopes))
    assert [record.round_no for record in records if isinstance(record, RoundStart)] == [2]


def test_timeline_team_details_support_keyed_team_states() -> None:
    envelopes = [
        {
            "events": [
                {
                    "type": "series-started-game",
                    "target": {"type": "game", "id": "game-1"},
                },
                {
                    "type": "game-started-round",
                    "target": {"state": {"sequenceNumber": 1}},
                    "seriesStateDelta": {
                        "games": [
                            {
                                "id": "game-1",
                                "teams": {
                                    "team-a": {
                                        "side": "attacker",
                                        "players": {
                                            "player-a": {"loadoutValue": 1800},
                                            "player-b": {"loadoutValue": 2200},
                                        },
                                    },
                                    "team-b": {"side": "defender", "loadoutValue": 3900},
                                },
                            }
                        ]
                    },
                },
            ]
        }
    ]
    starts = [record for record in timeline(envelopes) if isinstance(record, RoundStart)]
    assert starts[0].team_sides == {"team-a": "attack", "team-b": "defense"}
    assert starts[0].team_loadout == {"team-a": 2000, "team-b": 3900}


def test_timeline_collects_round_side_and_loadout_from_player_states() -> None:
    envelopes = [
        {
            "events": [
                {
                    "type": "series-started-game",
                    "target": {"type": "game", "id": "game-1"},
                },
                {
                    "type": "game-started-round",
                    "actor": {"type": "game", "id": "game-1"},
                    "target": {"state": {"sequenceNumber": 2}},
                },
            ]
        },
        {
            "events": [
                {
                    "type": "player-killed-player",
                    "actor": {
                        "id": "player-a",
                        "state": {
                            "teamId": "team-a",
                            "side": "attacker",
                            "loadoutValue": 1000,
                        },
                    },
                    "target": {"id": "player-b", "state": {"teamId": "team-b"}},
                },
                {
                    "type": "player-killed-player",
                    "actor": {
                        "id": "player-c",
                        "state": {
                            "teamId": "team-a",
                            "side": "attacker",
                            "loadoutValue": 3000,
                        },
                    },
                    "target": {"id": "player-d", "state": {"teamId": "team-b"}},
                },
            ]
        },
    ]
    starts = [record for record in timeline(envelopes) if isinstance(record, RoundStart)]
    assert starts[0].team_sides == {"team-a": "attack", "team-b": "defense"}
    assert starts[0].team_loadout == {"team-a": 2000}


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
    _write_csv(
        tmp_path / "meta" / "players.csv",
        ["title", "player_id"],
        [{"title": "val", "player_id": "p1"}, {"title": "lol", "player_id": "p2"}],
    )

    assert load_series_index(tmp_path)[0]["series_id"] == "10"
    assert [row["game_id"] for row in load_games(tmp_path)] == ["good"]
    assert [row["player_id"] for row in load_rosters(tmp_path)] == ["p1"]
    assert [row["team_id"] for row in load_teams(tmp_path)] == ["t1"]
    assert [row["player_id"] for row in load_players(tmp_path)] == ["p1"]


def test_read_jsonl_zst_streams_json_objects(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.jsonl.zst"
    compressor = zstandard.ZstdCompressor()
    path.write_bytes(compressor.compress(b'{"event": 1}\n{"event": 2}\n'))
    assert list(read_jsonl_zst(path)) == [{"event": 1}, {"event": 2}]


def test_cache_extracts_map_bounds_from_synthetic_state() -> None:
    envelope = {
        "events": [
            {
                "seriesStateDelta": {
                    "games": [
                        {
                            "id": "synthetic-game",
                            "map": {
                                "name": "Lotus",
                                "bounds": {"minX": -10, "minY": -20, "maxX": 30, "maxY": 40},
                            },
                        }
                    ]
                }
            }
        ]
    }
    assert cache._game_bounds(envelope) == {
        "synthetic-game": {"minX": -10, "minY": -20, "maxX": 30, "maxY": 40}
    }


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
    assert load_casts("10", tmp_path, tmp_path / "cache") == {
        "cast-1": CastGeo(1.0, 2.0, 3.0, 0.0, 0.0, 1.0, "ok")
    }
    assert load_casts("missing", tmp_path) == {}


def test_load_casts_reuses_current_supplement_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    cache_dir = tmp_path / "cache"
    expected = {"cast-1": CastGeo(1.0, 2.0, 3.0, 0.0, 0.0, 1.0, "ok")}
    assert load_casts("10", tmp_path, cache_dir) == expected
    assert (cache_dir / "supplements" / "10.json").exists()

    def should_not_read(_: Path) -> None:
        raise AssertionError("current supplement cache should be reused")

    monkeypatch.setattr(supplement, "read_jsonl_zst", should_not_read)
    assert load_casts("10", tmp_path, cache_dir) == expected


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
    assert cache._CACHE_VERSION == 7
    assert first["cache_version"] == cache._CACHE_VERSION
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


def test_round_score_check_counts_distinct_round_ends() -> None:
    ends = [RoundEnd("game-1", 1, "team-a"), RoundEnd("game-1", 1, "team-a")]
    games = [{"game_id": "game-1", "team1_score": "1", "team2_score": "0"}]
    assert round_score_mismatches(ends, games) == []


def test_check_cli_reports_zero_mismatches(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        cli,
        "load_series_index",
        lambda: [{"series_id": "10", "event": "VCT Americas - Stage 2 2025"}],
    )
    monkeypatch.setattr(
        cli,
        "load_games",
        lambda: [
            {
                "series_id": "10",
                "game_id": "game-1",
                "team1_score": "1",
                "team2_score": "0",
            }
        ],
    )
    monkeypatch.setattr(
        cli,
        "build_series_cache",
        lambda series_id: {"round_ends": [asdict(RoundEnd("game-1", 1, "team-a"))]},
    )

    assert cli.main(["check", "--event", "VCT Americas - Stage 2 2025"]) == 0
    assert capsys.readouterr().out == "checked 1 series and 1 games; 0 mismatches\n"


def test_check_diagnose_reports_completed_round_types_per_side_and_summary(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        cli,
        "load_series_index",
        lambda: [{"series_id": "10", "event": "VCT Americas - Stage 2 2025"}],
    )
    monkeypatch.setattr(
        cli,
        "load_games",
        lambda: [
            {
                "series_id": "10",
                "game_id": "game-1",
                "team1_id": "team-a",
                "team2_id": "team-b",
                "team1_score": "1",
                "team2_score": "1",
            }
        ],
    )
    monkeypatch.setattr(cli, "load_rosters", lambda: [])
    monkeypatch.setattr(
        cli,
        "build_series_cache",
        lambda series_id: {
            "round_starts": [
                {
                    "game_id": "game-1",
                    "round_no": 1,
                    "team_sides": {"team-a": "attack", "team-b": "defense"},
                    "team_loadout": {},
                },
                {
                    "game_id": "game-1",
                    "round_no": 2,
                    "team_sides": {"team-a": "attack", "team-b": "defense"},
                    "team_loadout": {"team-a": 1500, "team-b": 4500},
                },
                {
                    "game_id": "game-1",
                    "round_no": 3,
                    "team_sides": {"team-a": "attack", "team-b": "defense"},
                    "team_loadout": {"team-a": 3000, "team-b": 3000},
                },
            ],
            "round_ends": [
                asdict(RoundEnd("game-1", 1, "team-a")),
                asdict(RoundEnd("game-1", 2, "team-a")),
            ],
        },
    )

    assert cli.main(["check", "--event", "VCT Americas - Stage 2 2025", "--diagnose"]) == 0
    assert capsys.readouterr().out == (
        "series 10: games=1 matched_games=1 starts=3 starts_with_sides=3 "
        "matching_side_keys=6 side_labels={'attack': 3, 'defense': 3} round_ends=2 "
        "round_types_attack={pistol=1,eco=1,half=0,full=0,unknown=0} "
        "round_types_defense={pistol=1,eco=0,half=0,full=1,unknown=0}\n"
        "round types across 1 series: "
        "attack={pistol=1,eco=1,half=0,full=0,unknown=0} "
        "defense={pistol=1,eco=0,half=0,full=1,unknown=0}\n"
        "checked 1 series and 1 games; 0 mismatches\n"
    )


def test_build_cli_filters_coverage_and_writes_aggregates(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(
        cli,
        "load_series_index",
        lambda: [
            {
                "series_id": "10",
                "event": "VCT Americas - Stage 2 2025",
                "file": "val/synthetic.zst",
            },
            {"series_id": "11", "event": "Other Event"},
        ],
    )
    monkeypatch.setattr(
        cli,
        "load_games",
        lambda: [
            {"series_id": "10", "game_id": "game-a"},
            {"series_id": "11", "game_id": "game-b"},
        ],
    )
    monkeypatch.setattr(cli, "load_rosters", lambda: [{"game_id": "game-a"}])
    monkeypatch.setattr(cli, "load_players", lambda: [])
    monkeypatch.setattr(cli, "load_teams", lambda: [])
    monkeypatch.setattr(cli, "build_series_cache", lambda series_id: {"series_id": series_id})
    monkeypatch.setattr(cli, "load_casts", lambda series_id: {})
    seen: dict[str, object] = {}
    monkeypatch.setattr(
        cli,
        "build_static_data",
        lambda *args: seen.update({"arguments": args})
        or {"team_maps": [], "all_maps": {}},
    )
    monkeypatch.setattr(
        cli,
        "write_static_data",
        lambda static_data, output_dir, dates: seen.update(
            {"static_data": static_data, "output": output_dir, "dates": dates}
        ),
    )
    monkeypatch.setattr(cli, "BUILD_OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(cli, "PROJECT_ROOT", tmp_path)

    assert cli.main(["build", "--team", "Synthetic A", "--map", "Lotus"]) == 0
    assert seen["output"] == tmp_path
    assert seen["arguments"][4] == {"10": {"series_id": "10"}}
    assert seen["arguments"][5] == {"10": {}}
    assert seen["arguments"][6:] == ({"synthetic a"}, {"lotus"})
    assert capsys.readouterr().out == (
        "aggregate cache: miss\n"
        "built 0 teams, 0 maps, 0 team/map files\n"
    )