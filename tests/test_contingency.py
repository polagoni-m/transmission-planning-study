"""Contingency engine and DC screening correctness on hand-checkable cases."""
import copy
import warnings

import numpy as np
import pandapower as pp
import pandas as pd
import pytest

from tps.case import load_builtin, solve
from tps.contingency import ContingencyEngine, attributable, p1_contingencies, worst_violation
from tps.criteria import Criteria
from tps.dcscreen import DCScreen
from tps.dispatch import redispatch
from tps.network import branch_flows, branch_table, set_branch

CRIT = Criteria()


def _engine(name):
    net = load_builtin(name)
    br = branch_table(net, monitor_kv=0.0)
    return net, br, ContingencyEngine(net, br, CRIT)


def test_case9_outage_equals_direct_power_flow():
    net, br, eng = _engine("case9")
    row = int(br.index[(br.from_bus == 4) & (br.to_bus == 5)][0])   # bus5-bus6 line (0-based 4-5)
    ctg = [c for c in p1_contingencies(net, br) if c.kind == "branch" and c.idx == row][0]
    s, v, f = eng.run(ctg, keep_flows=True)
    ref = copy.deepcopy(net)
    set_branch(ref, br, row, False)
    solve(ref)
    expect = branch_flows(ref, br)
    assert s["converged"] and s["status"] == "ok"
    # Both solves stop at the NR mismatch tolerance (1e-8 MVA) from different starting points
    # (warm start vs default start), so flows agree to the convergence tolerance, not to
    # machine precision: checked at 1e-6 MVA -> 2.7e-5 MW gap, 1e-9 MVA -> 2e-12 MW gap.
    np.testing.assert_allclose(f.p_from.to_numpy(), expect.p_from.to_numpy(), atol=1e-5)
    # engine restores the element afterwards
    assert bool(net.line.at[br.at[row, "eidx"], "in_service"])


def test_case9_generator_branches_are_islanding():
    net, br, eng = _engine("case9")
    gen_buses = set(net.gen.bus) | set(net.ext_grid.bus)
    # each generator hangs off one radial branch: 3 bridges
    assert len(eng.bridges) == 3
    for row in eng.bridges:
        isl = eng.island_buses(row)
        assert len(isl) == 1 and isl <= gen_buses


def test_case9_gen_branch_outage_redispatches_lost_unit():
    net, br, eng = _engine("case9")
    g_bus = int(net.gen.bus.iloc[0])
    row = [r for r in eng.bridges if eng.island_buses(r) == {g_bus}][0]
    ctg = [c for c in p1_contingencies(net, br) if c.kind == "branch" and c.idx == row][0]
    s, _, _ = eng.run(ctg)
    assert s["status"] == "island"
    assert s["lost_gen_mw"] == pytest.approx(float(net.gen.p_mw.iloc[0]))
    assert s["lost_load_mw"] == 0.0


def _dc_solved(net):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp.rundcpp(net)


@pytest.mark.parametrize("name", ["case9", "case14", "case30"])
def test_lodf_matches_dc_power_flow_exactly(name):
    """LODF-predicted post-outage flows equal a DC power flow with the branch removed."""
    net = load_builtin(name)
    br = branch_table(net, monitor_kv=0.0)
    _dc_solved(net)
    scr = DCScreen(net, br, branch_flows(net, br))
    checked = 0
    for k in br.index:
        post = scr.branch_outage_flows(k)
        if post is None:
            continue
        n2 = copy.deepcopy(net)
        set_branch(n2, br, k, False)
        _dc_solved(n2)
        dc = branch_flows(n2, br).p_from.to_numpy()
        np.testing.assert_allclose(post, dc, atol=1e-6)
        checked += 1
    assert checked >= 5


def test_ptdf_gen_outage_matches_dc_power_flow():
    net = load_builtin("case14")
    br = branch_table(net, monitor_kv=0.0)
    _dc_solved(net)
    scr = DCScreen(net, br, branch_flows(net, br))
    gi = int(net.gen.index[net.gen.p_mw > 1][0])
    post = scr.gen_outage_flows(gi)
    n2 = copy.deepcopy(net)
    lost = float(n2.gen.at[gi, "p_mw"])
    n2.gen.at[gi, "in_service"] = False
    redispatch(n2, lost)
    _dc_solved(n2)
    np.testing.assert_allclose(post, branch_flows(n2, br).p_from.to_numpy(), atol=1e-6)


def test_lodf_close_to_ac_on_activsg_sample(activsg):
    net = copy.deepcopy(activsg)
    br = branch_table(net)
    eng = ContingencyEngine(net, br, CRIT)
    scr = DCScreen(net, br, eng.base_flows)
    rows = [r for r in br.index[br.monitored] if not scr.islanding[r]][::150][:15]
    ctgs = [c for c in p1_contingencies(net, br, gens=False) if c.idx in rows]
    for c in ctgs:
        _, _, f = eng.run(c, keep_flows=True)
        post = scr.branch_outage_flows(c.idx)
        mask = br.monitored.to_numpy() & (np.arange(len(br)) != c.idx)
        err = np.abs(f.p_from.to_numpy()[mask] - post[mask])
        # LODF applied to the AC base: flow errors are small compared with the redistributed flow
        assert err.max() < 0.1 * abs(eng.base_flows.p_from[c.idx]) + 5.0


def test_attribution_rules():
    ref = pd.DataFrame([{"cid": "L1", "vtype": "thermal", "element": "X", "value": 120.0},
                        {"cid": "L2", "vtype": "low_v", "element": "B", "value": 0.89}])
    new = pd.DataFrame([{"cid": "L1", "label": "", "vtype": "thermal", "element": "X", "value": 121.0, "limit": 110},
                        {"cid": "L1", "label": "", "vtype": "thermal", "element": "Y", "value": 111.0, "limit": 110, "row": 3},
                        {"cid": "L2", "label": "", "vtype": "low_v", "element": "B", "value": 0.875, "limit": 0.9}])
    att = attributable(new, ref, CRIT)
    # +1 pp on a pre-existing overload is not attributed; a new overload is; -0.015 pu is
    assert set(zip(att.cid, att.element)) == {("L1", "Y"), ("L2", "B")}
    assert worst_violation(att)["element"] == "Y"


def test_engine_order_independent(activsg):
    """Warm start is reset for each event, so results do not depend on event order."""
    net = copy.deepcopy(activsg)
    br = branch_table(net)
    eng = ContingencyEngine(net, br, CRIT)
    ctgs = p1_contingencies(net, br)[::300]
    a, va, _ = eng.run_many(ctgs)
    b, vb, _ = eng.run_many(ctgs[::-1])
    b = b.set_index("cid").loc[a.cid].reset_index()
    pd.testing.assert_series_equal(a.max_loading_pct, b.max_loading_pct, rtol=1e-6, check_names=False)
    pd.testing.assert_series_equal(a.vmin, b.vmin, rtol=1e-6, check_names=False)
