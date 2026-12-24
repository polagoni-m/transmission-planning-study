"""Run the planning study and write results/ (use --quick for the reduced CI study)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tps.study import run_study  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "config" / "study.json"))
    ap.add_argument("--out", default=None, help="output folder (default results/, or results_quick/ with --quick)")
    ap.add_argument("--quick", action="store_true", help="reduced study: AC on the DC top-N events, one POI, one scenario")
    ap.add_argument("--stages", default="base,n1,large_load,gen,sensitivity")
    a = ap.parse_args()
    out = Path(a.out) if a.out else ROOT / ("results_quick" if a.quick else "results")
    s = run_study(Path(a.config), out, quick=a.quick, stages=tuple(a.stages.split(",")))
    print(f"done in {s['runtime_s']:.0f} s -> {out}")


if __name__ == "__main__":
    main()
