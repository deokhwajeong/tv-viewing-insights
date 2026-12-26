"""Seeded synthetic viewing logs for one fictional Smart TV app.

Nothing here comes from a real platform. The generator plants the patterns the
analysis is meant to find (reach and attention peaking at different hours, shows
that reach many devices but hold them briefly, a small group of heavy viewers, a
steep last step in the send-to-phone funnel) plus the data problems it must
survive: TVs left on and test units that log thousands of sessions.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

SHELVES = ("featured", "trending")

# name: (relative reach weight, mean minutes per session)
SHOWS: dict[str, tuple[float, float]] = {
    "Holiday Kitchen Live": (9.8, 3.6),
    "Night City Stories": (9.1, 4.1),
    "Tech Rundown": (8.6, 3.2),
    "Cozy Home": (7.4, 8.9),
    "Studio Sessions": (6.9, 5.0),
    "Morning Check-in": (6.1, 9.6),
    "Slow Cooking Hour": (5.6, 7.8),
    "Weekend Matinee": (5.2, 4.4),
    "Home Fix Hour": (4.7, 10.4),
    "Garden Weekend": (3.9, 6.2),
    "Fitness Live": (3.4, 3.9),
    "Travel Diaries": (2.8, 5.5),
}

# Per-shelf funnel rates: entry given impression, detail view given entry,
# sent-to-phone given detail view.
FUNNEL_RATES = {
    "featured": (0.094, 0.41, 0.058),
    "trending": (0.121, 0.52, 0.087),
}


@dataclass(frozen=True, slots=True)
class Session:
    device_id: str
    start: datetime
    minutes: float
    show: str
    live: bool
    shelf: str | None  # entry shelf, None for direct entry
    detail_view: bool
    sent_to_phone: bool


@dataclass
class Dataset:
    sessions: list[Session]
    impressions: dict[str, int]  # shelf -> impressions over the period
    start: date
    days: int
    planted: dict = field(default_factory=dict)  # ground truth for tests


def _hour_weight(hour: int, weekend: bool) -> float:
    """Relative reach by hour: evening peak, small morning bump, late night tail."""
    evening = math.exp(-(((hour - 21) / 2.4) ** 2))
    morning = 0.38 * math.exp(-(((hour - 8) / 1.6) ** 2))
    daytime = 0.32 * math.exp(-(((hour - 14) / 3) ** 2)) if weekend else 0.12
    late = max(0.0, 0.45 - hour * 0.1) if hour < 3 else 0.0
    return 0.05 + evening + morning + daytime + late


def _attention_factor(hour: int) -> float:
    """Viewers stay longest in the morning and least at the evening peak."""
    return (
        0.75
        + 0.85 * math.exp(-(((hour - 8.5) / 1.8) ** 2))
        + 0.2 * math.exp(-(((hour - 1) / 2) ** 2))
        - 0.12 * math.exp(-(((hour - 21) / 2) ** 2))
    )


def _season(day_index: int, days: int) -> float:
    """Slow ramp with a mid-period high, like a holiday season."""
    x = day_index / max(1, days - 1)
    return 0.35 + 0.9 * math.sin(math.pi * min(1.0, x * 1.15)) ** 0.8


def generate(
    seed: int = 7,
    devices: int = 12_000,
    days: int = 181,
    start: date = date(2025, 9, 1),
    tv_left_on_share: float = 0.0015,
    test_unit_share: float = 0.001,
) -> Dataset:
    rng = random.Random(seed)
    hours = list(range(24))
    weekday_hour_w = {wd: [_hour_weight(h, wd >= 5) for h in hours] for wd in range(7)}
    day_w = [_season(i, days) for i in range(days)]
    show_names = list(SHOWS)
    show_w = [SHOWS[s][0] for s in show_names]

    sessions: list[Session] = []
    planted = {"tv_left_on": [], "test_unit": [], "heavy": []}

    for n in range(devices):
        device_id = f"dev-{n:06d}"
        u = rng.random()
        if u < tv_left_on_share:
            kind = "tv_left_on"
        elif u < tv_left_on_share + test_unit_share:
            kind = "test_unit"
        elif u < tv_left_on_share + test_unit_share + 0.03:
            kind = "heavy"
        elif u < 0.21:
            kind = "regular"
        else:
            kind = "casual"
        if kind in planted:
            planted[kind].append(device_id)

        if kind == "tv_left_on":
            active = rng.randint(1, 3)
            per_day = (1, 2)
        elif kind == "test_unit":
            active = rng.randint(150, days)
            per_day = (40, 60)
        elif kind == "heavy":
            active = rng.randint(25, min(days, 140))
            per_day = (1, 4)
        elif kind == "regular":
            active = rng.randint(5, 25)
            per_day = (1, 2)
        else:
            active = min(days, 1 + int(-math.log(1 - rng.random()) * 1.8))
            per_day = (1, 1)

        active_days = sorted(rng.choices(range(days), weights=day_w, k=active))
        active_days = sorted(set(active_days)) or [rng.randrange(days)]
        device_bias = math.exp(rng.gauss(0, 0.35))

        for d in active_days:
            day = start + timedelta(days=d)
            wd = day.weekday()
            for _ in range(rng.randint(*per_day)):
                hour = rng.choices(hours, weights=weekday_hour_w[wd])[0]
                show = rng.choices(show_names, weights=show_w)[0]
                if kind == "tv_left_on":
                    minutes = rng.uniform(240, 1200)
                elif kind == "test_unit":
                    minutes = rng.uniform(0.2, 0.9)
                else:
                    base = SHOWS[show][1] * _attention_factor(hour) * device_bias
                    if kind == "heavy":
                        base *= 1.3
                    minutes = max(0.3, base * math.exp(rng.gauss(0, 0.45)))
                shelf_roll = rng.random()
                shelf = "featured" if shelf_roll < 0.45 else "trending" if shelf_roll < 0.8 else None
                detail = sent = False
                if shelf is not None and kind not in ("tv_left_on", "test_unit"):
                    _, p_detail, p_sent = FUNNEL_RATES[shelf]
                    detail = rng.random() < p_detail
                    sent = detail and rng.random() < p_sent
                start_dt = datetime(day.year, day.month, day.day, hour, rng.randrange(60))
                sessions.append(
                    Session(device_id, start_dt, round(minutes, 2), show, rng.random() < 0.7, shelf, detail, sent)
                )

    # Impressions are generated from the clean entries so the funnel's first step
    # has the planted click-through rate.
    clean_entries = {s: 0 for s in SHELVES}
    noisy = set(planted["tv_left_on"]) | set(planted["test_unit"])
    for s in sessions:
        if s.shelf and s.device_id not in noisy:
            clean_entries[s.shelf] += 1
    impressions = {
        shelf: int(clean_entries[shelf] / FUNNEL_RATES[shelf][0] * rng.uniform(0.98, 1.02)) for shelf in SHELVES
    }
    return Dataset(sessions, impressions, start, days, planted)
