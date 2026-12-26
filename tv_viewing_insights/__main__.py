import argparse
from pathlib import Path

from .export_tableau import export_aggregates, export_sessions
from .generate import generate
from .pipeline import analyze, write_outputs


def main() -> None:
    p = argparse.ArgumentParser(description="Synthetic Smart TV app viewing insights")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--devices", type=int, default=12_000)
    p.add_argument("--out", type=Path, default=Path("out"))
    p.add_argument("--tableau", type=Path, help="also write Tableau-ready CSV files to this folder")
    a = p.parse_args()
    data = generate(seed=a.seed, devices=a.devices)
    result = analyze(data)
    write_outputs(result, a.out)
    print(f"{len(result['recommendations'])} recommendations written to {a.out}/report.md and dashboard.json")
    if a.tableau:
        counts = export_aggregates(result, a.tableau)
        counts["sessions.csv"] = export_sessions(data, a.tableau)
        print("Tableau files: " + ", ".join(f"{k} ({v} rows)" for k, v in counts.items()))


if __name__ == "__main__":
    main()
