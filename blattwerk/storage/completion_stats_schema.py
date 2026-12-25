"""Pure schema helpers for the `completion_stats` config section (usage counts with decay).

No dependency on `local_config_store` (that module depends on this one for
`normalize_completion_stats`, not the other way round -- the same import graph as
`acknowledged_warnings_schema`). No I/O here. Split out of `local_config_store`
(300-line rule), code unchanged.
"""

from __future__ import annotations

import math

_COMPLETION_DECAY_HALF_LIFE_DAYS = 14.0
_SECONDS_PER_DAY = 86400.0


def _completion_decay_lambda() -> float:
    return math.log(2.0) / (_COMPLETION_DECAY_HALF_LIFE_DAYS * _SECONDS_PER_DAY)


def decay_value(value: float, *, from_ts: float, to_ts: float) -> float:
    if value <= 0.0:
        return 0.0
    delta = max(0.0, float(to_ts) - float(from_ts))
    return value * math.exp(-_completion_decay_lambda() * delta)


def normalize_completion_stats(raw: object) -> dict[str, object]:
    base: dict[str, object] = {"block_type_usage": {}, "option_value_usage": {}}
    if not isinstance(raw, dict):
        return base

    def _normalize_usage_map(raw_map: object) -> dict[str, dict[str, float | int]]:
        if not isinstance(raw_map, dict):
            return {}

        normalized_usage: dict[str, dict[str, float | int]] = {}
        for raw_key, raw_entry in raw_map.items():
            key = str(raw_key or "").strip().lower()
            if not key:
                continue

            if isinstance(raw_entry, dict):
                count_raw = raw_entry.get("count", 0)
                last_used_raw = raw_entry.get("last_used", 0.0)
                score_raw = raw_entry.get("score", 0.0)
            else:
                count_raw = 0
                last_used_raw = 0.0
                score_raw = 0.0

            try:
                count = max(0, int(count_raw))
            except Exception:
                count = 0

            try:
                last_used = max(0.0, float(last_used_raw))
            except Exception:
                last_used = 0.0

            try:
                score = max(0.0, float(score_raw))
            except Exception:
                score = 0.0

            if count <= 0 and score <= 0.0:
                continue

            normalized_usage[key] = {
                "count": count,
                "last_used": last_used,
                "score": score,
            }

        return normalized_usage

    base["block_type_usage"] = _normalize_usage_map(raw.get("block_type_usage"))
    base["option_value_usage"] = _normalize_usage_map(raw.get("option_value_usage"))
    return base
