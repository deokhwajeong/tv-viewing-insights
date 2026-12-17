from datetime import datetime

from tv_viewing_insights.generate import Session
from tv_viewing_insights.quality import GateRules, run_gate


def s(device, minutes, day=1, hour=20):
    return Session(device, datetime(2025, 9, day, hour, 0), minutes, "Cozy Home", True, None, False, False)


def test_tv_left_on_is_excluded():
    r = run_gate([s("a", 400), s("b", 10)])
    assert r.excluded == {"a": "tv_left_on"}


def test_test_unit_is_excluded():
    sessions = [s("t", 0.5) for _ in range(40)] + [s("b", 10)]
    r = run_gate(sessions)
    assert r.excluded == {"t": "test_unit"}


def test_device_is_excluded_whole():
    r = run_gate([s("a", 400), s("a", 5, day=2), s("b", 10)])
    assert all(x.device_id != "a" for x in r.clean)


def test_busy_but_human_device_is_kept():
    # 20 sessions a day is a lot, but under the automation threshold.
    sessions = [s("h", 6, day=d) for d in range(1, 6) for _ in range(20)]
    assert run_gate(sessions).excluded == {}


def test_rules_are_configurable():
    r = run_gate([s("a", 100)], GateRules(max_minutes_per_session=60))
    assert r.excluded == {"a": "tv_left_on"}


def test_planted_noise_is_caught(data, gate):
    planted = set(data.planted["tv_left_on"]) | set(data.planted["test_unit"])
    assert planted <= set(gate.excluded)


def test_gate_does_not_remove_real_viewers(data, gate):
    planted = set(data.planted["tv_left_on"]) | set(data.planted["test_unit"])
    assert set(gate.excluded) == planted


def test_report_counts_add_up(gate):
    q = gate.report
    assert q["devices_out"] == sum(v["devices"] for v in q["by_rule"].values())
    assert q["sessions_out"] == sum(v["sessions"] for v in q["by_rule"].values())


def test_outliers_distort_the_raw_average(gate):
    q = gate.report
    assert abs(q["avg_minutes_raw"] - q["avg_minutes_clean"]) > 0.3
