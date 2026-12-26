"""Tidy CSV files for building the dashboard in Tableau (or any BI tool).

Aggregates come from dashboard.json. The optional session file is one row per
session with the gate's verdict and the viewer type, and no device column at
all, so the export keeps the same rule as everything else: device ids never
leave the analysis.

Usage:
    python -m tv_viewing_insights.export_tableau out/dashboard.json tableau_data
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from .generate import Dataset
from .metrics import heavy_viewers
from .quality import GateRules, run_gate

GATE_LABEL = {"tv_left_on": "Removed: TV left on", "test_unit": "Removed: test unit"}
RULE_NAME = {"tv_left_on": "TV left on", "test_unit": "Test unit"}


def _write(path: Path, header: list[str], rows: list[list]) -> int:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def export_aggregates(result: dict, out_dir: Path) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    counts["daily_reach.csv"] = _write(
        out_dir / "daily_reach.csv", ["Date", "Devices"], [[r["date"], r["devices"]] for r in result["daily"]]
    )
    s = result["slots"]
    counts["slots.csv"] = _write(
        out_dir / "slots.csv",
        ["Weekday", "Weekday Order", "Hour", "Reach Devices", "Avg Minutes"],
        [
            [day, i + 1, h, s["reach"][i][h], s["attention"][i][h]]
            for i, day in enumerate(s["weekdays"])
            for h in range(24)
        ],
    )
    counts["shows.csv"] = _write(
        out_dir / "shows.csv",
        ["Show", "Reach Devices", "Avg Minutes", "Category", "Confidence"],
        [
            [r["show"], r["reach"], r["minutes"], r["quadrant"].replace("_", " "), r["confidence"]]
            for r in result["shows"]
        ],
    )
    rows = []
    for f in result["funnel"]:
        first = f["steps"][0]["count"] or 1
        for i, st in enumerate(f["steps"]):
            prev = f["steps"][i - 1]["count"] if i else st["count"]
            rate = round(st["count"] / prev * 100, 1) if prev else None
            rows.append(
                [f["shelf"], i + 1, st["step"].replace("_", " "), st["count"], round(st["count"] / first, 5), rate]
            )
    counts["funnel.csv"] = _write(
        out_dir / "funnel.csv",
        ["Shelf", "Step Order", "Step", "Count", "Share of Impressions", "Rate vs Previous Step (%)"],
        rows,
    )
    q = result["quality"]
    counts["gate.csv"] = _write(
        out_dir / "gate.csv",
        ["Rule", "Devices Removed", "Sessions Removed", "Share of Sessions (%)", "Share of Minutes (%)"],
        [
            [
                RULE_NAME[rule],
                v["devices"],
                v["sessions"],
                round(v["sessions"] / q["sessions_in"] * 100, 1),
                round(v["minutes_share"] * 100, 1),
            ]
            for rule, v in q["by_rule"].items()
        ],
    )
    h = result["heavy"]
    kpis = [
        ["Devices analyzed", f"{q['devices_in']:,}"],
        ["Removed by the quality gate", f"{q['devices_out']} devices"],
        ["Sessions those devices logged", f"{q['sessions_out'] / q['sessions_in']:.0%}"],
        ["Avg minutes per session, raw to clean", f"{q['avg_minutes_raw']} to {q['avg_minutes_clean']}"],
        ["Heavy viewers: share of devices / of time", f"{h['device_share']:.0%} / {h['minutes_share']:.0%}"],
    ]
    counts["kpis.csv"] = _write(
        out_dir / "kpis.csv", ["Order", "Metric", "Value"], [[i + 1, m, v] for i, (m, v) in enumerate(kpis)]
    )
    return counts


def export_sessions(data: Dataset, out_dir: Path, rules: GateRules | None = None) -> int:
    """One row per session, with no device column."""
    out_dir.mkdir(parents=True, exist_ok=True)
    gate = run_gate(data.sessions, rules)
    heavy = set(heavy_viewers(gate.clean)["ids"])
    rows = []
    for s in data.sessions:
        rule = gate.excluded.get(s.device_id)
        viewer = "Removed" if rule else ("Heavy" if s.device_id in heavy else "Other")
        rows.append(
            [
                s.start.strftime("%Y-%m-%d %H:%M"),
                s.start.strftime("%a"),
                s.start.hour,
                s.minutes,
                s.show,
                "Live" if s.live else "On demand",
                s.shelf or "direct",
                int(s.detail_view),
                int(s.sent_to_phone),
                GATE_LABEL.get(rule, "Kept"),
                viewer,
            ]
        )
    return _write(
        out_dir / "sessions.csv",
        [
            "Start Time",
            "Weekday",
            "Hour",
            "Minutes",
            "Show",
            "Live",
            "Shelf",
            "Detail View",
            "Sent to Phone",
            "Gate Status",
            "Viewer Type",
        ],
        rows,
    )


def main(argv: list[str]) -> None:
    src, dest = Path(argv[0]), Path(argv[1])
    for name, n in export_aggregates(json.loads(src.read_text(encoding="utf-8")), dest).items():
        print(f"{name}: {n} rows")


if __name__ == "__main__":
    main(sys.argv[1:])
