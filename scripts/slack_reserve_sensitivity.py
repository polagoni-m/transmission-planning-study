"""Slack-reserve sensitivity of the round-0 (existing network) large-load limits.

The slack unit is scheduled at or below (1 - reserve) x Pmax (tps.dispatch.SLACK_RESERVE_FRAC, 10% in
the study). For each reserve below, the study case is rebuilt (published loads x the study load factor,
redispatched, slack balanced), its pre-project N-1 is re-run as the attribution reference, and the
strict and attributable limits at every POI are found with the study's own method: screened search,
then full N-1 confirmation of each limit (tps.study.round0_limits). Writes
results/slack_reserve_sensitivity.csv and results/slack_reserve_confirmations.csv.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tps.dispatch as dispatch  # noqa: E402
from tps.case import load_activsg2000  # noqa: E402
from tps.criteria import DEFAULT  # noqa: E402
from tps.study import round0_limits  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "config" / "study.json"))
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--reserves", default="0,0.05,0.10,0.20")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    out = Path(a.out)
    lf = cfg["study_case"]["load_factor"]
    rows, conf = [], []
    stated = dispatch.SLACK_RESERVE_FRAC
    try:
        for frac in [float(x) for x in a.reserves.split(",")]:
            dispatch.SLACK_RESERVE_FRAC = frac
            g = load_activsg2000()
            dispatch.scale_load(g, lf)
            r, c = round0_limits(g, cfg, DEFAULT, cfg["large_load"]["pois"], tag=f"reserve {100 * frac:.0f}%")
            rows += [{"slack_reserve": frac, "load_factor": lf, **x} for x in r]
            conf += [{"slack_reserve": frac, **x} for x in c]
    finally:
        dispatch.SLACK_RESERVE_FRAC = stated
    df = pd.DataFrame(rows)
    df.round(5).to_csv(out / "slack_reserve_sensitivity.csv", index=False)
    pd.DataFrame(conf).round(5).to_csv(out / "slack_reserve_confirmations.csv", index=False)
    for poi, grp in df.groupby("poi", sort=False):
        print(f"{poi}: " + "; ".join(
            f"reserve {100 * x.slack_reserve:.0f}% (slack {x.slack_pg_mw:,.1f} MW): strict {x.strict_mw:.0f} MW, "
            f"attributable {x.attributable_mw:.0f} MW" for x in grp.itertuples()))


if __name__ == "__main__":
    main()
