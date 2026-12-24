"""Contingency engine, attribution and DC screening on hand-checkable cases."""
import numpy as np
import pandas as pd
import pytest

import tps.contingency as ctgmod
from tps.case import load_builtin
from tps.contingency import ContingencyEngine, attributable, p1_contingencies, worst_violation
from tps.criteria import Criteria
from tps.dcscreen import DCScreen, bus_hops, dc_flows, dc_matrices, impact_filter, project_dfax, select_events
from tps.dispatch import redispatch
from tps.network import radial_buses
from tps.powerflow import slack_and_live, solve

CRIT = Criteria()
CRIT0 = Criteria(monitor_kv=0.0)


def _ctg(ctgs, kind, idx):
    return next(c for c in ctgs if c.kind == kind and c.idx == idx)


def test_case9_outage_equals_direct_power_flow():
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    k = int(np.flatnonzero((g.br_f == 4) & (g.br_t == 5))[0])        # bus 5 - bus 6 line
    s, v, f = eng.run(_ctg(p1_contingencies(g), "branch", k), keep_flows=True)
    ref = g.copy()
    ref.br_on[k] = False
    direct = solve(ref)
    assert s["converged"] and s["status"] == "ok"
    np.testing.assert_allclose(f, direct.sf.real, atol=1e-5)
    assert g.br_on[k]                                                  # restored afterwards


def test_every_branch_unit_and_shunt_is_an_event(activsg):
    g = activsg
    ctgs = p1_contingencies(g)
    kinds = pd.Series([c.kind for c in ctgs]).value_counts()
    assert kinds["branch"] == g.nl                                     # lines and transformers
    br_idx = {c.idx for c in ctgs if c.kind == "branch"}
    assert br_idx >= set(np.flatnonzero(g.br_kind == "xfmr"))
    units = {c.idx for c in ctgs if c.kind == "gen"}
    assert units == set(np.flatnonzero(g.g_on & (g.g_p >= 1.0)))      # every unit, wind/solar and shared-bus units too
    assert any(g.g_fuel[i] == "wind" for i in units)
    shared = [i for i in units if (g.g_bus == g.g_bus[i]).sum() > 1]
    assert len(shared) > 10
    assert kinds["shunt"] == g.sh_on.sum()


def test_case9_unit_branch_outage_islands_unit_and_moves_slack():
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    ctgs = p1_contingencies(g)
    # bus 2 unit hangs off one branch: opening it de-energises the unit's bus
    gi = int(np.flatnonzero(g.g_bus == 1)[0])
    k = int(np.flatnonzero((g.br_f == 1) | (g.br_t == 1))[0])
    s, _, _ = eng.run(_ctg(ctgs, "branch", k))
    assert s["status"] == "island" and s["island_buses"] == 1
    assert s["lost_gen_mw"] == pytest.approx(g.g_p[gi])
    assert s["lost_load_mw"] == 0.0
    # the slack unit's own branch: the largest remaining unit becomes the slack
    k0 = int(np.flatnonzero((g.br_f == g.ref) | (g.br_t == g.ref))[0])
    s, _, _ = eng.run(_ctg(ctgs, "branch", k0))
    assert s["converged"] and s["slack_moved"]


def test_unit_trip_is_redispatched_not_left_to_the_slack():
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    gi = int(np.argmax(np.where(g.g_bus != g.ref, g.g_p, 0)))
    s, _, _ = eng.run(_ctg(p1_contingencies(g), "gen", gi))
    lost = s["lost_gen_mw"]
    assert lost == pytest.approx(g.g_p[gi])
    # the slack picks up losses, not the lost unit: other units are redispatched by participation factors
    assert s["slack_pg_mw"] - eng.base.pg[g.g_bus == g.ref][0] < 0.5 * lost


def test_islanded_load_is_counted_as_lost(activsg):
    g = activsg.copy()
    rad = radial_buses(g)
    ld_p, _ = g.bus_load()
    no_gen = ~np.isin(np.arange(g.nb), g.g_bus[g.g_on])
    bus = int(np.flatnonzero(rad & (ld_p > 5) & no_gen)[0])
    k = int(np.flatnonzero(g.br_on & ((g.br_f == bus) | (g.br_t == bus)))[0])
    eng = ContingencyEngine(g, CRIT)
    s, _, _ = eng.run(_ctg(p1_contingencies(g), "branch", k))
    assert s["status"] == "island"
    assert s["lost_load_mw"] == pytest.approx(ld_p[bus])


def test_full_p1_on_published_case_uses_emergency_voltage_limits(activsg):
    """Full AC N-1 of the published case: every event solves, low and high voltages are both
    reported against the P1 (emergency) range."""
    g = activsg.copy()
    eng = ContingencyEngine(g, CRIT)
    rows, viol, _ = eng.run_many(p1_contingencies(g), workers=4)
    assert rows.converged.all()
    lo = viol[viol.vtype == "low_v"]
    hi = viol[viol.vtype == "high_v"]
    assert len(lo) and len(hi)
    assert (lo.limit == CRIT.v_min_emergency).all() and (lo.value < CRIT.v_min_emergency).all()
    assert (hi.limit == CRIT.v_max_emergency).all() and (hi.value > CRIT.v_max_emergency).all()
    assert CRIT.v_min_emergency == 0.90 and CRIT.v_max_emergency == 1.05
    dev = viol[viol.vtype == "dev_v"]                         # ERCOT PG 4.1.1.4 deviation criterion
    assert len(dev) and (dev.limit == 0.08).all() and (dev.value > 0.08).all()
    assert CRIT.n1_limit_pct_of_rate_a == pytest.approx(110.0)


def test_non_convergence_is_reported(monkeypatch):
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    real = ctgmod.solve_robust

    def fail(*a, **k):
        r = real(*a, **k)
        r.converged = False
        return r
    monkeypatch.setattr(ctgmod, "solve_robust", fail)
    c = p1_contingencies(g)[3]
    s, v, _ = eng.run(c)
    assert not s["converged"] and s["status"] == "diverged"
    assert [x["vtype"] for x in v] == ["diverged"]
    att = attributable(pd.DataFrame(v), pd.DataFrame(columns=["cid", "vtype", "element", "value"]), CRIT)
    assert att.basis.tolist() == ["new_collapse"] and att.counts.all()


def _dc_case(name):
    g = load_builtin(name)
    ref, _ = slack_and_live(g)
    return g, ref


@pytest.mark.parametrize("name", ["case9", "case14", "case30"])
def test_lodf_matches_dc_power_flow_exactly(name):
    """LODF-predicted post-outage flows equal a DC power flow with the branch removed."""
    g, ref = _dc_case(name)
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0, flows_mw=dc_flows(g, ref))
    checked = 0
    for k in range(g.nl):
        post = scr.branch_outage_flows(k)
        if post is None:
            continue
        g2 = g.copy()
        g2.br_on[k] = False
        np.testing.assert_allclose(post, dc_flows(g2, ref), atol=1e-6)
        checked += 1
    assert checked >= 5


def test_ptdf_gen_outage_matches_dc_power_flow():
    g, ref = _dc_case("case14")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0, flows_mw=dc_flows(g, ref))
    gi = int(np.flatnonzero((g.g_p > 1) & (g.g_bus != ref))[0])
    post = scr.gen_outage_flows(gi)
    g2 = g.copy()
    lost = float(g2.g_p[gi])
    g2.g_on[gi] = False
    redispatch(g2, lost)
    np.testing.assert_allclose(post, dc_flows(g2, ref), atol=1e-6)


def _project_case30(poi=20, mw=100.0):
    g, ref = _dc_case("case30")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0, flows_mw=dc_flows(g, ref))
    gp = g.copy()
    saved = gp.g_p.copy()
    redispatch(gp, -mw)                                   # the other units make room for the project
    dfax = project_dfax(scr, gp, saved, poi, mw, inject=True)
    gw = gp.copy()
    gw.add_gen(poi, mw, 0, 0, 1.0, mw, mw, mw, "ibr", "PROJECT test")
    return g, ref, scr, dfax, gw


def test_project_dfax_is_flow_with_minus_without_over_mw():
    g, ref, scr, dfax, gw = _project_case30()
    np.testing.assert_allclose(dfax, (dc_flows(gw, ref) - dc_flows(g, ref)) / 100.0, atol=1e-6)


def test_project_dfax_follows_units_at_pmax():
    """A unit that cannot move (at its limit) takes no share: the factor uses the actual redispatch."""
    g, ref = _dc_case("case30")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0, flows_mw=dc_flows(g, ref))
    gp = g.copy()
    big = int(np.argmax(np.where(gp.g_bus != gp.ref, gp.g_pmax, 0)))
    gp.g_p[big] = gp.g_pmax[big]
    saved = gp.g_p.copy()
    gl = gp.copy()
    gl.add_load(5, 50.0, 0.0, "test load")
    redispatch(gl, 50.0)
    assert gl.g_p[big] == saved[big]
    dfax = project_dfax(scr, gl, saved, 5, 50.0, inject=False)
    np.testing.assert_allclose(dfax, (dc_flows(gl, ref) - dc_flows(gp, ref)) / 50.0, atol=1e-6)


def test_post_outage_project_dfax_matches_dc_power_flow():
    """The impact screen uses DFAX after the outage: DFAX + LODF * DFAX_k, checked against DC flows
    with the branch removed and 100 MW injected at the POI."""
    g, ref, scr, dfax, gw = _project_case30()
    poi = 20
    k = next(k for k in range(g.nl) if not scr.islanding[k] and abs(scr.lodf[:, k]).max() > 0.3)
    l = int(np.argmax(np.where(np.arange(g.nl) == k, 0, np.abs(scr.lodf[:, k] * dfax[k]))))
    g2 = g.copy()
    g2.br_on[k] = False
    base = dc_flows(g2, ref)
    g3 = gw.copy()
    g3.br_on[k] = False
    expect = (dc_flows(g3, ref)[l] - base[l]) / 100.0
    att = pd.DataFrame([{"cid": str(g.br_id[k]), "label": "", "vtype": "thermal", "element": "x", "value": 120.0,
                         "limit": 110.0, "row": l, "bus": np.nan, "counts": True}])
    by = {c.cid: c for c in p1_contingencies(g)}
    out = impact_filter(att, g, scr, dfax, poi, CRIT0, by)
    assert out.dfax.iloc[0] == pytest.approx(expect, abs=1e-6)
    assert abs(out.dfax.iloc[0] - dfax[l]) > 1e-3          # differs from the pre-outage factor


def test_impact_threshold_is_three_percent():
    g, ref = _dc_case("case9")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0)
    dfax = np.zeros(g.nl)
    dfax[2], dfax[3] = 0.04, 0.02
    att = pd.DataFrame([{"cid": "BASE", "label": "", "vtype": "thermal", "element": "a", "value": 101.0,
                         "limit": 100.0, "row": 2, "bus": np.nan, "counts": True},
                        {"cid": "BASE", "label": "", "vtype": "thermal", "element": "b", "value": 101.0,
                         "limit": 100.0, "row": 3, "bus": np.nan, "counts": True}])
    out = impact_filter(att, g, scr, dfax, 4, CRIT0, {})
    assert out.impact.tolist() == [True, False]


def test_lodf_close_to_ac_on_activsg_sample(activsg):
    g = activsg.copy()
    eng = ContingencyEngine(g, CRIT)
    scr = DCScreen(g, eng.base, CRIT.monitor_kv)
    ks = [k for k in np.flatnonzero(scr.mon) if not scr.islanding[k]][::150][:15]
    ctgs = p1_contingencies(g, gens=False, shunts=False)
    for k in ks:
        _, _, f = eng.run(_ctg(ctgs, "branch", k), keep_flows=True)
        post = scr.branch_outage_flows(k)
        mask = scr.mon & (np.arange(g.nl) != k)
        err = np.abs(f[mask] - post[mask])
        assert err.max() < 0.1 * abs(scr.F[k]) + 5.0


def test_attribution_rules():
    ref = pd.DataFrame([{"cid": "B1", "vtype": "thermal", "element": "X", "value": 120.0},
                        {"cid": "B2", "vtype": "low_v", "element": "B", "value": 0.89},
                        {"cid": "B3", "vtype": "diverged", "element": "", "value": np.nan},
                        {"cid": "B4", "vtype": "low_v", "element": "C", "value": 0.88}])
    new = pd.DataFrame([
        {"cid": "B1", "label": "", "vtype": "thermal", "element": "X", "value": 121.0, "limit": 110},   # +1 pp
        {"cid": "B1", "label": "", "vtype": "thermal", "element": "Y", "value": 111.0, "limit": 110, "row": 3},
        {"cid": "B2", "label": "", "vtype": "low_v", "element": "B", "value": 0.875, "limit": 0.9},     # -0.015 pu
        {"cid": "B3", "label": "", "vtype": "diverged", "element": "", "value": np.nan, "limit": np.nan},
        {"cid": "B4", "label": "", "vtype": "diverged", "element": "", "value": np.nan, "limit": np.nan},
        {"cid": "B5", "label": "", "vtype": "high_v", "element": "D", "value": 1.053, "limit": 1.05},   # < margin
    ])
    att = attributable(new, ref, CRIT)
    assert att.basis.tolist() == ["pre_existing", "new", "worsened", "pre_existing", "new_collapse", "below_margin"]
    counted = att[att.counts]
    assert set(zip(counted.cid, counted.element)) == {("B1", "Y"), ("B2", "B"), ("B4", "")}
    assert worst_violation(counted)["cid"] == "B4"           # a collapse governs


def test_engine_order_independent(activsg):
    g = activsg.copy()
    eng = ContingencyEngine(g, CRIT)
    ctgs = p1_contingencies(g)[::300]
    a, _, _ = eng.run_many(ctgs, workers=1)
    b, _, _ = eng.run_many(ctgs[::-1], workers=1)
    b = b.set_index("cid").loc[a.cid].reset_index()
    pd.testing.assert_series_equal(a.max_loading_pct, b.max_loading_pct, rtol=1e-6, check_names=False)
    pd.testing.assert_series_equal(a.vmin, b.vmin, rtol=1e-6, check_names=False)


def test_parallel_run_equals_serial(activsg):
    g = activsg.copy()
    eng = ContingencyEngine(g, CRIT)
    ctgs = p1_contingencies(g)[::60]
    a, va, _ = eng.run_many(ctgs, workers=1)
    b, vb, _ = eng.run_many(ctgs, workers=2)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(va.reset_index(drop=True), vb.reset_index(drop=True))


def test_dc_matrices_shapes(activsg):
    g = activsg
    ref, _ = slack_and_live(g)
    ptdf, lodf = dc_matrices(g, ref)
    assert ptdf.shape == (g.nl, g.nb) and lodf.shape == (g.nl, g.nl)
    assert np.allclose(ptdf[:, ref], 0.0)


def _vrow(cid, bus, vtype="low_v"):
    return {"cid": cid, "label": "", "vtype": vtype, "element": "x", "value": 0.85, "limit": 0.9,
            "row": np.nan, "bus": bus, "counts": True}


def test_voltage_impact_rule_hops_or_outaged_branch_dfax():
    g, ref = _dc_case("case30")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0)
    poi = 20
    hops = bus_hops(g, poi, 99)
    near = next(b for b, h in hops.items() if h == 3)
    far = max(hops, key=hops.get)
    by = {c.cid: c for c in p1_contingencies(g)}
    k = next(c for c in by.values() if c.kind == "branch")
    dfax = np.zeros(g.nl)
    crit1 = Criteria(monitor_kv=0.0, voltage_hops=1)
    att = pd.DataFrame([_vrow(k.cid, near), _vrow(k.cid, far, "dev_v")])
    assert impact_filter(att, g, scr, dfax, poi, CRIT0, by).impact.tolist() == [True, hops[far] <= 5]
    assert impact_filter(att, g, scr, dfax, poi, crit1, by).impact.tolist() == [False, False]
    dfax[k.idx] = 0.05                                     # the outaged branch carries 5% of the project
    assert impact_filter(att, g, scr, dfax, poi, crit1, by).impact.tolist() == [True, True]


def test_new_non_convergence_counts_wherever_it_is():
    g, ref = _dc_case("case30")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0)
    by = {c.cid: c for c in p1_contingencies(g)}
    k = next(c for c in by.values() if c.kind == "branch")
    att = pd.DataFrame([{"cid": k.cid, "label": "", "vtype": "diverged", "element": "", "value": np.nan,
                         "limit": np.nan, "row": np.nan, "bus": np.nan, "counts": True}])
    out = impact_filter(att, g, scr, np.zeros(g.nl), 20, Criteria(monitor_kv=0.0, voltage_hops=0), by)
    assert out.impact.tolist() == [True]


def test_deviation_is_a_review_flag_not_a_violation():
    new = pd.DataFrame([{"cid": "B9", "label": "", "vtype": "dev_v", "element": "D", "value": 0.12, "limit": 0.08,
                         "bus": 3}])
    a = attributable(new, pd.DataFrame(columns=["cid", "vtype", "element", "value"]), CRIT)
    assert a.basis.iloc[0] == "new" and a.review_flag.iloc[0] and not a.counts.iloc[0]


def test_deviation_flags_a_voltage_rise():
    import dataclasses

    from tps.network import deviation_violations
    g = load_builtin("case14")
    r = solve(g)
    up = dataclasses.replace(r, V=r.V * 1.10)
    load_bus = np.ones(g.nb, bool)
    radial = np.zeros(g.nb, bool)
    d = deviation_violations(g, up, r.vm, 0.08, 0.0, load_bus, radial)
    assert len(d) == int(monitored_buses_count(g, up)) and (d.value > 0.08).all()


def test_deviation_flags_a_voltage_drop():
    import dataclasses

    from tps.network import deviation_violations
    g = load_builtin("case14")
    r = solve(g)
    down = dataclasses.replace(r, V=r.V * 0.90)
    load_bus = np.ones(g.nb, bool)
    radial = np.zeros(g.nb, bool)
    d = deviation_violations(g, down, r.vm, 0.08, 0.0, load_bus, radial)
    assert len(d) == int(monitored_buses_count(g, down)) and (d.value > 0.08).all()


def monitored_buses_count(g, r):
    from tps.network import monitored_buses
    return monitored_buses(g, r, 0.0).sum()


def test_select_events_keeps_events_that_violated_before_the_project():
    g, ref = _dc_case("case30")
    r = solve(g, qlim=False)
    scr = DCScreen(g, r, 0.0)
    ctgs = p1_contingencies(g)
    ranked = scr.screen(ctgs, CRIT0.n1_limit_pct_of_rate_a, CRIT0.dc_flag_pct).sort_values("dc_rank")
    last = str(ranked.cid.iloc[-1])
    sel, _ = select_events(g, scr, ctgs, Criteria(monitor_kv=0.0, dc_flag_pct=1e9), None, 2, 0, {last})
    assert [c.cid for c in sel] == [last]


def test_large_load_study_passes_pre_project_violating_events(monkeypatch):
    import tps.large_load as llmod
    g = load_builtin("case9")
    eng = ContingencyEngine(g, CRIT0)
    _, v0, _ = eng.run(None)
    ref1 = pd.DataFrame([{"cid": "B7", "label": "", "vtype": "thermal", "element": "x", "value": 120.0,
                          "limit": 110.0, "row": 0}])
    seen = {}
    real = llmod.select_events

    def spy(*a, **k):
        seen["extra"] = set(a[7]) if len(a) > 7 else set(k.get("extra_cids", ()))
        return real(*a, **k)

    monkeypatch.setattr(llmod, "select_events", spy)
    st = llmod.LargeLoadStudy(g, CRIT0, pd.DataFrame(v0), ref1, step_mw=10, max_mw=10, top_n=1, progress=False)
    st._dc = dc_matrices(g, g.ref)
    st.evaluate(g, g.add_load(5, 0.0, 0.0, "DC"), 5, 10.0)
    assert seen["extra"] == {"B7"}
