"""Quality gate: remove devices whose logs do not describe a person watching.

Every metric downstream runs on the gate's output, never on raw logs. Devices
are excluded whole, not session by session, because a TV left on or a test
unit distorts every metric it touches, and the exclusion report says which rule
removed how many devices and how much viewing time.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .generate import Session


@dataclass(frozen=True)
class GateRules:
    # A session longer than this is a TV left on, not attention.
    max_minutes_per_session: float = 180.0
    # More sessions than this per active day is automation or a test unit.
    max_sessions_per_active_day: float = 30.0


@dataclass
class DeviceStats:
    sessions: int = 0
    minutes: float = 0.0
    days: set = field(default_factory=set)
    longest: float = 0.0


@dataclass
class GateResult:
    clean: list[Session]
    excluded: dict[str, str]  # device_id -> rule that excluded it
    report: dict


def device_stats(sessions: list[Session]) -> dict[str, DeviceStats]:
    stats: dict[str, DeviceStats] = defaultdict(DeviceStats)
    for s in sessions:
        st = stats[s.device_id]
        st.sessions += 1
        st.minutes += s.minutes
        st.days.add(s.start.date())
        st.longest = max(st.longest, s.minutes)
    return stats


def run_gate(sessions: list[Session], rules: GateRules | None = None) -> GateResult:
    rules = rules or GateRules()
    stats = device_stats(sessions)
    excluded: dict[str, str] = {}
    for device, st in stats.items():
        if st.longest > rules.max_minutes_per_session:
            excluded[device] = "tv_left_on"
        elif st.sessions / len(st.days) > rules.max_sessions_per_active_day:
            excluded[device] = "test_unit"

    clean = [s for s in sessions if s.device_id not in excluded]
    total_min = sum(st.minutes for st in stats.values())
    by_rule: dict[str, dict] = {}
    for rule in ("tv_left_on", "test_unit"):
        devs = [d for d, r in excluded.items() if r == rule]
        by_rule[rule] = {
            "devices": len(devs),
            "sessions": sum(stats[d].sessions for d in devs),
            "minutes_share": round(sum(stats[d].minutes for d in devs) / total_min, 4) if total_min else 0.0,
        }

    def avg(items: list[Session]) -> float:
        return round(sum(s.minutes for s in items) / len(items), 2) if items else 0.0

    report = {
        "rules": {
            "max_minutes_per_session": rules.max_minutes_per_session,
            "max_sessions_per_active_day": rules.max_sessions_per_active_day,
        },
        "devices_in": len(stats),
        "devices_out": len(excluded),
        "sessions_in": len(sessions),
        "sessions_out": len(sessions) - len(clean),
        "by_rule": by_rule,
        "avg_minutes_raw": avg(sessions),
        "avg_minutes_clean": avg(clean),
    }
    return GateResult(clean, excluded, report)
