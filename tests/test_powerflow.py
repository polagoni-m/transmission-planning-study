"""Power-flow sanity: power balance, published case values, ratings."""
import copy

import numpy as np
import pytest

from tps.case import load_builtin, solve
from tps.dispatch import redispatch, scale_load
from tps.network import branch_flows, branch_table, system_totals


def test_case9_balance_and_known_solution():
    net = load_builtin("case9")
    solve(net, enforce_q_lims=False)
    t = system_totals(net)
    assert abs(t["mismatch_mw"]) < 1e-6
    assert t["load_mw"] == pytest.approx(315.0)
    # MATPOWER case9 published AC solution: slack unit 71.95 MW, total losses 4.95 MW
    assert float(net.res_ext_grid.p_mw.iloc[0]) == pytest.approx(71.95, abs=0.01)
    assert t["losses_mw"] == pytest.approx(4.95, abs=0.01)


def test_case9_ratings_from_rate_a():
    net = load_builtin("case9")
    br = branch_table(net)
    # case9 line Rate A values (MVA): 3 x 250 generator branches + 250/150/300/150/250/250
    assert sorted(np.round(br[br.etype == "line"].rate_a_mva).astype(int).tolist()) == [150, 150, 250, 250, 250, 250, 250, 250, 300]


def test_activsg_loads_and_matches_published_solution(activsg):
    net = copy.deepcopy(activsg)
    solve(net)
    t = system_totals(net)
    assert len(net.bus) == 2000
    assert abs(t["mismatch_mw"]) < 1e-3
    assert t["load_mw"] == pytest.approx(67109.21, abs=0.01)
    dv = (net.res_bus.vm_pu - net.bus.mpc_vm_pu).abs()
    assert dv.median() < 1e-3          # published solution reproduced
    assert dv.quantile(0.95) < 0.01


def test_activsg_branch_ratings_match_rate_a(activsg):
    from matpowercaseframes import CaseFrames

    from tps.case import fetch_case

    br = branch_table(activsg)
    cf = CaseFrames(str(fetch_case()))
    assert len(br) == len(cf.branch) == 3206
    lk = activsg._from_ppc_lookups["branch"]
    got = {(r.etype, r.eidx): r.rate_a_mva for r in br.itertuples()}
    for row in (0, 100, 2358, 2359, 3205):
        et, ei = lk.at[row, "element_type"], int(lk.at[row, "element"])
        assert got[(et, ei)] == pytest.approx(cf.branch.RATE_A.iloc[row])


def test_flows_loading_definition(activsg):
    net = copy.deepcopy(activsg)
    solve(net)
    br = branch_table(net)
    f = branch_flows(net, br)
    i = int(br.index[br.etype == "line"][0])
    s = max(np.hypot(f.p_from[i], f.q_from[i]), np.hypot(f.p_to[i], f.q_to[i]))
    assert f.loading_pct[i] == pytest.approx(100 * s / br.rate_a_mva[i])


def test_redispatch_conserves_and_respects_limits(activsg):
    net = copy.deepcopy(activsg)
    p0 = net.gen.p_mw.sum()
    left = redispatch(net, 1000.0)
    assert left == pytest.approx(0.0, abs=1e-6)
    assert net.gen.p_mw.sum() == pytest.approx(p0 + 1000.0)
    on = net.gen.in_service
    assert (net.gen.p_mw[on] <= net.gen.max_p_mw[on] + 1e-6).all()


def test_scale_load_redispatches_increase(activsg):
    net = copy.deepcopy(activsg)
    l0, g0 = net.load.p_mw.sum(), net.gen.p_mw.sum()
    scale_load(net, 1.02)
    assert net.load.p_mw.sum() == pytest.approx(1.02 * l0)
    assert net.gen.p_mw.sum() - g0 == pytest.approx(0.02 * l0)
