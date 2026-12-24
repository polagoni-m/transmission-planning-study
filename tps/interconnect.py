"""Generation / storage interconnection impact study (solar + BESS hybrid at one POI).

For each dispatch scenario the pre-project case and the with-project case are solved with
the same screened P1 event set (DC-flagged and DC top-N events of both cases, all branch
outages within three buses of the POI, and the loss of the plant itself), and violations
attributable to the project are identified. The plant is a voltage-controlling unit at the
POI with reactive capability of +/-0.95 power factor at its MW rating (assumed), with the
POI voltage schedule set to the pre-project voltage. Its output displaces other units by
participation-factor redispatch.
"""
from __future__ import annotations

import copy

import numpy as np
import pandapower as pp
import pandas as pd

from .contingency import ContingencyEngine, attributable, p1_contingencies, worst_violation
from .criteria import Criteria
from .dcscreen import DCScreen, bus_hops, impact_filter, project_dfax, select_events
from .dispatch import redispatch, scale_load
from .large_load import apply_upgrade
from .network import branch_table
from .shortcircuit import fault_level


def build_scenario(sp_net, sc: dict):
    net = copy.deepcopy(sp_net)
    if sc.get("load_factor", 1.0) != 1.0:
        scale_load(net, sc["load_factor"], respect_pmin=False)
    if sc.get("switch_caps_off") and len(net.shunt):
        # operator practice at light load: switched shunt capacitors out of service
        net.shunt.loc[net.shunt.q_mvar < 0, "in_service"] = False
    if sc.get("renewables") == "max" and len(net.sgen):
        add = float((net.sgen.max_p_mw - net.sgen.p_mw).clip(lower=0).sum())
        net.sgen["p_mw"] = net.sgen[["p_mw", "max_p_mw"]].max(axis=1)
        redispatch(net, -add, respect_pmin=False)
    return net


def add_plant(net, poi_bus: int, p_mw: float, rating_mw: float, pf: float, vm_pu: float) -> int:
    q = rating_mw * float(np.tan(np.arccos(pf)))
    gi = pp.create_gen(net, poi_bus, p_mw=p_mw, vm_pu=vm_pu, sn_mva=rating_mw, max_q_mvar=q, min_q_mvar=-q,
                       max_p_mw=p_mw, min_p_mw=p_mw, name="PROJECT solar+BESS")
    redispatch(net, -p_mw, respect_pmin=False)
    # the project is a fixed injection, it does not take part in redispatch
    net.gen.at[gi, "max_p_mw"] = p_mw
    net.gen.at[gi, "min_p_mw"] = p_mw
    return gi


class GenInterconnectStudy:
    def __init__(self, sp_net, crit: Criteria, poi: dict, plant: dict, scenarios: list[dict],
                 hops: int = 3, top_n: int = 40, progress: bool = True):
        self.sp_net, self.crit, self.poi, self.plant, self.scenarios = sp_net, crit, poi, plant, scenarios
        self.hops, self.top_n, self.progress = hops, top_n, progress
        self.rating = plant["solar_mw"] + plant["bess_mw"]

    def plant_mw(self, sc: dict) -> float:
        return self.plant["solar_mw"] * sc["solar_frac"] + self.plant["bess_mw"] * sc["bess_frac"]

    def _evaluate(self, upgrades_net_fn, sc: dict) -> dict:
        bus = int(self.poi["bus"])
        pre = upgrades_net_fn(build_scenario(self.sp_net, sc))
        br_pre = branch_table(pre, self.crit.monitor_kv)
        eng_pre = ContingencyEngine(pre, br_pre, self.crit)
        vm_sched = float(pre.res_bus.vm_pu.at[bus])
        post = copy.deepcopy(pre)
        pmw = self.plant_mw(sc)
        gi = add_plant(post, bus, pmw, self.rating, self.plant["pf"], vm_sched)
        br_post = branch_table(post, self.crit.monitor_kv)
        eng_post = ContingencyEngine(post, br_post, self.crit)
        scr = DCScreen(post, br_post, eng_post.base_flows)
        dfax = project_dfax(scr, post, bus, inject=pmw >= 0)
        hops = bus_hops(br_post, bus, self.crit.voltage_hops)
        # P0
        s0a, v0a, _ = eng_pre.run(None)
        s0b, v0b, _ = eng_post.run(None)
        att0 = impact_filter(attributable(pd.DataFrame(v0b), pd.DataFrame(v0a), self.crit), dfax, hops, self.crit)
        sc_pre = fault_level(pre, bus)
        sc_post = fault_level(post, bus, ibr_mva=self.rating)
        if len(att0):
            # P0 must be mitigated first; P1 is evaluated once the intact system is clean
            row = {"scenario": sc["key"], "plant_mw": pmw, "events_run": 0,
                   "p0_max_loading_pre": s0a["max_loading_pct"], "p0_max_loading_post": s0b["max_loading_pct"],
                   "p1_max_loading_pre": np.nan, "p1_max_loading_post": np.nan, "poi_vm_pre": vm_sched,
                   "poi_vm_post": float(post.res_bus.vm_pu.at[bus]), "plant_q_mvar": float(post.res_gen.q_mvar.at[gi]),
                   "p1_vmin_pre": np.nan, "p1_vmin_post": np.nan, "n_attributable": int(len(att0)),
                   "n_att_thermal": int((att0.vtype == "thermal").sum()),
                   "n_att_voltage": int(att0.vtype.isin(["low_v", "high_v"]).sum()), "n_att_diverged": 0,
                   "p0_only": True}
            row.update(sk_mva_pre=sc_pre["sk_mva_grid"], ik_ka_pre=sc_pre["ik_ka_grid"], ik_ka_post=sc_post["ik_ka_total"],
                       ik_ka_ibr=sc_post["ik_ka_ibr"], scr=sc_pre["sk_mva_grid"] / self.rating)
            return {"row": row, "att": att0.assign(scenario=sc["key"]), "br_post": br_post}
        # screened P1 set (union of both cases' screens + the plant trip)
        c_pre = p1_contingencies(pre, br_pre)
        c_post = p1_contingencies(post, br_post)
        sel_a, _ = select_events(pre, br_pre, c_pre, self.crit, eng_pre.base_flows, bus, self.hops, self.top_n)
        sel_b, _ = select_events(post, br_post, c_post, self.crit, eng_post.base_flows, bus, self.hops, self.top_n,
                                 extra_cids={f"G{gi}"})
        cids = {c.cid for c in sel_a} | {c.cid for c in sel_b}
        ev_a = [c for c in c_pre if c.cid in cids]
        ev_b = [c for c in c_post if c.cid in cids]
        ra, va, _ = eng_pre.run_many(ev_a)
        rb, vb, _ = eng_post.run_many(ev_b)
        att1 = impact_filter(attributable(vb, va, self.crit), dfax, hops, self.crit)
        att = pd.concat([att0, att1], ignore_index=True) if len(att0) else att1
        poi_row = {
            "scenario": sc["key"], "plant_mw": pmw, "events_run": len(ev_b),
            "p0_max_loading_pre": s0a["max_loading_pct"], "p0_max_loading_post": s0b["max_loading_pct"],
            "p1_max_loading_pre": float(ra.max_loading_pct.max()), "p1_max_loading_post": float(rb.max_loading_pct.max()),
            "poi_vm_pre": vm_sched, "poi_vm_post": float(post.res_bus.vm_pu.at[bus]),
            "plant_q_mvar": float(post.res_gen.q_mvar.at[gi]),
            "p1_vmin_pre": float(ra.vmin.min()), "p1_vmin_post": float(rb.vmin.min()),
            "n_attributable": int(len(att)),
            "n_att_thermal": int((att.vtype == "thermal").sum()) if len(att) else 0,
            "n_att_voltage": int(att.vtype.isin(["low_v", "high_v"]).sum()) if len(att) else 0,
            "n_att_diverged": int((att.vtype == "diverged").sum()) if len(att) else 0, "p0_only": False,
        }
        poi_row.update(sk_mva_pre=sc_pre["sk_mva_grid"], ik_ka_pre=sc_pre["ik_ka_grid"],
                       ik_ka_post=sc_post["ik_ka_total"], ik_ka_ibr=sc_post["ik_ka_ibr"],
                       scr=sc_pre["sk_mva_grid"] / self.rating)
        return {"row": poi_row, "att": att.assign(scenario=sc["key"]), "br_post": br_post}

    def _replay(self, net, applied: list, log: list | None = None):
        """Apply the accumulated mitigations (identified by element name) to a fresh scenario net."""
        hist: list = []
        for w in applied:
            br = branch_table(net, self.crit.monitor_kv)
            w2 = w.copy()
            if w2["vtype"] == "thermal":
                match = br.index[br.name == w2["element"]]
                if not len(match):
                    continue
                w2["row"] = int(match[0])
            hist.append(apply_upgrade(net, br, w2, int(self.poi["bus"]), hist))
        if log is not None:
            log[:] = [h.description for h in hist]
        return net

    def run(self, rounds: int = 3) -> dict:
        applied: list = []
        rounds_out = []
        descriptions: list = []
        for rnd in range(rounds + 1):
            log: list = []
            rows, atts = [], []
            for sc in self.scenarios:
                r = self._evaluate(lambda n: self._replay(n, applied, log), sc)
                rows.append(r["row"])
                if len(r["att"]):
                    atts.append(r["att"])
                if self.progress:
                    print(f"  round {rnd} {sc['key']}: plant {r['row']['plant_mw']:.0f} MW, "
                          f"attributable={r['row']['n_attributable']}", flush=True)
            descriptions = list(log)
            att = pd.concat(atts, ignore_index=True) if atts else pd.DataFrame()
            rounds_out.append({"round": rnd, "upgrades": descriptions, "table": pd.DataFrame(rows),
                               "violations": att})
            if not len(att) or rnd == rounds:
                break
            applied.append(gen_worst(att))
        return {"rounds": rounds_out, "upgrades": descriptions}


def _describe(w: pd.Series) -> str:
    if w["vtype"] == "thermal":
        return f"Mitigate overload of {w['element']} (worst: {w['label']}, {w['value']:.1f}% of Rate A)"
    if w["vtype"] in ("low_v", "high_v"):
        return f"Reactive support for {w['element']} ({w['vtype']}, {w['value']:.3f} pu under {w['label']})"
    return f"Mitigate non-convergence under {w['label']}"


def gen_worst(att: pd.DataFrame) -> pd.Series:
    """Mitigation priority for a generation project: overloads first (export path), then
    non-convergence (strengthen the outaged path), then low and high voltage."""
    th = att[att.vtype == "thermal"]
    if len(th):
        return th.loc[th.value.idxmax()]
    dv = att[(att.vtype == "diverged") & att.cid.str.match(r"^[LTI]\d+$")]
    if len(dv):
        w = dv.iloc[0].copy()
        w["strengthen_outaged"] = True
        return w
    return worst_violation(att[att.vtype != "diverged"]) if (att.vtype != "diverged").any() else att.iloc[0]
