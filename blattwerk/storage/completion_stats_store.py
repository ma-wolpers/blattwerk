"""I/O layer for the editor completion statistics (block types and option values, with decay).

Depends on `local_config_store` (generic config read/write) and
`completion_stats_schema` (pure normalization and decay) -- never the other way
round, so there is no import cycle. Split out of `local_config_store` (300-line
rule), code unchanged.
"""

from __future__ import annotations

import time

from . import completion_stats_schema as schema
from .local_config_store import COMPLETION_STATS_KEY, load_local_config, save_local_config


def load_completion_stats() -> dict[str, object]:
    config = load_local_config()
    return schema.normalize_completion_stats(config.get(COMPLETION_STATS_KEY))


def save_completion_stats(stats: dict[str, object]) -> dict[str, object]:
    config = load_local_config()
    config[COMPLETION_STATS_KEY] = schema.normalize_completion_stats(stats)
    return save_local_config(config)


def reset_completion_stats() -> dict[str, object]:
    return save_completion_stats({"block_type_usage": {}, "option_value_usage": {}})


def record_block_type_usage(block_type: str, *, now_ts: float | None = None, increment: int = 1) -> dict[str, object]:
    stats = load_completion_stats()
    raw_usage = stats.get("block_type_usage")
    usage = dict(raw_usage) if isinstance(raw_usage, dict) else {}

    normalized_block_type = str(block_type or "").strip().lower()
    if not normalized_block_type or increment <= 0:
        return stats

    now = float(now_ts if now_ts is not None else time.time())
    current = usage.get(normalized_block_type, {})

    try:
        previous_count = max(0, int(current.get("count", 0)))
    except Exception:
        previous_count = 0
    try:
        previous_last_used = max(0.0, float(current.get("last_used", 0.0)))
    except Exception:
        previous_last_used = 0.0
    try:
        previous_score = max(0.0, float(current.get("score", 0.0)))
    except Exception:
        previous_score = 0.0

    decayed_score = schema.decay_value(previous_score, from_ts=previous_last_used, to_ts=now) if previous_last_used > 0 else previous_score
    usage[normalized_block_type] = {
        "count": previous_count + int(increment),
        "last_used": now,
        "score": decayed_score + float(increment),
    }

    return save_completion_stats({"block_type_usage": usage})


def record_block_type_usage_batch(increments: dict[str, int], *, now_ts: float | None = None) -> dict[str, object]:
    stats = load_completion_stats()
    raw_usage = stats.get("block_type_usage")
    usage = dict(raw_usage) if isinstance(raw_usage, dict) else {}
    now = float(now_ts if now_ts is not None else time.time())

    for raw_block_type, raw_increment in (increments or {}).items():
        normalized_block_type = str(raw_block_type or "").strip().lower()
        if not normalized_block_type:
            continue
        try:
            increment = int(raw_increment)
        except Exception:
            increment = 0
        if increment <= 0:
            continue

        current = usage.get(normalized_block_type, {})
        try:
            previous_count = max(0, int(current.get("count", 0)))
        except Exception:
            previous_count = 0
        try:
            previous_last_used = max(0.0, float(current.get("last_used", 0.0)))
        except Exception:
            previous_last_used = 0.0
        try:
            previous_score = max(0.0, float(current.get("score", 0.0)))
        except Exception:
            previous_score = 0.0

        decayed_score = (
            schema.decay_value(previous_score, from_ts=previous_last_used, to_ts=now)
            if previous_last_used > 0
            else previous_score
        )
        usage[normalized_block_type] = {
            "count": previous_count + increment,
            "last_used": now,
            "score": decayed_score + float(increment),
        }

    return save_completion_stats({"block_type_usage": usage})


def get_block_type_decay_scores(*, now_ts: float | None = None) -> dict[str, float]:
    stats = load_completion_stats()
    usage = stats.get("block_type_usage", {})
    if not isinstance(usage, dict):
        return {}

    now = float(now_ts if now_ts is not None else time.time())
    result: dict[str, float] = {}
    for raw_block_type, raw_entry in usage.items():
        block_type = str(raw_block_type or "").strip().lower()
        if not block_type or not isinstance(raw_entry, dict):
            continue

        try:
            score = max(0.0, float(raw_entry.get("score", 0.0)))
        except Exception:
            score = 0.0
        try:
            last_used = max(0.0, float(raw_entry.get("last_used", 0.0)))
        except Exception:
            last_used = 0.0

        if score <= 0.0:
            continue
        if last_used > 0.0:
            score = schema.decay_value(score, from_ts=last_used, to_ts=now)
        result[block_type] = score

    return result


def _option_value_usage_key(block_type: str, option_key: str, value: str) -> str:
    return f"{str(block_type or '').strip().lower()}|{str(option_key or '').strip().lower()}|{str(value or '').strip().lower()}"


def record_option_value_usage(
    block_type: str,
    option_key: str,
    value: str,
    *,
    now_ts: float | None = None,
    increment: int = 1,
) -> dict[str, object]:
    stats = load_completion_stats()
    raw_usage = stats.get("option_value_usage")
    usage = dict(raw_usage) if isinstance(raw_usage, dict) else {}

    block_type_norm = str(block_type or "").strip().lower()
    option_key_norm = str(option_key or "").strip().lower()
    value_norm = str(value or "").strip().lower()
    if not block_type_norm or not option_key_norm or not value_norm or increment <= 0:
        return stats

    usage_key = _option_value_usage_key(block_type_norm, option_key_norm, value_norm)

    now = float(now_ts if now_ts is not None else time.time())
    current = usage.get(usage_key, {})

    try:
        previous_count = max(0, int(current.get("count", 0)))
    except Exception:
        previous_count = 0
    try:
        previous_last_used = max(0.0, float(current.get("last_used", 0.0)))
    except Exception:
        previous_last_used = 0.0
    try:
        previous_score = max(0.0, float(current.get("score", 0.0)))
    except Exception:
        previous_score = 0.0

    decayed_score = schema.decay_value(previous_score, from_ts=previous_last_used, to_ts=now) if previous_last_used > 0 else previous_score
    usage[usage_key] = {
        "count": previous_count + int(increment),
        "last_used": now,
        "score": decayed_score + float(increment),
    }

    stats["option_value_usage"] = usage
    return save_completion_stats(stats)


def get_option_value_decay_scores(block_type: str, option_key: str, *, now_ts: float | None = None) -> dict[str, float]:
    stats = load_completion_stats()
    usage = stats.get("option_value_usage", {})
    if not isinstance(usage, dict):
        return {}

    block_type_norm = str(block_type or "").strip().lower()
    option_key_norm = str(option_key or "").strip().lower()
    if not block_type_norm or not option_key_norm:
        return {}

    prefix = f"{block_type_norm}|{option_key_norm}|"
    now = float(now_ts if now_ts is not None else time.time())
    result: dict[str, float] = {}

    for usage_key, raw_entry in usage.items():
        if not isinstance(usage_key, str) or not usage_key.startswith(prefix):
            continue
        if not isinstance(raw_entry, dict):
            continue

        value = usage_key[len(prefix):]
        if not value:
            continue

        try:
            score = max(0.0, float(raw_entry.get("score", 0.0)))
        except Exception:
            score = 0.0
        try:
            last_used = max(0.0, float(raw_entry.get("last_used", 0.0)))
        except Exception:
            last_used = 0.0

        if score <= 0.0:
            continue
        if last_used > 0.0:
            score = schema.decay_value(score, from_ts=last_used, to_ts=now)
        result[value] = score

    return result
