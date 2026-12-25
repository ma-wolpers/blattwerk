"""Nutzungsstatistik der Vervollständigung: Blocktypen und Optionswerte bleiben nebeneinander erhalten."""

from __future__ import annotations

import pytest

from blattwerk.storage.completion_stats_store import (
    get_block_type_decay_scores,
    get_option_value_decay_scores,
    load_completion_stats,
    record_block_type_usage,
    record_block_type_usage_batch,
    record_option_value_usage,
)

NOW = 1_800_000_000.0


@pytest.mark.parametrize(
    "record",
    [
        lambda: record_block_type_usage("task", now_ts=NOW),
        lambda: record_block_type_usage_batch({"task": 2}, now_ts=NOW),
    ],
)
def test_counting_a_block_type_keeps_the_option_value_statistics(record):
    """Bis 2026-12-25 löschte jedes Zählen eines Blocktyps die Statistik der Optionswerte."""
    record_option_value_usage("table", "style", "grid", now_ts=NOW)

    record()

    assert get_option_value_decay_scores("table", "style", now_ts=NOW) == {"grid": 1.0}
    assert "task" in get_block_type_decay_scores(now_ts=NOW)


def test_counting_an_option_value_keeps_the_block_type_statistics():
    record_block_type_usage("task", now_ts=NOW)

    record_option_value_usage("table", "style", "grid", now_ts=NOW)

    assert get_block_type_decay_scores(now_ts=NOW) == {"task": 1.0}


def test_single_and_batch_counting_follow_the_same_rule():
    record_block_type_usage("task", now_ts=NOW)
    record_block_type_usage_batch({"Task ": 2, "": 5, "info": 0, "bad": "x"}, now_ts=NOW)

    entry = load_completion_stats()["block_type_usage"]["task"]
    assert (entry["count"], entry["last_used"], entry["score"]) == (3, NOW, 3.0)
    assert set(load_completion_stats()["block_type_usage"]) == {"task"}


def test_invalid_input_saves_nothing():
    record_option_value_usage("table", "style", "grid", now_ts=NOW)
    before = load_completion_stats()

    assert record_block_type_usage("  ", now_ts=NOW) == before
    assert record_block_type_usage("task", now_ts=NOW, increment=0) == before
    assert load_completion_stats() == before
