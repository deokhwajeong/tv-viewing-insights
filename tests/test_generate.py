from datetime import date

from tv_viewing_insights.generate import SHELVES, SHOWS, generate


def test_same_seed_same_data():
    a = generate(seed=3, devices=300)
    b = generate(seed=3, devices=300)
    assert a.sessions == b.sessions
    assert a.impressions == b.impressions


def test_different_seed_different_data():
    assert generate(seed=3, devices=300).sessions != generate(seed=4, devices=300).sessions


def test_sessions_stay_inside_period(data):
    end = date.fromordinal(data.start.toordinal() + data.days - 1)
    assert all(data.start <= s.start.date() <= end for s in data.sessions)


def test_only_known_shows_and_shelves(data):
    assert {s.show for s in data.sessions} <= set(SHOWS)
    assert {s.shelf for s in data.sessions} <= set(SHELVES) | {None}


def test_funnel_flags_are_nested(data):
    assert all(s.detail_view for s in data.sessions if s.sent_to_phone)
    assert all(s.shelf is not None for s in data.sessions if s.detail_view)


def test_planted_noise_exists(data):
    assert data.planted["tv_left_on"]
    assert data.planted["test_unit"]


def test_impressions_exceed_entries(data):
    for shelf in SHELVES:
        entries = sum(1 for s in data.sessions if s.shelf == shelf)
        assert data.impressions[shelf] > entries


def test_device_ids_are_synthetic(data):
    assert all(s.device_id.startswith("dev-") for s in data.sessions)
