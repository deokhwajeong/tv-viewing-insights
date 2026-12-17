import argparse
from pathlib import Path

from .pipeline import run


def main() -> None:
    p = argparse.ArgumentParser(description="Synthetic Smart TV app viewing insights")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--devices", type=int, default=12_000)
    p.add_argument("--out", type=Path, default=Path("out"))
    a = p.parse_args()
    result = run(seed=a.seed, out_dir=a.out, devices=a.devices)
    print(f"{len(result['recommendations'])} recommendations written to {a.out}/report.md and dashboard.json")


if __name__ == "__main__":
    main()
