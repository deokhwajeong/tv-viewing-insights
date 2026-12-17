from datetime import datetime

from tv_viewing_insights.generate import Session
from tv_viewing_insights.metrics import funnel, heavy_viewers, peak, show_quadrants, slot_grid


def s(device, show="A", minutes=5.0, day=1, hour=20, shelf=None, detail=False, sent=False):
    return Session(device, datetime(2025, 9, day, hour, 0), minutes, show, True, shelf, detail, sent)


def test_slot_grid_shape(gate):
    g = slot_grid(gate.clean)
    assert len(g["reach"]) == 7 and all(len(r) == 24 for r in g["reach"])


def test_slot_grid_suppresses_small_cells():
    sessions = [s(f"d{i}") for i in range(12)] + [s("x", hour=4)]
    g = slot_grid(sessions, k=10)
    # 2025-09-01 is a Monday.
    assert g["reach"][0][20] == 12
    assert g["reach"][0][4] is None and g["attention"][0][4] is None
    assert g["suppressed_cells"] == 24 * 7 - 1


def test_reach_and_attention_peak_apart(gate):
    g = slot_grid(gate.clean)
    assert peak(g["reach"])["hour"] >= 19
    assert 6 <= peak(g["attention"])["hour"] <= 11


def test_peak_skips_suppressed():
    assert peak([[None, 3, None]]) == {"weekday": "Mon", "hour": 1, "value": 3}


def test_quadrants_cover_all_four():
    sessions = []
    for name, devices, minutes in [
        ("wide_deep", 30, 10),
        ("wide_shallow", 30, 2),
        ("narrow_deep", 12, 10),
        ("narrow_shallow", 12, 2),
    ]:
        sessions += [s(f"{name}{i}", show=name, minutes=minutes) for i in range(devices)]
    q = {r["show"]: r["quadrant"] for r in show_quadrants(sessions, k=10)}
    assert q == {
        "wide_deep": "headline",
        "wide_shallow": "wide_but_shallow",
        "narrow_deep": "hidden_gem",
        "narrow_shallow": "niche",
    }


def test_quadrants_hide_small_shows():
    sessions = [s(f"a{i}", show="big") for i in range(20)] + [s("b1", show="tiny")]
    assert [r["show"] for r in show_quadrants(sessions, k=10)] == ["big"]


def test_low_reach_show_is_low_confidence():
    sessions = [s(f"a{i}", show="small") for i in range(20)]
    assert show_quadrants(sessions, k=10, min_reliable=50)[0]["confidence"] == "low"


def test_planted_hidden_gem_found(gate):
    q = {r["show"]: r["quadrant"] for r in show_quadrants(gate.clean)}
    assert q["Home Fix Hour"] == "hidden_gem"
    assert q["Tech Rundown"] == "wide_but_shallow"


def test_heavy_requires_return_days():
    # One device binges 100 sessions on one day; another returns on 25 days.
    sessions = [s("binge", day=1) for _ in range(100)] + [s("loyal", day=d % 28 + 1) for d in range(25)]
    sessions += [s(f"o{i}") for i in range(30)]
    h = heavy_viewers(sessions, min_days=20, top_share=0.05)
    assert h["ids"] == ["loyal"]


def test_heavy_share_matches_definition(gate):
    h = heavy_viewers(gate.clean)
    assert 0.02 <= h["device_share"] <= 0.031
    assert h["minutes_share"] > 0.3


def test_funnel_counts_and_rates():
    sessions = [
        s("a", shelf="featured", detail=True, sent=True),
        s("b", shelf="featured", detail=True),
        s("c", shelf="featured"),
    ]
    f = funnel(sessions, {"featured": 30, "trending": 0})
    featured = f[0]
    assert [x["count"] for x in featured["steps"]] == [30, 3, 2, 1]
    assert featured["step_rates"] == [0.1, 0.6667, 0.5]


def test_funnel_handles_empty_shelf():
    f = funnel([], {"featured": 0, "trending": 0})
    assert all(r is None for r in f[0]["step_rates"])


def test_planted_funnel_rates_recovered(data, gate):
    rates = {f["shelf"]: f["step_rates"] for f in funnel(gate.clean, data.impressions)}
    assert abs(rates["featured"][0] - 0.094) < 0.01
    assert rates["featured"][2] < rates["trending"][2]
