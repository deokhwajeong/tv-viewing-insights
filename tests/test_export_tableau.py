import csv

from tv_viewing_insights.export_tableau import export_aggregates, export_sessions


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_aggregate_files_and_shapes(result, tmp_path):
    counts = export_aggregates(result, tmp_path)
    assert set(counts) == {"daily_reach.csv", "slots.csv", "shows.csv", "funnel.csv", "gate.csv", "kpis.csv"}
    assert counts["slots.csv"] == 7 * 24
    assert counts["daily_reach.csv"] == len(result["daily"])
    assert counts["funnel.csv"] == 8


def test_weekday_order_sorts_monday_first(result, tmp_path):
    export_aggregates(result, tmp_path)
    rows = read(tmp_path / "slots.csv")
    assert rows[0]["Weekday"] == "Mon" and rows[0]["Weekday Order"] == "1"
    assert rows[-1]["Weekday"] == "Sun" and rows[-1]["Weekday Order"] == "7"


def test_funnel_share_starts_at_one(result, tmp_path):
    export_aggregates(result, tmp_path)
    firsts = [r for r in read(tmp_path / "funnel.csv") if r["Step Order"] == "1"]
    assert all(float(r["Share of Impressions"]) == 1.0 for r in firsts)
    assert all(float(r["Rate vs Previous Step (%)"]) == 100.0 for r in firsts)


def test_session_export_has_no_device_column(data, tmp_path):
    n = export_sessions(data, tmp_path)
    rows = read(tmp_path / "sessions.csv")
    assert n == len(data.sessions) == len(rows)
    assert not any("device" in col.lower() for col in rows[0])
    assert "dev-" not in (tmp_path / "sessions.csv").read_text(encoding="utf-8")


def test_session_export_labels_match_the_gate(data, gate, tmp_path):
    export_sessions(data, tmp_path)
    rows = read(tmp_path / "sessions.csv")
    removed = sum(1 for r in rows if r["Gate Status"] != "Kept")
    assert removed == gate.report["sessions_out"]
    assert {r["Viewer Type"] for r in rows} == {"Heavy", "Other", "Removed"}


def test_gate_and_kpis_match_the_quality_report(result, tmp_path):
    export_aggregates(result, tmp_path)
    gate = read(tmp_path / "gate.csv")
    assert sum(int(r["Sessions Removed"]) for r in gate) == result["quality"]["sessions_out"]
    assert {r["Rule"] for r in gate} == {"TV left on", "Test unit"}
    kpis = read(tmp_path / "kpis.csv")
    assert [r["Order"] for r in kpis] == ["1", "2", "3", "4", "5"]
