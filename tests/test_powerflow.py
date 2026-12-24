"""Power flow: agreement with pandapower and the published ACTIVSg2000 solution, reactive limits,
power balance, loading definition, redispatch."""
import warnings

import numpy as np
import pytest

from tps.case import load_builtin
from tps.dispatch import (SLACK_RESERVE_FRAC, balance_slack, redispatch, redispatch_commit, scale_load,
                          set_renewables, units_outside_limits)
from tps.network import loading_pct, system_totals
from tps.powerflow import solve
from tps.study import wrong_side_count


@pytest.mark.parametrize("name", ["case9", "case14", "case30"])
def test_small_cases_match_pandapower(name):
    import pandapower as pp
    import pandapower.networks as pn

    g = load_builtin(name)
    r = solve(g, qlim=False)
    net = getattr(pn, name)()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp.runpp(net, enforce_q_lims=False, tolerance_mva=1e-9)
    assert r.converged
    np.testing.assert_allclose(r.vm, net.res_bus.vm_pu.to_numpy(), atol=1e-8)
    np.testing.assert_allclose(np.rad2deg(np.angle(r.V)), net.res_bus.va_degree.to_numpy(), atol=1e-6)


def test_case9_balance_and_known_solution():
    g = load_builtin("case9")
    r = solve(g, qlim=False)
    t = system_totals(g, r)
    assert abs(t["mismatch_mw"]) < 1e-6
    assert t["load_mw"] == pytest.approx(315.0)
    # MATPOWER case9 published AC solution: slack unit 71.95 MW, total losses 4.95 MW
    assert r.pg[g.g_bus == g.ref][0] == pytest.approx(71.95, abs=0.01)
    assert t["losses_mw"] == pytest.approx(4.95, abs=0.01)


def test_activsg_reproduces_published_solution(activsg):
    g = activsg.copy()
    r = solve(g)
    t = system_totals(g, r)
    assert r.converged
    assert abs(t["mismatch_mw"]) < 1e-3
    assert t["load_mw"] == pytest.approx(67109.21, abs=0.01)
    dv = np.abs(r.vm - g.vm_pub)
    assert np.median(dv) < 1e-5 and dv.max() < 1e-4      # published solution to about 1e-4 pu
    assert (r.pin != 0).sum() > 0                         # some units do sit at a reactive limit
    assert wrong_side_count(g, r) == 0                    # ... and none on the wrong side of its setpoint
    assert "held" not in r.note                           # the cycling guard does not freeze any bus


def test_activsg_units_and_fuels(activsg):
    g = activsg
    assert g.ng == 544 and g.nl == 3206 and g.nb == 2000
    fuels = dict(zip(*np.unique(g.g_fuel, return_counts=True)))
    assert fuels == {"coal": 39, "hydro": 25, "ng": 367, "nuclear": 4, "solar": 22, "wind": 87}
    assert (g.br_kind == "xfmr").sum() == 861


def test_reactive_limit_enforced_and_released():
    g = load_builtin("case9")
    free = solve(g)
    assert (free.pin == 0).all()
    # start every unit pinned at Qmax although no limit binds: all must be released (back to PV)
    r = solve(g, pin0=np.ones(g.nb, int))
    assert (r.pin == 0).all()
    np.testing.assert_allclose(r.vm, free.vm, atol=1e-9)
    # a binding limit: halve the reactive output unit 2 needs; it is then held at that limit and
    # its bus voltage moves to the side of the setpoint the limit implies
    gi = 1
    b = g.g_bus[gi]
    q_free = free.qg[gi]
    assert abs(q_free) > 1.0
    if q_free > 0:
        g.g_qmax[gi] = q_free / 2
    else:
        g.g_qmin[gi] = q_free / 2
    r = solve(g)
    assert r.pin[b] == np.sign(q_free)
    assert r.qg[gi] == pytest.approx(q_free / 2, abs=1e-3)
    assert (r.vm[b] - g.g_vset[gi]) * np.sign(q_free) < 0
    assert wrong_side_count(g, r) == 0


def test_loading_is_max_end_mva_over_rate_a(activsg):
    g = activsg.copy()
    r = solve(g)
    ld = loading_pct(g, r)
    k = int(np.argmax(np.abs(np.abs(r.sf) - np.abs(r.st))))   # branch with the largest end difference
    assert ld[k] == pytest.approx(100 * max(abs(r.sf[k]), abs(r.st[k])) / g.br_rate_a[k])


def test_redispatch_conserves_respects_limits_and_skips_wind_solar(activsg):
    g = activsg.copy()
    p0 = g.g_p.copy()
    left = redispatch(g, 1000.0)
    assert left == pytest.approx(0.0, abs=1e-6)
    assert g.g_p.sum() == pytest.approx(p0.sum() + 1000.0)
    assert (g.g_p[g.g_on] <= g.g_pmax[g.g_on] + 1e-6).all()
    ren = np.isin(g.g_fuel, ("wind", "solar"))
    np.testing.assert_array_equal(g.g_p[ren], p0[ren])


def test_redispatch_excludes_units_outside_live_network(activsg):
    g = activsg.copy()
    live = np.ones(g.nb, bool)
    dead_bus = int(g.g_bus[np.flatnonzero(g.g_on & g.dispatchable & (g.g_pmax > g.g_p + 10))[0]])
    live[dead_bus] = False
    p0 = g.g_p.copy()
    redispatch(g, 500.0, live=live)
    at = g.g_bus == dead_bus
    np.testing.assert_array_equal(g.g_p[at], p0[at])


def test_scale_load_redispatches_increase(activsg):
    g = activsg.copy()
    l0, g0 = g.ld_p.sum(), g.g_p.sum()
    scale_load(g, 1.02)
    assert g.ld_p.sum() == pytest.approx(1.02 * l0)
    assert g.g_p.sum() - g0 == pytest.approx(0.02 * l0)


def test_rate_a_matches_raw_case_file(activsg):
    """Rate A read straight from the MATPOWER text, independently of the parser."""
    import re

    from tps.case import fetch_case
    txt = fetch_case().read_text()
    block = re.search(r"mpc\.branch\s*=\s*\[(.*?)\];", txt, re.S).group(1)
    rows = [ln.split("%")[0].replace(";", " ").split() for ln in block.splitlines()]
    rows = [r for r in rows if len(r) >= 13]
    rate = np.array([float(r[5]) for r in rows])
    assert len(rate) == activsg.nl
    np.testing.assert_array_equal(activsg.br_rate_a, rate)


def test_study_case_slack_within_limits_with_reserve(activsg):
    """x1.05 study case: the solved slack output stays within Pmin and (1 - reserve) x Pmax.
    Before the slack balancing, the slack unit ended above its Pmax."""
    g = activsg.copy()
    scale_load(g, 1.05)
    r = balance_slack(g)
    at = np.flatnonzero(g.g_on & (g.g_bus == r.ref))
    assert r.converged
    assert SLACK_RESERVE_FRAC == pytest.approx(0.10)           # the stated reserve assumption
    assert r.pg[at].sum() <= 0.90 * g.g_pmax[at].sum() + 0.5    # literal, so a changed reserve is caught
    assert r.pg[at].sum() >= g.g_pmin[at].sum() - 1e-6
    assert units_outside_limits(g) == 0


def test_light_load_decommits_so_every_online_unit_is_within_limits(activsg):
    """The light-load study scenario: every online unit, the slack included, within Pmin/Pmax."""
    import json
    from pathlib import Path

    from tps.criteria import Criteria
    from tps.interconnect import build_scenario
    cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "study.json").read_text())
    sc = next(s for s in cfg["gen_interconnect"]["scenarios"] if s["key"] == "LL_DIS")
    study = activsg.copy()
    scale_load(study, cfg["study_case"]["load_factor"])
    g, info = build_scenario(study, sc, Criteria())
    r = balance_slack(g)
    at = np.flatnonzero(g.g_on & (g.g_bus == r.ref))
    assert info["converged"] and r.converged and info["units_outside_limits"] == 0
    assert g.g_pmin[at].sum() - 1e-6 <= r.pg[at].sum() <= g.g_pmax[at].sum()


def test_redispatch_commit_decommits_gas_first_never_slack():
    g = load_builtin("case30")
    g.g_fuel = np.array(["ng"] * g.ng, dtype=object)
    g.g_pmin = 0.8 * g.g_p
    rem, off = redispatch_commit(g, -0.5 * g.g_p.sum())
    assert abs(rem) < 1e-6 and off
    assert not any(g.g_bus[k] == g.ref for k in off)
    assert units_outside_limits(g) == 0


def test_slack_stats_counts_events_above_pmax_and_below_pmin():
    import pandas as pd

    from tps.study import slack_stats
    ac = pd.DataFrame({"cid": ["a", "b", "c", "d"], "label": ["A", "B", "C", "D"], "converged": [True] * 4,
                       "slack_moved": [False] * 4, "slack_pg_mw": [900.0, 1400.0, 1360.0, 300.0],
                       "slack_pmax_mw": [1354.3] * 4, "slack_pmin_mw": [406.3] * 4})
    d = slack_stats(ac)
    assert d["events_slack_above_pmax"] == 2 and d["events_slack_below_pmin"] == 1
    assert d["max_event_slack_pg_mw"] == 1400.0
    assert [e["cid"] for e in d["slack_above_pmax_events"]] == ["b", "c"]


def test_units_outside_limits_counts_a_unit_above_pmax_and_below_pmin():
    g = load_builtin("case9")
    assert units_outside_limits(g) == 0
    k = int(np.flatnonzero(g.g_bus != g.ref)[0])
    g.g_p[k] = g.g_pmax[k] + 5.0
    assert units_outside_limits(g) == 1
    g.g_pmin[k] = 10.0
    j = int(np.flatnonzero(g.g_bus != g.ref)[1])
    g.g_pmin[j], g.g_p[j] = 50.0, 20.0
    assert units_outside_limits(g) == 2


def _three_unit_case(fuels):
    g = load_builtin("case9")
    g.g_fuel = np.array(fuels, dtype=object)
    g.g_pmin = np.array([10.0, 60.0, 60.0])
    return g


def test_decommitment_never_takes_the_slack_unit():
    g = _three_unit_case(["ng", "ng", "ng"])
    slack = int(np.flatnonzero(g.g_bus == g.ref)[0])
    g.g_pmax[slack] = 50.0                                 # the slack is the smallest gas unit
    rem, off = redispatch_commit(g, -float(g.g_p.sum()) + 80.0)
    assert off and slack not in off and g.g_on[slack]


def test_decommitment_takes_gas_before_coal():
    g = load_builtin("case9")
    slack = int(np.flatnonzero(g.g_bus == g.ref)[0])
    coal, gas = [k for k in range(3) if k != slack]
    fuels = np.array(["ng"] * 3, dtype=object)
    fuels[coal] = "coal"
    g.g_fuel = fuels
    g.g_pmax[coal] = min(g.g_pmax[coal], g.g_pmax[gas]) - 1.0   # coal is the smaller unit: order, not size, decides
    g.g_p = np.minimum(g.g_p, g.g_pmax)
    g.g_pmin = g.g_p.copy()                                     # every unit at Pmin: any reduction needs a decommitment
    rem, off = redispatch_commit(g, -10.0)
    assert off and off[0] == gas and g.g_on[coal]
