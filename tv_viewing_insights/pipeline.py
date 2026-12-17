"""End-to-end run: generate, gate, measure, recommend, export.

The exported dashboard.json holds aggregates only. Device identifiers never
leave this module; the scatter sample carries numbers and a class label, no id.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from .generate import Dataset, generate
from .metrics import daily_reach, funnel, heavy_viewers, show_quadrants, slot_grid
from .quality import GateRules, device_stats, run_gate
from .recommend import recommend


def analyze(data: Dataset, rules: GateRules | None = None, k: int = 10, sample_every: int = 9) -> dict:
    gate = run_gate(data.sessions, rules or GateRules())
    grid = slot_grid(gate.clean, k=k)
    shows = show_quadrants(gate.clean, k=k)
    heavy = heavy_viewers(gate.clean)
    funnels = funnel(gate.clean, data.impressions)
    recs = recommend(grid, shows, heavy, funnels, gate.report)

    # Scatter sample: every outlier and heavy viewer, plus a thinned sample of the rest.
    heavy_ids = set(heavy["ids"])
    rng = random.Random(0)
    points = []
    for i, (device, st) in enumerate(device_stats(data.sessions).items()):
        cls = gate.excluded.get(device) or ("heavy" if device in heavy_ids else "other")
        if cls != "other" or i % sample_every == 0:
            points.append({"sessions": st.sessions, "minutes": round(st.minutes, 1), "class": cls})
    rng.shuffle(points)

    return {
        "meta": {
            "start": data.start.isoformat(),
            "days": data.days,
            "devices": len({s.device_id for s in data.sessions}),
            "synthetic": True,
        },
        "quality": gate.report,
        "daily": daily_reach(gate.clean),
        "slots": grid,
        "shows": shows,
        "heavy": {k2: v for k2, v in heavy.items() if k2 != "ids"},
        "funnel": funnels,
        "scatter": points,
        "recommendations": recs,
    }


def write_outputs(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "dashboard.json").write_text(json.dumps(result, indent=1) + "\n")
    q = result["quality"]
    lines = [
        "# Viewing insights report (synthetic data)",
        "",
        (
            f"Period: {result['meta']['days']} days from {result['meta']['start']}. "
            f"Devices: {result['meta']['devices']:,}."
        ),
        "",
        "## Quality gate",
        "",
        f"- Devices excluded: {q['devices_out']} of {q['devices_in']:,}.",
    ]
    for rule, v in q["by_rule"].items():
        lines.append(
            f"- {rule}: {v['devices']} devices, {v['sessions']:,} sessions, "
            f"{v['minutes_share']:.1%} of raw viewing time."
        )
    lines += [
        f"- Average minutes per session: {q['avg_minutes_raw']} raw, {q['avg_minutes_clean']} after the gate.",
        "",
        "## Recommendations",
        "",
    ]
    for r in result["recommendations"]:
        lines += [
            f"### {r['area'].replace('_', ' ').capitalize()} ({r['confidence']} confidence)",
            "",
            f"- Finding: {r['finding']}",
            f"- Recommendation: {r['recommendation']}",
            "",
        ]
    (out_dir / "report.md").write_text("\n".join(lines))


def run(seed: int = 7, out_dir: Path = Path("out"), **gen_kwargs) -> dict:
    result = analyze(generate(seed=seed, **gen_kwargs))
    write_outputs(result, out_dir)
    return result
