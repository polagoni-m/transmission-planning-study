"""Generation / storage interconnection impact study (solar + BESS hybrid at one POI).

Scenarios are built from the study case: load level (scaled, redispatched), wind and solar
output (case dispatch, or a stated fraction of Pmax with the change redispatched), then the
case shunt capacitors are set by a stated switching rule so that the pre-project case meets
the P0 voltage criteria (switch_shunts_for_voltage).

For each scenario the pre-project and with-project cases are solved with the same screened
P1 event set (DC-flagged and DC top-N events of both cases, every outage within three buses of
the POI, and the loss of the plant itself). P0 and P1 are always both evaluated and reported
separately. The plant is a voltage-controlling inverter-based unit at the POI with reactive
capability of +/-0.95 power factor at its MW rating (assumed), its voltage schedule set to the
pre-project POI voltage; its output displaces other units by participation-factor redispatch.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .contingency import ContingencyEngine, attributable, concat, p1_contingencies, worst_violation
from .criteria import Criteria
from .dcscreen import DCScreen, impact_filter, project_dfax, select_events
from .dispatch import redispatch, scale_load, set_renewables
from .grid import Grid
from .large_load import Upgrade, add_switched_bank, apply_upgrade
from .network import monitored_buses
from .powerflow import solve_robust
from .shortcircuit import fault_level

PROJECT_NAME = "PROJECT solar+BESS"


def switch_shunts_for_voltage(g: Grid, crit: Criteria, max_steps: int = 400, r=None) -> dict:
    """Stated switching rule for the case's capacitors (reactors stay in service):
    while any monitored bus is above the P0 maximum, switch out the in-service case capacitor at
    the highest-voltage bus; then, while any monitored bus is below the P0 minimum, switch back in
    the switched-out capacitor at the lowest-voltage bus. One bank per power-flow solution."""
    cap = (g.sh_mvar > 0) & ~g.sh_auto
    out_list: list[int] = [int(j) for j in np.flatnonzero(cap & ~g.sh_on)]
    r = r if r is not None else solve_robust(g)
    for _ in range(max_steps):
        if not r.converged:
            break
        mon = monitored_buses(g, r, crit.monitor_kv)
        vm = r.vm
        if (vm[mon] > crit.v_max_normal + 1e-9).any():
            cand = np.flatnonzero(cap & g.sh_on)
            if not len(cand):
                break
            j = cand[np.argmax(vm[g.sh_bus[cand]])]
            if vm[g.sh_bus[j]] <= 1.0:
                break
            g.sh_on[j] = False
            out_list.append(int(j))
        elif (vm[mon] < crit.v_min_normal - 1e-9).any() and out_list:
            cand = np.array(out_list)
            j = cand[np.argmin(vm[g.sh_bus[cand]])]
            g.sh_on[j] = True
            out_list.remove(int(j))
        else:
            break
        r = solve_robust(g, V0=r.V, pin0=r.pin)
    return {"caps_switched_out": len(out_list), "mvar_switched_out": float(g.sh_mvar[out_list].sum()) if out_list else 0.0,
            "converged": bool(r.converged), "result": r}


def reduce_load_with_switching(g: Grid, target: float, crit: Criteria, step: float = 0.05) -> dict:
    """Lower the load to `target` x the study case in steps of `step`, redispatching each step and
    applying the capacitor switching rule after each step (as operators switch capacitors out
    while load falls)."""
    level = 1.0
    r = solve_robust(g)
    info: dict = {}
    while level - target > 1e-9:
        nxt = max(target, level - step)
        info["unplaced_mw"] = scale_load(g, nxt / level, respect_pmin=False)
        level = nxt
        r = solve_robust(g, V0=r.V, pin0=r.pin) if r.converged else solve_robust(g)
        info.update(switch_shunts_for_voltage(g, crit, r=r))
        r = info.pop("result")
    return info


def build_scenario(study_case: Grid, sc: dict, crit: Criteria) -> tuple[Grid, dict]:
    g = study_case.copy()
    info: dict = {}
    if sc.get("renewables_frac") is not None:
        info["renewable_change_mw"] = set_renewables(g, sc["renewables_frac"])
    lf = sc.get("load_factor", 1.0)
    if sc.get("switch_shunts"):
        info.update(reduce_load_with_switching(g, lf, crit))
    elif lf != 1.0:
        info["unplaced_mw"] = scale_load(g, lf, respect_pmin=False)
    ren = g.g_on & np.isin(g.g_fuel, ("wind", "solar"))
    ld_p, _ = g.bus_load()
    info.update(load_mw=float(ld_p.sum()), wind_solar_mw=float(g.g_p[ren].sum()))
    return g, info


def add_plant(g: Grid, poi_bus: int, p_mw: float, rating_mw: float, pf: float, vm_pu: float) -> int:
    q = rating_mw * float(np.tan(np.arccos(pf)))
    gi = g.add_gen(poi_bus, p_mw, q, -q, vm_pu, rating_mw / pf, p_mw, p_mw, "ibr", PROJECT_NAME)
    g.g_p[gi] = 0.0
    redispatch(g, -p_mw, respect_pmin=False)   # other units make room for the project output
    g.g_p[gi] = p_mw
    return gi


class GenInterconnectStudy:
    def __init__(self, study_case: Grid, crit: Criteria, poi: dict, plant: dict, scenarios: list[dict], hops: int = 3,
                 top_n: int = 40, progress: bool = True):
        self.case, self.crit, self.poi, self.plant, self.scenarios = study_case, crit, poi, plant, scenarios
        self.hops, self.top_n, self.progress = hops, top_n, progress
        self.rating = plant["solar_mw"] + plant["bess_mw"]
        self._cache: dict = {}

    def plant_mw(self, sc: dict) -> float:
        return self.plant["solar_mw"] * sc["solar_frac"] + self.plant["bess_mw"] * sc["bess_frac"]

    def evaluate(self, sc: dict, upgrades: list) -> dict:
        bus = int(self.poi["bus"])
        if sc["key"] not in self._cache:
            self._cache[sc["key"]] = build_scenario(self.case, sc, self.crit)
        pre, info = self._cache[sc["key"]]
        pre, info = pre.copy(), dict(info)
        log: list[Upgrade] = []
        for u in upgrades:
            log.append(u(pre, log))
        r_pre = solve_robust(pre)
        eng_pre = ContingencyEngine(pre, self.crit, r_pre)
        vm_sched = float(r_pre.vm[bus])
        post = pre.copy()
        pmw = self.plant_mw(sc)
        gi = add_plant(post, bus, pmw, self.rating, self.plant["pf"], vm_sched)
        r_post = solve_robust(post, V0=r_pre.V)
        row = {"scenario": sc["key"], "plant_mw": pmw, "load_mw": info["load_mw"],
               "wind_solar_mw": info["wind_solar_mw"], "caps_switched_out": info.get("caps_switched_out", 0),
               "poi_vm_pre": vm_sched, "p0_converged_post": bool(r_post.converged)}
        if not r_post.converged:
            att = attributable(pd.DataFrame([{"cid": "BASE", "label": "System intact (P0)", "vtype": "diverged",
                                              "element": "", "value": np.nan, "limit": np.nan}]), None, self.crit)
            att["dfax"], att["hops"], att["impact"], att["category"] = np.nan, 0, True, "P0"
            return {"row": row, "att": att.assign(scenario=sc["key"]), "upgrades": [u.description for u in log]}
        eng_post = ContingencyEngine(post, self.crit, r_post)
        scr_pre = DCScreen(pre, r_pre, self.crit.monitor_kv)
        scr = DCScreen(post, r_post, self.crit.monitor_kv)
        dfax = project_dfax(scr, post, bus, inject=pmw >= 0)
        s0a, v0a, _ = eng_pre.run(None)
        s0b, v0b, _ = eng_post.run(None)
        c_pre = p1_contingencies(pre)
        c_post = p1_contingencies(post)
        by_cid = {c.cid: c for c in c_post}
        sel_a, _ = select_events(pre, scr_pre, c_pre, self.crit, bus, self.hops, self.top_n)
        sel_b, _ = select_events(post, scr, c_post, self.crit, bus, self.hops, self.top_n, extra_cids={f"G{gi + 1}"})
        cids = {c.cid for c in sel_a} | {c.cid for c in sel_b}
        ra, va, _ = eng_pre.run_many([c for c in c_pre if c.cid in cids])
        rb, vb, _ = eng_post.run_many([c for c in c_post if c.cid in cids])
        att0 = attributable(pd.DataFrame(v0b), pd.DataFrame(v0a), self.crit).assign(category="P0")
        att1 = attributable(vb, va, self.crit).assign(category="P1")
        att = impact_filter(concat([att0, att1]), post, scr, dfax, bus, self.crit, by_cid)
        cnt = att[att.counts & att.impact] if len(att) else att
        sc_pre = fault_level(pre, bus)
        row.update({
            "events_run": len(cids), "poi_vm_post": float(r_post.vm[bus]), "plant_q_mvar": float(r_post.qg[gi]),
            "p0_max_loading_pre": s0a["max_loading_pct"], "p0_max_loading_post": s0b["max_loading_pct"],
            "p0_vmin_pre": s0a["vmin"], "p0_vmin_post": s0b["vmin"], "p0_vmax_pre": s0a["vmax"],
            "p0_vmax_post": s0b["vmax"],
            "p1_max_loading_pre": float(ra.max_loading_pct.max()), "p1_max_loading_post": float(rb.max_loading_pct.max()),
            "p1_vmin_pre": float(ra.vmin.min()), "p1_vmin_post": float(rb.vmin.min()),
            "p1_vmax_pre": float(ra.vmax.max()), "p1_vmax_post": float(rb.vmax.max()),
            "p1_diverged_pre": int((~ra.converged).sum()), "p1_diverged_post": int((~rb.converged).sum()),
            "p0_new": int((cnt.category == "P0").sum()) if len(cnt) else 0,
            "p1_new": int((cnt.category == "P1").sum()) if len(cnt) else 0,
            "n_new_thermal": int((cnt.vtype == "thermal").sum()) if len(cnt) else 0,
            "n_new_voltage": int(cnt.vtype.isin(["low_v", "high_v", "dev_v"]).sum()) if len(cnt) else 0,
            "n_new_diverged": int((cnt.vtype == "diverged").sum()) if len(cnt) else 0,
            "n_set_aside": int((att.counts & ~att.impact).sum()) if len(att) else 0,
            "sk_mva_sync": sc_pre["sk_mva_sync"], "scr": sc_pre["sk_mva_sync"] / self.rating,
        })
        return {"row": row, "att": att.assign(scenario=sc["key"]), "upgrades": [u.description for u in log],
                "by_cid": by_cid}

    def run(self, rounds: int = 3) -> dict:
        upgrades: list = []          # callables (grid, history) -> Upgrade, replayed on every scenario
        out = []
        bus = int(self.poi["bus"])
        for rnd in range(rounds + 1):
            rows, atts, desc, by_cid = [], [], [], {}
            for sc in self.scenarios:
                r = self.evaluate(sc, upgrades)
                rows.append(r["row"])
                desc = r["upgrades"]
                by_cid.update(r.get("by_cid", {}))
                if len(r["att"]):
                    atts.append(r["att"])
                if self.progress:
                    rr = r["row"]
                    print(f"  round {rnd} {sc['key']}: plant {rr['plant_mw']:.0f} MW, new P0={rr.get('p0_new')} "
                          f"P1={rr.get('p1_new')} set aside={rr.get('n_set_aside')}", flush=True)
            att = pd.concat(atts, ignore_index=True) if atts else pd.DataFrame()
            cnt = att[att.counts & att.impact] if len(att) else att
            out.append({"round": rnd, "upgrades": desc, "table": pd.DataFrame(rows), "violations": att})
            if not len(cnt) or rnd == rounds:
                break
            w = gen_worst(cnt)
            upgrades.append(_upgrade_fn(w, bus, by_cid))
        return {"rounds": out, "upgrades": out[-1]["upgrades"], "upgrade_fns": upgrades}


def _upgrade_fn(w: pd.Series, poi_bus: int, by_cid: dict):
    """Record the mitigation by element identity so it can be replayed on each scenario grid."""
    w = w.copy()
    if w["vtype"] == "thermal":
        w["br_id_key"] = str(w.get("element"))

    def fn(g: Grid, hist: list) -> Upgrade:
        ww = w.copy()
        if ww["vtype"] == "thermal":
            k = int(np.flatnonzero(g.br_name == ww["br_id_key"])[0])
            ww["row"] = k
        return apply_upgrade(g, ww, poi_bus, hist, by_cid)
    return fn


def gen_worst(att: pd.DataFrame) -> pd.Series:
    """Mitigation priority for a generation project: overloads first (export path), then
    non-convergence, then voltage."""
    th = att[att.vtype == "thermal"]
    if len(th):
        return th.loc[th.value.idxmax()]
    return worst_violation(att)
