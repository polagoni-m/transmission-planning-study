"""Generation / storage interconnection impact study (solar + BESS hybrid at one POI).

Scenarios are built from the study case: load level (scaled, redispatched), wind and solar
output (case dispatch, or a stated fraction of Pmax with the change redispatched), then the
case shunt capacitors are set by a stated switching rule so that the pre-project case meets
the P0 voltage criteria (switch_shunts_for_voltage).

For each scenario and upgrade round, full AC N-1 (every branch, unit and shunt) is solved for
the pre-project and the with-project case, plus the loss of the plant itself. P0 and P1 are
always both evaluated and reported separately. The plant is a voltage-controlling
inverter-based unit at the POI with reactive capability of +/-0.95 power factor at its MW rating
(assumed), its voltage schedule set to the pre-project POI voltage; its output displaces other
units by participation-factor redispatch (decommitting units where others reach Pmin), and the
case capacitors are re-switched by the same rule after the plant is added, as an operator would.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .contingency import ContingencyEngine, attributable, concat, p1_contingencies, worst_violation
from .criteria import Criteria
from .dcscreen import DCScreen, impact_filter, project_dfax, project_dfax_losses_at_loads
from .dispatch import balance_slack, redispatch_commit, scale_load, set_renewables, units_outside_limits
from .grid import Grid
from .large_load import Upgrade, add_switched_bank, apply_upgrade
from .network import bus_hops, monitored_buses
from .powerflow import solve_robust
from .shortcircuit import fault_level

PROJECT_NAME = "PROJECT solar+BESS"
SWITCH_IN_BELOW_PU = 0.97   # a switched-out capacitor goes back in only if its own bus is below this


def switch_shunts_for_voltage(g: Grid, crit: Criteria, max_steps: int = 400, r=None) -> dict:
    """Stated switching rule for the case's capacitors (reactors stay in service):
    while any monitored bus is above the P0 maximum, switch out the in-service case capacitor at
    the highest-voltage bus; then, while any monitored bus is below the P0 minimum, switch back in
    the switched-out capacitor at the lowest-voltage bus, provided that bus is itself below
    SWITCH_IN_BELOW_PU. One bank per power-flow solution. A bank switched in one direction is not
    switched back the other way in the same call, so the rule cannot cycle."""
    cap = (g.sh_mvar > 0) & ~g.sh_auto
    out_list: list[int] = [int(j) for j in np.flatnonzero(cap & ~g.sh_on)]
    moved_out: set[int] = set()
    moved_in: set[int] = set()
    r = r if r is not None else solve_robust(g)
    for _ in range(max_steps):
        if not r.converged:
            break
        mon = monitored_buses(g, r, crit.monitor_kv)
        vm = r.vm
        if (vm[mon] > crit.v_max_normal + 1e-9).any():
            cand = np.array([j for j in np.flatnonzero(cap & g.sh_on) if int(j) not in moved_in], int)
            if not len(cand):
                break
            j = cand[np.argmax(vm[g.sh_bus[cand]])]
            if vm[g.sh_bus[j]] <= 1.0:
                break
            g.sh_on[j] = False
            out_list.append(int(j))
            moved_out.add(int(j))
        elif (vm[mon] < crit.v_min_normal - 1e-9).any() and out_list:
            cand = np.array([j for j in out_list if j not in moved_out
                             and vm[g.sh_bus[j]] < SWITCH_IN_BELOW_PU], int)
            if not len(cand):
                break
            j = cand[np.argmin(vm[g.sh_bus[cand]])]
            g.sh_on[j] = True
            out_list.remove(int(j))
            moved_in.add(int(j))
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
        info["unplaced_mw"] = scale_load(g, nxt / level)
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
        info["unplaced_mw"] = scale_load(g, lf)
    r = balance_slack(g)
    ren = g.g_on & np.isin(g.g_fuel, ("wind", "solar"))
    ld_p, _ = g.bus_load()
    info.update(load_mw=float(ld_p.sum()), wind_solar_mw=float(g.g_p[ren].sum()),
                units_decommitted=int((study_case.g_on & ~g.g_on).sum()),
                units_outside_limits=units_outside_limits(g), converged=bool(r.converged))
    return g, info


def add_plant(g: Grid, poi_bus: int, p_mw: float, rating_mw: float, pf: float, vm_pu: float) -> int:
    q = rating_mw * float(np.tan(np.arccos(pf)))
    gi = g.add_gen(poi_bus, p_mw, q, -q, vm_pu, rating_mw / pf, p_mw, p_mw, "ibr", PROJECT_NAME)
    g.g_p[gi] = 0.0
    redispatch_commit(g, -p_mw)   # other units make room for the project output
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

    def _pre(self, sc: dict, upgrades: list):
        if sc["key"] not in self._cache:
            self._cache[sc["key"]] = build_scenario(self.case, sc, self.crit)
        pre, info = self._cache[sc["key"]]
        pre, info = pre.copy(), dict(info)
        log: list[Upgrade] = []
        for u in upgrades:
            log.append(u(pre, log))
        return pre, info, log

    def _post(self, pre: Grid, r_pre, pmw: float):
        bus = int(self.poi["bus"])
        post = pre.copy()
        gi = add_plant(post, bus, pmw, self.rating, self.plant["pf"], float(r_pre.vm[bus]))
        r = balance_slack(post, V0=r_pre.V)
        sw = {"caps_switched_out": 0}
        if r.converged:
            sw = switch_shunts_for_voltage(post, self.crit, r=r)
            r = balance_slack(post, V0=sw.pop("result").V)
        return post, gi, r, sw

    def evaluate(self, sc: dict, upgrades: list) -> dict:
        bus = int(self.poi["bus"])
        pre, info, log = self._pre(sc, upgrades)
        r_pre = balance_slack(pre)
        eng_pre = ContingencyEngine(pre, self.crit, r_pre)
        vm_sched = float(r_pre.vm[bus])
        pmw = self.plant_mw(sc)
        caps_on_pre = pre.sh_on.copy()
        post, gi, r_post, sw = self._post(pre, r_pre, pmw)
        n = len(caps_on_pre)
        row = {"scenario": sc["key"], "plant_mw": pmw, "load_mw": info["load_mw"],
               "wind_solar_mw": info["wind_solar_mw"], "caps_switched_out": info.get("caps_switched_out", 0),
               "caps_reswitched_post": int((post.sh_on[:n] != caps_on_pre).sum()),
               "units_decommitted": info.get("units_decommitted", 0),
               "units_decommitted_post": int((pre.g_on & ~post.g_on[:len(pre.g_on)]).sum()),
               "units_outside_limits": units_outside_limits(post),
               "poi_vm_pre": vm_sched, "p0_converged_post": bool(r_post.converged)}
        if not r_post.converged:
            att = attributable(pd.DataFrame([{"cid": "BASE", "label": "System intact (P0)", "vtype": "diverged",
                                              "element": "", "value": np.nan, "limit": np.nan}]), None, self.crit)
            att["dfax"], att["hops"], att["impact"], att["category"] = np.nan, 0, True, "P0"
            return {"row": row, "att": att.assign(scenario=sc["key"]), "upgrades": [u.description for u in log]}
        eng_post = ContingencyEngine(post, self.crit, r_post)
        scr = DCScreen(post, r_post, self.crit.monitor_kv)
        dfax = project_dfax(scr, post, pre.g_p, bus, pmw, inject=True)
        dfax_alt, loss_share = project_dfax_losses_at_loads(scr, post, pre.g_p, bus, pmw, inject=True)
        s0a, v0a, _ = eng_pre.run(None)
        s0b, v0b, _ = eng_post.run(None)
        c_pre = p1_contingencies(pre)
        c_post = p1_contingencies(post)
        by_cid = {c.cid: c for c in c_post}
        ra, va, _ = eng_pre.run_many(c_pre)
        rb, vb, _ = eng_post.run_many(c_post)
        att0 = attributable(pd.DataFrame(v0b), pd.DataFrame(v0a), self.crit).assign(category="P0")
        att1 = attributable(vb, va, self.crit).assign(category="P1")
        att = impact_filter(concat([att0, att1]), post, scr, dfax, bus, self.crit, by_cid, dfax_alt=dfax_alt)
        cnt = att[att.counts & att.impact] if len(att) else att
        flags = att[att.review_flag & att.impact] if len(att) else att
        sc_pre = fault_level(pre, bus)
        okb = rb[rb.converged]
        row.update({
            "events_run_pre": len(c_pre), "events_run": len(c_post), "poi_vm_post": float(r_post.vm[bus]),
            "plant_q_mvar": float(r_post.qg[gi]),
            "slack_pg_pre": s0a.get("slack_pg_mw"), "slack_pg_post": s0b.get("slack_pg_mw"),
            "slack_pmin_mw": s0b.get("slack_pmin_mw"), "slack_pmax_mw": s0b.get("slack_pmax_mw"),
            "max_event_slack_pg_post": float(okb.slack_pg_mw.max()) if len(okb) else np.nan,
            "p0_max_loading_pre": s0a["max_loading_pct"], "p0_max_loading_post": s0b["max_loading_pct"],
            "p0_vmin_pre": s0a["vmin"], "p0_vmin_post": s0b["vmin"], "p0_vmax_pre": s0a["vmax"],
            "p0_vmax_post": s0b["vmax"],
            "p1_max_loading_pre": float(ra.max_loading_pct.max()), "p1_max_loading_post": float(rb.max_loading_pct.max()),
            "p1_vmin_pre": float(ra.vmin.min()), "p1_vmin_post": float(rb.vmin.min()),
            "p1_vmax_pre": float(ra.vmax.max()), "p1_vmax_post": float(rb.vmax.max()),
            "p1_diverged_pre": int((~ra.converged).sum()), "p1_diverged_post": int((~rb.converged).sum()),
            "p1_diverged_pre_events": "; ".join(ra[~ra.converged].label.astype(str)),
            "p1_diverged_post_events": "; ".join(rb[~rb.converged].label.astype(str)),
            "loss_share": loss_share, "max_dfax_loss_diff": float(np.abs(dfax - dfax_alt).max()),
            "n_loss_alt_flips": int((att.counts & (att.impact.astype(bool) != att.impact_loss_alt.astype(bool))).sum())
            if len(att) else 0,
            "p0_new": int((cnt.category == "P0").sum()) if len(cnt) else 0,
            "p1_new": int((cnt.category == "P1").sum()) if len(cnt) else 0,
            "n_new_thermal": int((cnt.vtype == "thermal").sum()) if len(cnt) else 0,
            "n_new_voltage": int(cnt.vtype.isin(["low_v", "high_v"]).sum()) if len(cnt) else 0,
            "n_new_diverged": int((cnt.vtype == "diverged").sum()) if len(cnt) else 0,
            "n_review_flags": int(len(flags)),
            "n_set_aside": int((att.counts & ~att.impact).sum()) if len(att) else 0,
            "sk_mva_sync": sc_pre["sk_mva_sync"], "scr": sc_pre["sk_mva_sync"] / self.rating,
        })
        return {"row": row, "att": att.assign(scenario=sc["key"]), "upgrades": [u.description for u in log],
                "by_cid": by_cid}

    def _event_at(self, pre: Grid, r_pre, mw: float, cid: str) -> dict:
        """Solve event `cid` with the plant at `mw`: converged flag and lowest monitored voltage."""
        post, gi, r, _ = self._post(pre, r_pre, mw)
        if r.converged:
            eng = ContingencyEngine(post, self.crit, r)
            c = {c.cid: c for c in p1_contingencies(post)}.get(cid)
            if c is not None:
                s, _, _ = eng.run(c)
                return {"mw": mw, "converged": bool(s["converged"]), "vmin": s.get("vmin"), "vmin_bus": s.get("vmin_bus", "")}
        return {"mw": mw, "converged": False, "vmin": np.nan, "vmin_bus": ""}

    def collapse_threshold(self, sc: dict, cid: str, upgrades: list = (), step: float = 25.0,
                           v_floor: float | None = None) -> dict:
        """Highest plant output (MW, in `step` increments, solar and BESS scaled together) at which
        event `cid` still solves, the first output at which it does not, the lowest monitored voltage
        for the event at each step, and the first output at which that voltage is below `v_floor`
        (default: the P1 minimum)."""
        v_floor = self.crit.v_min_emergency if v_floor is None else v_floor
        pre, _, _ = self._pre(sc, list(upgrades))
        r_pre = balance_slack(pre)
        full = self.plant_mw(sc)
        last_ok, first_bad = 0.0, None
        c0 = {c.cid: c for c in p1_contingencies(pre)}.get(cid)
        s0 = ContingencyEngine(pre, self.crit, r_pre).run(c0)[0] if c0 is not None else {}
        sweep = [{"mw": 0.0, "converged": bool(s0.get("converged", False)), "vmin": s0.get("vmin", np.nan),
                  "vmin_bus": s0.get("vmin_bus", ""), "without_plant": True}]
        mw = step
        while mw <= full + 1e-9:
            x = self._event_at(pre, r_pre, mw, cid)
            sweep.append(x)
            if not x["converged"]:
                first_bad = mw
                break
            last_ok = mw
            mw += step
        ok = [x for x in sweep if x["converged"]]
        below = [x["mw"] for x in ok if x["vmin"] < v_floor - 1e-9]
        last = next((x for x in ok if x["mw"] == last_ok), None)
        return {"scenario": sc["key"], "cid": cid, "plant_mw_full": full, "last_solved_mw": last_ok,
                "first_failed_mw": first_bad, "step_mw": step, "v_floor_pu": v_floor,
                "vmin_at_last_solved_pu": last["vmin"] if last else None,
                "vmin_bus_at_last_solved": last["vmin_bus"] if last else "",
                "vmin_without_plant_pu": sweep[0]["vmin"], "vmin_bus_without_plant": sweep[0]["vmin_bus"],
                "first_mw_below_floor": min(below) if below else None, "sweep": sweep}

    def diagnose_divergence(self, sc: dict, label: str, hops: int = 6, max_tries: int = 10) -> dict:
        """For an event that does not solve in a scenario before the project: restore, one at a time
        and nearest first, each case capacitor the switching rule took out within `hops` buses of the
        outaged element, and record whether the event then solves and its lowest monitored voltage."""
        pre, _, _ = self._pre(sc, [])
        c = next((c for c in p1_contingencies(pre) if c.label == label), None)
        if c is None:
            return {"scenario": sc["key"], "label": label, "tries": []}
        buses = ([int(pre.br_f[c.idx]), int(pre.br_t[c.idx])] if c.kind == "branch"
                 else [int(pre.g_bus[c.idx])] if c.kind == "gen" else [int(pre.sh_bus[c.idx])])
        dist: dict = {}
        for b0 in buses:
            for b, d in bus_hops(pre, b0, hops).items():
                dist[b] = min(d, dist.get(b, 99))
        n = len(self.case.sh_on)
        out = [j for j in range(n) if self.case.sh_on[j] and not pre.sh_on[j] and pre.sh_mvar[j] > 0
               and int(pre.sh_bus[j]) in dist]
        out.sort(key=lambda j: (dist[int(pre.sh_bus[j])], -pre.sh_mvar[j]))
        r0 = balance_slack(pre)
        s0 = ContingencyEngine(pre, self.crit, r0).run(c)[0]
        tries = []
        for j in out[:max_tries]:
            g = pre.copy()
            g.sh_on[j] = True
            r = balance_slack(g)
            s = ContingencyEngine(g, self.crit, r).run(c)[0] if r.converged else {"converged": False}
            b = int(g.sh_bus[j])
            tries.append({"capacitor": f"{g.bus_name[b]} ({g.kv[b]:.0f} kV)", "mvar": float(g.sh_mvar[j]),
                          "buses_away": int(dist[b]), "converged": bool(s.get("converged")),
                          "vmin": s.get("vmin"), "vmin_bus": s.get("vmin_bus", "")})
        return {"scenario": sc["key"], "label": label, "cid": c.cid, "converged_as_studied": bool(s0["converged"]),
                "caps_out_nearby": len(out), "tries": tries}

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
