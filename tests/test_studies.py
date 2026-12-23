"""Short-circuit hand check, large-load search on case9, determinism of the study output."""
import copy
import json
from pathlib import Path

import numpy as np
import pandapower as pp
import pandas as pd
import pytest

from tps.case import load_builtin, solve
from tps.criteria import Criteria
from tps.large_load import LargeLoadStudy
from tps.network import branch_table
from tps.shortcircuit import C_MAX, fault_level

ROOT = Path(__file__).resolve().parents[1]


def test_fault_level_two_bus_hand_calculation():
    """Source x''d = 0.2 pu on 100 MVA behind a 0.1 pu line: I''k = c / 0.3 pu at the far bus."""
    net = pp.create_empty_network(sn_mva=100.0, f_hz=60)
    b1 = pp.create_bus(net, 230.0)
    b2 = pp.create_bus(net, 230.0)
    zbase = 230.0 ** 2 / 100.0
    pp.create_line_from_parameters(net, b1, b2, 1.0, r_ohm_per_km=0.0, x_ohm_per_km=0.1 * zbase,
                                   c_nf_per_km=0.0, max_i_ka=1.0)
    pp.create_ext_grid(net, b1, max_p_mw=90.0)  # sn = 90 / 0.9 = 100 MVA
    pp.create_load(net, b2, p_mw=10.0)
    solve(net, enforce_q_lims=False)
    fl = fault_level(net, b2)
    assert fl["zth_pu"] == pytest.approx(0.3, rel=1e-6)
    assert fl["sk_mva_grid"] == pytest.approx(C_MAX * 100 / 0.3, rel=1e-6)
    assert fl["ik_ka_grid"] == pytest.approx(C_MAX * 100 / 0.3 / (np.sqrt(3) * 230.0), rel=1e-6)
    ibr = fault_level(net, b2, ibr_mva=100.0)
    assert ibr["ik_ka_ibr"] == pytest.approx(1.2 * 100 / (np.sqrt(3) * 230.0))


def test_large_load_search_case9_finds_limit_and_upgrade_helps():
    net = load_builtin("case9")
    crit = Criteria(monitor_kv=0.0)
    solve(net)
    from tps.contingency import ContingencyEngine, p1_contingencies

    br = branch_table(net, crit.monitor_kv)
    eng = ContingencyEngine(net, br, crit)
    _, v0, _ = eng.run(None)
    _, ref1, _ = eng.run_many(p1_contingencies(net, br))   # pre-project reference (case9 has P1 violations)
    st = LargeLoadStudy(net, crit, pd.DataFrame(v0), ref1, step_mw=10, max_mw=400, top_n=50, progress=False)
    poi = {"key": "BUS6", "bus": 5, "name": str(net.bus.name.at[5])}
    r = st.run_poi(poi, rounds=1)
    s0, s1 = r["stages"][0], r["stages"][-1]
    assert 0 < s0["max_mw"] < 400
    assert s0["limit_type"] in ("thermal", "low_v", "high_v", "diverged")
    assert len(r["upgrades"]) == 1
    assert s1["max_mw"] > s0["max_mw"]   # the tested upgrade raises the limit


def test_committed_results_are_internally_consistent():
    """The committed summary agrees with the committed per-event tables."""
    res = ROOT / "results"
    if not (res / "summary.json").exists():
        pytest.skip("full study results not present")
    s = json.loads((res / "summary.json").read_text())
    n1 = pd.read_csv(res / "n1_results.csv")
    assert len(n1) == s["n1"]["events_ac_solved"]
    assert int(n1.n_thermal.gt(0).sum()) == s["n1"]["events_with_thermal_violation"]
    assert int((n1.status == "island").sum()) == s["n1"]["islanding_events"]
    assert n1.max_loading_pct.max() == pytest.approx(s["n1"]["max_post_ctg_loading_pct"], abs=1e-3)


def test_determinism_quick_n1(activsg, tmp_path):
    """Two runs of the base + N-1 stages give identical event tables."""
    from tps.study import run_study

    cfg = json.loads((ROOT / "config" / "study.json").read_text())
    cfg["quick"]["n1_ac_top_n"] = 40
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(cfg))
    a = run_study(p, tmp_path / "a", quick=True, stages=("base", "n1"))
    b = run_study(p, tmp_path / "b", quick=True, stages=("base", "n1"))
    ta = pd.read_csv(tmp_path / "a" / "n1_results.csv")
    tb = pd.read_csv(tmp_path / "b" / "n1_results.csv")
    pd.testing.assert_frame_equal(ta, tb)
    assert a["summer_peak"] == b["summer_peak"]
