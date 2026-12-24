"""Large-load (data-center) interconnection study.

For each candidate point of interconnection (POI) a constant-power load is stepped up in
fixed increments. At each step the case is redispatched (participation factors), the P0
case is solved, and a screened P1 set (DC-flagged events, DC top-N, all branch outages
within two buses of the POI, plus every event that violated in the pre-project case) is
solved in full AC. The maximum load is the last step with no violation attributable to
the load (new, or pre-existing and worsened beyond the criteria margins). The governing
violation then drives an upgrade, and the search resumes from the previous maximum.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contingency import ContingencyEngine, attributable, p1_contingencies, worst_violation
from .criteria import Criteria
from .dcscreen import DCScreen, bus_hops, impact_filter, project_dfax, select_events
from .dispatch import redispatch
from .network import branch_table

RECONDUCTOR_RATE_FACTOR = 1.5   # assumed: higher-capacity conductor on the same right of way
RECONDUCTOR_R_FACTOR = 0.7      # assumed: lower resistance of the larger conductor
CAP_BANK_MVAR = 150.0           # assumed switched shunt capacitor size at the POI


@dataclass
class Upgrade:
    kind: str
    description: str
    element: str = ""


@dataclass
class StepResult:
    mw: float
    ok: bool
    p0_ok: bool
    events_run: int
    max_loading_pct: float
    vmin_pu: float
    violations: pd.DataFrame = field(default_factory=pd.DataFrame)


def _add_parallel(net, etype: str, eidx: int, suffix: str) -> int:
    new = int(net[etype].index.max()) + 1
    net[etype].loc[new] = net[etype].loc[eidx]
    net[etype].at[new, "name"] = f"{net[etype].at[eidx, 'name'] or etype}-{suffix}"
    return new


def apply_upgrade(net, br: pd.DataFrame, worst: pd.Series, poi_bus: int, history: list[Upgrade]) -> Upgrade:
    """Choose and apply a mitigation for the governing violation."""
    if worst["vtype"] == "thermal":
        row = int(worst["row"])
        et, ei, name = br.at[row, "etype"], int(br.at[row, "eidx"]), br.at[row, "name"]
        already = sum(1 for u in history if u.element == name)
        if et == "line" and already == 0:
            net.line.at[ei, "rate_a_mva"] *= RECONDUCTOR_RATE_FACTOR
            net.line.at[ei, "r_ohm_per_km"] *= RECONDUCTOR_R_FACTOR
            net.line.at[ei, "max_i_ka"] *= RECONDUCTOR_RATE_FACTOR
            return Upgrade("reconductor", f"Reconductor {name}: Rate A x{RECONDUCTOR_RATE_FACTOR:g}", name)
        _add_parallel(net, et, ei, "new")
        what = "second circuit" if et == "line" else "parallel transformer"
        return Upgrade("new_circuit" if et == "line" else "new_xfmr", f"Add {what} alongside {name}", name)
    vt = worst["vtype"]
    if vt == "diverged" and worst.get("strengthen_outaged", False):
        cid = str(worst["cid"])
        et = {"L": "line", "T": "trafo", "I": "impedance"}[cid[0]]
        ei = int(cid[1:])
        name = br.name[(br.etype == et) & (br.eidx == ei)].iloc[0]
        _add_parallel(net, et, ei, "new")
        return Upgrade("new_circuit" if et == "line" else "new_xfmr",
                       f"Add {'second circuit' if et == 'line' else 'parallel transformer'} alongside {name}", name)
    bus = poi_bus
    if vt in ("low_v", "high_v") and not pd.isna(worst.get("bus", np.nan)):
        bus = int(worst["bus"])
    import pandapower as pp
    if vt == "high_v":
        pp.create_shunt(net, bus, q_mvar=CAP_BANK_MVAR, p_mw=0.0, name=f"reactor-{bus}")
        return Upgrade("reactor", f"Add {CAP_BANK_MVAR:.0f} Mvar shunt reactor at {net.bus.name.at[bus]}",
                       f"reactor@{bus}")
    pp.create_shunt(net, bus, q_mvar=-CAP_BANK_MVAR, p_mw=0.0, name=f"cap-{bus}")
    return Upgrade("cap_bank", f"Add {CAP_BANK_MVAR:.0f} Mvar shunt capacitor at {net.bus.name.at[bus]}",
                   f"cap@{bus}")


class LargeLoadStudy:
    def __init__(self, base_net, crit: Criteria, ref_p0: pd.DataFrame, ref_p1: pd.DataFrame,
                 pf: float = 0.98, step_mw: float = 100.0, max_mw: float = 3000.0, hops: int = 2,
                 top_n: int = 40, progress: bool = True):
        self.base_net, self.crit = base_net, crit
        self.ref_p0, self.ref_p1 = ref_p0, ref_p1
        self.tanphi = float(np.tan(np.arccos(pf)))
        self.step, self.max_mw, self.hops, self.top_n = step_mw, max_mw, hops, top_n
        self.ref_cids = set(ref_p1.cid) if len(ref_p1) else set()
        self.progress = progress

    def _set_load(self, net, lidx: int, mw: float) -> None:
        old = float(net.load.at[lidx, "p_mw"])
        net.load.at[lidx, "p_mw"] = mw
        net.load.at[lidx, "q_mvar"] = mw * self.tanphi
        redispatch(net, mw - old)

    def evaluate(self, net, lidx: int, poi_bus: int, mw: float) -> StepResult:
        self._set_load(net, lidx, mw)
        br = branch_table(net, self.crit.monitor_kv)
        try:
            eng = ContingencyEngine(net, br, self.crit)
        except Exception:
            v = pd.DataFrame([{"cid": "BASE", "label": "System intact (P0)", "vtype": "diverged",
                               "element": "", "value": np.nan, "limit": np.nan, "ref_value": np.nan}])
            return StepResult(mw, False, False, 0, np.nan, np.nan, v)
        scr = DCScreen(net, br, eng.base_flows)
        dfax = project_dfax(scr, net, poi_bus, inject=False)
        hops = bus_hops(br, poi_bus, self.crit.voltage_hops)
        s0, v0, _ = eng.run(None)
        att0 = impact_filter(attributable(pd.DataFrame(v0), self.ref_p0, self.crit), dfax, hops, self.crit)
        if len(att0):
            return StepResult(mw, False, False, 0, s0["max_loading_pct"], s0["vmin"], att0)
        ctgs = p1_contingencies(net, br)
        sel, _ = select_events(net, br, ctgs, self.crit, eng.base_flows, poi_bus, self.hops, self.top_n,
                               self.ref_cids)
        res, viol, _ = eng.run_many(sel)
        att = impact_filter(attributable(viol, self.ref_p1, self.crit), dfax, hops, self.crit)
        conv = res[res.converged]
        return StepResult(mw, len(att) == 0, True, len(sel), float(conv.max_loading_pct.max()),
                          float(conv.vmin.min()), att)

    def search(self, net, lidx: int, poi_bus: int, start_mw: float, curve: list) -> tuple[float, StepResult | None]:
        """Step up from start_mw; return (max acceptable MW, first failing step)."""
        best = start_mw
        mw = start_mw + self.step
        while mw <= self.max_mw + 1e-9:
            gen_before = net.gen.p_mw.copy()
            load_before = float(net.load.at[lidx, "p_mw"])
            r = self.evaluate(net, lidx, poi_bus, mw)
            curve.append({"mw": mw, "ok": r.ok, "max_loading_pct": r.max_loading_pct, "vmin_pu": r.vmin_pu,
                          "events_run": r.events_run})
            if self.progress:
                print(f"    {mw:6.0f} MW  ok={r.ok}  events={r.events_run}  maxload={r.max_loading_pct:.1f}%",
                      flush=True)
            # restore the load/dispatch to the last acceptable point
            net.load.at[lidx, "p_mw"] = load_before
            net.load.at[lidx, "q_mvar"] = load_before * self.tanphi
            net.gen["p_mw"] = gen_before
            if not r.ok:
                return best, r
            best = mw
            self._set_load(net, lidx, mw)
            mw += self.step
        return best, None

    def run_poi(self, poi: dict, rounds: int = 3) -> dict:
        net = copy.deepcopy(self.base_net)
        bus = int(poi["bus"])
        import pandapower as pp
        lidx = pp.create_load(net, bus, p_mw=0.0, q_mvar=0.0, name=f"DC-{poi['key']}")
        history: list[Upgrade] = []
        stages = []
        curve: list = []
        start = 0.0
        for rnd in range(rounds + 1):
            best, fail = self.search(net, lidx, bus, start, curve)
            stage = {"round": rnd, "upgrades": [u.description for u in history], "max_mw": best}
            if fail is not None:
                w = worst_violation(fail.violations)
                stage.update(limit_mw=fail.mw, limit_type=w["vtype"], limit_element=w["element"],
                             limit_event=w["label"], limit_value=None if pd.isna(w["value"]) else float(w["value"]),
                             limit_ref_value=None if pd.isna(w.get("ref_value", np.nan)) else float(w["ref_value"]),
                             n_attributable=int(len(fail.violations)))
            stages.append(stage)
            if fail is None or rnd == rounds:
                break
            br = branch_table(net, self.crit.monitor_kv)
            up = apply_upgrade(net, br, w, bus, history)
            history.append(up)
            stages[-1]["next_upgrade"] = up.description
            if self.progress:
                print(f"  upgrade: {up.description}", flush=True)
            start = best
        return {"poi": poi, "stages": stages, "curve": curve,
                "upgrades": [{"kind": u.kind, "description": u.description} for u in history]}


def best_stage(stages: list[dict]) -> dict:
    """Highest acceptable load, reached with the fewest upgrades (later upgrades may not help)."""
    top = max(s["max_mw"] for s in stages)
    return next(s for s in stages if s["max_mw"] == top)
