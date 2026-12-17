"""Metrics that keep reach and attention apart.

Reach: unique devices. Attention: average minutes per session. A single
"engagement" number would blend them and hide the case that matters most for
programming and curation: the slot or show that draws the most devices is often
not the one people stay with.
"""

from __future__ import annotations

from collections import defaultdict
from statistics import median

from .generate import SHELVES, Session
from .privacy import suppress
from .quality import device_stats

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def daily_reach(sessions: list[Session]) -> list[dict]:
    per_day: dict = defaultdict(set)
    for s in sessions:
        per_day[s.start.date()].add(s.device_id)
    return [{"date": d.isoformat(), "devices": len(v)} for d, v in sorted(per_day.items())]


def slot_grid(sessions: list[Session], k: int = 10) -> dict:
    """Weekday x hour grids of reach and attention, small cells suppressed."""
    devices: dict = defaultdict(set)
    minutes: dict = defaultdict(float)
    count: dict = defaultdict(int)
    for s in sessions:
        key = (s.start.weekday(), s.start.hour)
        devices[key].add(s.device_id)
        minutes[key] += s.minutes
        count[key] += 1
    reach, attention, suppressed = [], [], 0
    for wd in range(7):
        r_row, a_row = [], []
        for h in range(24):
            n = len(devices[(wd, h)])
            r = suppress(n, n, k)
            a = suppress(round(minutes[(wd, h)] / count[(wd, h)], 2) if count[(wd, h)] else None, n, k)
            suppressed += r is None
            r_row.append(r)
            a_row.append(a)
        reach.append(r_row)
        attention.append(a_row)
    return {"weekdays": list(WEEKDAYS), "reach": reach, "attention": attention, "suppressed_cells": suppressed, "k": k}


def peak(grid: list[list]) -> dict | None:
    best = None
    for wd, row in enumerate(grid):
        for h, v in enumerate(row):
            if v is not None and (best is None or v > best["value"]):
                best = {"weekday": WEEKDAYS[wd], "hour": h, "value": v}
    return best


def show_quadrants(sessions: list[Session], k: int = 10, min_reliable: int = 50) -> list[dict]:
    """Place each show by reach and attention relative to the medians.

    headline: wide and deep. hidden_gem: deep but narrow, a curation candidate.
    wide_but_shallow: draws devices but does not hold them. niche: neither.
    """
    devs: dict = defaultdict(set)
    mins: dict = defaultdict(float)
    cnt: dict = defaultdict(int)
    for s in sessions:
        devs[s.show].add(s.device_id)
        mins[s.show] += s.minutes
        cnt[s.show] += 1
    rows = [
        {"show": show, "reach": len(devs[show]), "minutes": round(mins[show] / cnt[show], 2)}
        for show in devs
        if len(devs[show]) >= k
    ]
    if not rows:
        return []
    mr = median(r["reach"] for r in rows)
    mm = median(r["minutes"] for r in rows)
    for r in rows:
        wide, deep = r["reach"] >= mr, r["minutes"] >= mm
        r["quadrant"] = (
            "headline" if wide and deep else "wide_but_shallow" if wide else "hidden_gem" if deep else "niche"
        )
        r["confidence"] = "high" if r["reach"] >= min_reliable else "low"
    return sorted(rows, key=lambda r: -r["reach"])


def heavy_viewers(sessions: list[Session], min_days: int = 20, top_share: float = 0.03) -> dict:
    """Heavy viewers are defined by return visits, not minutes.

    Only devices active on at least min_days distinct days qualify; among them,
    the top top_share of all devices by session count are heavy viewers.
    """
    stats = device_stats(sessions)
    total_devices = len(stats)
    qualified = sorted(
        (d for d, st in stats.items() if len(st.days) >= min_days),
        key=lambda d: -stats[d].sessions,
    )
    heavy = qualified[: max(0, round(total_devices * top_share))]
    total_min = sum(st.minutes for st in stats.values())
    heavy_min = sum(stats[d].minutes for d in heavy)
    return {
        "devices": len(heavy),
        "device_share": round(len(heavy) / total_devices, 4) if total_devices else 0.0,
        "minutes_share": round(heavy_min / total_min, 4) if total_min else 0.0,
        "min_days": min_days,
        "ids": heavy,  # internal only; never exported
    }


def funnel(sessions: list[Session], impressions: dict[str, int]) -> list[dict]:
    out = []
    for shelf in SHELVES:
        entries = [s for s in sessions if s.shelf == shelf]
        details = [s for s in entries if s.detail_view]
        sent = [s for s in details if s.sent_to_phone]
        steps = [
            ("impressions", impressions.get(shelf, 0)),
            ("entries", len(entries)),
            ("detail_views", len(details)),
            ("sent_to_phone", len(sent)),
        ]
        rates = [round(steps[i][1] / steps[i - 1][1], 4) if steps[i - 1][1] else None for i in range(1, len(steps))]
        out.append({"shelf": shelf, "steps": [{"step": a, "count": b} for a, b in steps], "step_rates": rates})
    return out
