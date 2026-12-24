"""Short circuit, upgrades, large-load search, solar+BESS study, committed results, determinism."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tps.case import load_builtin
from tps.contingency import ContingencyEngine, p1_contingencies
from tps.criteria import Criteria
from tps.grid import Grid
from tps.interconnect import GenInterconnectStudy, add_plant, switch_shunts_for_voltage
from tps.large_load import (BANK_V_IN, BANK_V_OUT, RECONDUCTOR_R_FACTOR, RECONDUCTOR_RATE_FACTOR, LargeLoadStudy,
                            add_switched_bank, strengthen_branch)
from tps.network import monitored_buses
from tps.powerflow import solve
from tps.shortcircuit import C_MAX, IBR_K, fault_level

ROOT = Path(__file__).resolve().parents[1]
CRIT0 = Criteria(monitor_kv=0.0)


def _two_bus(mbase: float = 200.0) -> Grid:
    """Bus 0: one synchronous unit (x''d = 0.2 pu on `mbase`); bus 1: 10 MW load; line x = 0.1 pu."""
    mpc = {"baseMVA": 100.0,
           "bus": np.array([[1, 3, 0, 0, 0, 0, 1, 1, 0, 230, 1, 1.1, 0.9],
                            [2, 1, 10, 0, 0, 0, 1, 1, 0, 230, 1, 1.1, 0.9]], float),
           "gen": np.array([[1, 10, 0, 100, -100, 1.0, mbase, 1, 150, 0]], float),
           "branch": np.array([[1, 2, 0.0, 0.1, 0.0, 100, 0, 0, 0, 0, 1, -360, 360]], float),
           "genfuel": ["ng"]}
    from tps.case import grid_from_mpc
    return grid_from_mpc(mpc, "two_bus")


def test_fault_level_two_bus_hand_calculation():
    """x''d 0.2 pu on 200 MVA = 0.1 pu on 100 MVA, plus 0.1 pu line: Z_th = 0.2 pu at bus 2."""
    g = _two_bus(200.0)
    fl = fault_level(g, 1)
    assert fl["zth_pu"] == pytest.approx(0.2, rel=1e-9)
    assert fl["sk_mva_sync"] == pytest.approx(C_MAX * 100 / 0.2, rel=1e-9)
    assert fl["ik_ka_sync"] == pytest.approx(C_MAX * 100 / 0.2 / (np.sqrt(3) * 230.0), rel=1e-9)
    # a wind unit at bus 1 is an inverter: no change to the synchronous level, current-source share
    g.add_gen(0, 20.0, 10, -10, 1.0, 50.0, 50.0, 0.0, "wind", "wind unit")
    fl2 = fault_level(g, 1, project_mva=100.0)
    assert fl2["sk_mva_sync"] == pytest.approx(fl["sk_mva_sync"])
    ibase = 100 / (np.sqrt(3) * 230.0)
    assert fl2["ik_ka_ibr_existing"] == pytest.approx(IBR_K * 0.5 * (0.1 / 0.2) * ibase, rel=1e-9)
    assert fl2["ik_ka_project"] == pytest.approx(IBR_K * 1.0 * ibase, rel=1e-9)


def test_capacitor_bank_is_capacitive_and_switched():
    g = load_builtin("case14")
    bus = 13
    up = add_switched_bank(g, bus)
    j = len(g.sh_bus) - 1
    assert g.sh_mvar[j] > 0 and g.sh_auto[j] and up.kind == "cap_bank"
    r = solve(g)
    assert r.vm[bus] > BANK_V_IN and not r.sh_on[j]              # healthy voltage: bank stays out
    g.ld_q = g.ld_q * 2.0
    g.ld_p = g.ld_p * 1.2
    r_off = solve(_without_bank(g, j))
    r_on = solve(g)
    assert r_off.vm[bus] < BANK_V_IN                             # depressed voltage ...
    assert r_on.sh_on[j] and r_on.vm[bus] > r_off.vm[bus]        # ... the bank switches in and raises it


def _without_bank(g, j):
    h = g.copy()
    h.sh_auto[j] = False
    h.sh_on[j] = False
    return h


def test_parallel_transformer_is_in_service_and_shares_flow():
    g = load_builtin("case14")
    k = int(np.flatnonzero(g.br_kind == "xfmr")[0])
    before = solve(g)
    up = strengthen_branch(g, k, [])
    assert up.kind == "new_xfmr" and g.br_on[-1]
    assert g.br_x[-1] == g.br_x[k] and g.br_tap[-1] == g.br_tap[k]
    after = solve(g)
    assert abs(after.sf[k]) < 0.75 * abs(before.sf[k])
    assert abs(after.sf[-1]) == pytest.approx(abs(after.sf[k]), rel=1e-6)


def test_reconductor_whole_corridor_once_then_new_circuit():
    g = load_builtin("case14")
    k = int(np.flatnonzero(g.br_kind == "line")[0])
    g.add_parallel_branch(k, "existing")                 # a two-circuit corridor
    rate, r = g.br_rate_a[k], g.br_r[k]
    hist = [strengthen_branch(g, k, [])]
    assert hist[0].kind == "reconductor"
    for j in (k, g.nl - 1):                              # both circuits upgraded
        assert g.br_rate_a[j] == pytest.approx(rate * RECONDUCTOR_RATE_FACTOR)
        assert g.br_r[j] == pytest.approx(r * RECONDUCTOR_R_FACTOR)
    nl = g.nl
    up = strengthen_branch(g, k, hist)
    assert up.kind == "new_circuit" and g.nl == nl + 1 and "circuit 3" in up.description


def test_large_load_search_case9_strict_limit_and_upgrade():
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    _, v0, _ = eng.run(None)
    _, ref1, _ = eng.run_many(p1_contingencies(g), workers=1)
    st = LargeLoadStudy(g, CRIT0, pd.DataFrame(v0), ref1, step_mw=10, max_mw=400, top_n=50, progress=False)
    assert st.tanphi == pytest.approx(np.tan(np.arccos(0.98)))       # 0.98 pf, not unity
    r = st.run_poi({"key": "BUS6", "bus": 5, "name": str(g.bus_name[5])}, rounds=1)
    s0, s1 = r["stages"][0], r["stages"][-1]
    assert 0 <= s0["strict_mw"] <= s0["attributable_mw"] and 0 < s0["attributable_mw"] < 400
    assert s0["strict_type"] in ("thermal", "low_v", "high_v", "dev_v", "diverged")
    assert len(r["upgrades"]) == 1
    assert s1["attributable_mw"] > s0["attributable_mw"]               # the tested upgrade raises the limit
    # every round restarts from the first step, so lower loads are rechecked after the upgrade
    curve = pd.DataFrame(r["curve"])
    assert curve[curve["round"] == 1].mw.min() == 10


def test_add_plant_injects_rated_output_with_reactive_range():
    g = load_builtin("case9")
    total0 = g.g_p.sum()
    gi = add_plant(g, 4, 50.0, 60.0, 0.95, 1.0)
    assert g.g_p[gi] == 50.0 and g.g_p.sum() == pytest.approx(total0 + 0.0, abs=1e-6)
    assert g.g_qmax[gi] == pytest.approx(60 * np.tan(np.arccos(0.95)))
    assert g.g_qmin[gi] == pytest.approx(-g.g_qmax[gi])
    assert not g.dispatchable[gi] and not g.synchronous[gi]
    r = solve(g)
    assert r.pg[gi] == pytest.approx(50.0)
    assert any(c.cid == f"G{gi + 1}" for c in p1_contingencies(g))   # the plant itself is a P1 event


def test_gen_interconnect_study_runs_both_categories():
    g = load_builtin("case30")
    sc = [{"key": "DIS", "load_factor": 1.0, "solar_frac": 1.0, "bess_frac": 1.0},
          {"key": "CHG", "load_factor": 1.0, "solar_frac": 1.0, "bess_frac": -1.0}]
    st = GenInterconnectStudy(g, CRIT0, {"key": "B20", "bus": 19, "name": str(g.bus_name[19])},
                              {"solar_mw": 20, "bess_mw": 10, "pf": 0.95}, sc, progress=False)
    out = st.run(rounds=0)
    t = out["rounds"][0]["table"]
    assert t.plant_mw.tolist() == [30.0, 10.0]
    for col in ("p0_max_loading_pre", "p0_max_loading_post", "p1_max_loading_pre", "p1_max_loading_post",
                "p0_new", "p1_new"):
        assert t[col].notna().all()
    assert (t.p0_max_loading_post != t.p0_max_loading_pre).all()        # the plant changes the flows
    for s in sc:                                                          # full N-1, before and after the plant
        pre, _, _ = st._pre(s, [])
        row = t[t.scenario == s["key"]].iloc[0]
        assert row.events_run_pre == len(p1_contingencies(pre))
        assert row.events_run >= row.events_run_pre


def test_capacitor_switching_rule_clears_high_voltage():
    g = load_builtin("case14")
    g.add_shunt(13, 60.0, "test capacitor")
    j = len(g.sh_bus) - 1
    crit = Criteria(monitor_kv=0.0, v_max_normal=1.10)          # unit setpoints in case14 reach 1.09 pu
    r0 = solve(g)
    assert r0.vm[monitored_buses(g, r0, 0.0)].max() > 1.10
    info = switch_shunts_for_voltage(g, crit)
    r = info["result"]
    assert not g.sh_on[j] and info["caps_switched_out"] >= 1
    assert r.vm[monitored_buses(g, r, 0.0)].max() <= 1.10 + 1e-9


def test_committed_results_are_internally_consistent():
    res = ROOT / "results"
    if not (res / "summary.json").exists():
        pytest.skip("full study results not present")
    s = json.loads((res / "summary.json").read_text())
    n1 = pd.read_csv(res / "n1_results.csv")
    viol = pd.read_csv(res / "n1_violations.csv")
    assert len(n1) == s["n1"]["events_ac_solved"] == s["n1"]["events_total"]
    assert int(n1.n_thermal.gt(0).sum()) == s["n1"]["events_with_thermal_violation"]
    assert int((n1.status == "island").sum()) == s["n1"]["islanding_events"]
    assert int((viol.vtype == "high_v").sum()) == s["n1"]["high_voltage_violations"]
    assert n1.max_loading_pct.max() == pytest.approx(s["n1"]["max_post_ctg_loading_pct"], abs=1e-3)
    for p in s["large_load"]["pois"]:
        c = pd.read_csv(res / f"large_load_curve_{p['poi']['key']}.csv")
        for st in p["stages"]:
            rows = c[c["round"] == st["round"]]
            ok = rows[rows.strict_ok]
            first_bad = rows[~rows.strict_ok].mw.min() if (~rows.strict_ok).any() else np.inf
            assert st["strict_mw"] == (ok[ok.mw < first_bad].mw.max() if len(ok[ok.mw < first_bad]) else 0)


def test_determinism_quick_n1(activsg, tmp_path):
    from tps.study import run_study

    cfg = json.loads((ROOT / "config" / "study.json").read_text())
    cfg["quick"]["n1_ac_top_n"] = 40
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(cfg))
    a = run_study(p, tmp_path / "a", quick=True, stages=("base", "n1"))
    b = run_study(p, tmp_path / "b", quick=True, stages=("base", "n1"))
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "a" / "n1_results.csv"),
                                  pd.read_csv(tmp_path / "b" / "n1_results.csv"))
    assert a["study_case"] == b["study_case"]


def test_switched_capacitor_switches_out_above_its_upper_setting():
    g = load_builtin("case14")
    bus = 3                                                      # 1.018 pu without the bank
    add_switched_bank(g, bus)
    j = len(g.sh_bus) - 1
    g.sh_mvar[j] = 60.0
    stuck = g.copy()
    stuck.sh_auto[j] = False
    stuck.sh_on[j] = True
    assert solve(stuck).vm[bus] > BANK_V_OUT                     # with the bank held in, voltage is high
    g.sh_on[j] = True
    r = solve(g)
    assert not r.sh_on[j] and r.vm[bus] < BANK_V_OUT             # the bank switches itself out


def test_switching_rule_only_restores_capacitors_at_low_voltage_buses():
    """A switched-out capacitor goes back in only where its own bus is low, so the rule cannot
    cycle between a high-voltage area and a low-voltage area elsewhere."""
    g = load_builtin("case14")
    g.add_shunt(3, 30.0, "test capacitor")                     # bus at 1.018 pu
    j = len(g.sh_bus) - 1
    g.sh_on[j] = False
    crit = Criteria(monitor_kv=0.0, v_max_normal=1.10, v_min_normal=1.02)   # some buses read as "low"
    info = switch_shunts_for_voltage(g, crit)
    assert not g.sh_on[j] and info["caps_switched_out"] == 1
