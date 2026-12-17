import json

from tv_viewing_insights.pipeline import run
from tv_viewing_insights.recommend import recommend


def test_four_recommendation_areas(result):
    assert [r["area"] for r in result["recommendations"]] == [
        "time_slots",
        "curation",
        "heavy_viewers",
        "send_to_phone",
    ]


def test_every_recommendation_has_evidence_and_confidence(result):
    for r in result["recommendations"]:
        assert r["evidence"] and r["confidence"] in {"high", "medium", "low"}


def test_curation_names_the_hidden_gems(result):
    cur = next(r for r in result["recommendations"] if r["area"] == "curation")
    assert "Home Fix Hour" in cur["recommendation"]


def test_no_curation_advice_without_gems():
    grid = {"reach": [[1]], "attention": [[1]], "suppressed_cells": 0}
    heavy = {"devices": 0}
    recs = recommend(grid, [{"show": "x", "quadrant": "headline", "confidence": "high"}], heavy, [], {"devices_out": 0})
    assert [r["area"] for r in recs] == ["time_slots"]


def test_same_peak_gives_keep_advice():
    grid = {"reach": [[0, 5]], "attention": [[0, 5]], "suppressed_cells": 0}
    recs = recommend(grid, [], {"devices": 0}, [], {"devices_out": 0})
    assert "keep" in recs[0]["recommendation"]


def test_suppression_lowers_confidence():
    grid = {"reach": [[0, 5]], "attention": [[3, 1]], "suppressed_cells": 4}
    recs = recommend(grid, [], {"devices": 0}, [], {"devices_out": 0})
    assert recs[0]["confidence"] == "medium"


def test_meta_marks_synthetic(result):
    assert result["meta"]["synthetic"] is True


def test_daily_reach_is_clean_data(result, gate):
    assert sum(d["devices"] for d in result["daily"]) >= len({s.device_id for s in gate.clean})


def test_run_writes_outputs(tmp_path):
    out = run(seed=5, out_dir=tmp_path, devices=600)
    saved = json.loads((tmp_path / "dashboard.json").read_text())
    assert saved["meta"] == out["meta"]
    report = (tmp_path / "report.md").read_text()
    assert "Quality gate" in report and "Recommendations" in report
