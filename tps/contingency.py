"""AC contingency engine (TPL-001-style P0 / P1 events).

P1 events modelled: loss of one branch (line or transformer), loss of one generating unit
(every in-service unit at or above 1 MW, including wind, solar and the slack unit) and loss of
one shunt device. Each event is solved with a full AC Newton-Raphson power flow warm-started
from the pre-contingency solution, with fall-back starts (DC angles, flat) before the event is
declared non-convergent.

Outages that split the network are handled explicitly: the energised network is the largest
connected component; the rest is de-energised and its load reported as consequential load loss.
Generation lost (the tripped unit, or units in a de-energised island) is replaced by
participation-factor redispatch of the energised dispatchable units, net of any load lost.
If the slack unit is lost, the largest remaining synchronous unit becomes the slack.
"""
from __future__ import annotations

import multiprocessing as mp
import os
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .criteria import Criteria
from .dispatch import redispatch
from .grid import Grid
from .network import (deviation_violations, loading_pct, monitored_branches, monitored_buses, radial_buses,
                      thermal_violations, voltage_violations)
from .powerflow import PFResult, slack_and_live, solve_robust


@dataclass(frozen=True)
class Contingency:
    cid: str
    kind: str      # "branch" | "gen" | "shunt"
    idx: int       # row in the Grid arrays
    label: str


def branch_ctg(g: Grid, k: int) -> Contingency:
    return Contingency(str(g.br_id[k]), "branch", int(k), f"Open {g.br_name[k]}")


def p1_contingencies(g: Grid, gens: bool = True, shunts: bool = True, min_gen_mw: float = 1.0) -> list[Contingency]:
    out = [branch_ctg(g, int(k)) for k in np.flatnonzero(g.br_on)]
    if gens:
        for i in np.flatnonzero(g.g_on & (g.g_p >= min_gen_mw)):
            out.append(Contingency(f"G{i + 1}", "gen", int(i),
                                   f"Trip {g.g_name[i]} ({g.g_fuel[i]}, {g.g_p[i]:.0f} MW)"))
    if shunts:
        for j in np.flatnonzero(g.sh_on):
            out.append(Contingency(f"S{j + 1}", "shunt", int(j), f"Trip {g.sh_name[j]} ({g.sh_mvar[j]:.0f} Mvar)"))
    return out


def event_bus(g: Grid, c: Contingency) -> tuple[int, ...]:
    if c.kind == "branch":
        return int(g.br_f[c.idx]), int(g.br_t[c.idx])
    if c.kind == "gen":
        return (int(g.g_bus[c.idx]),)
    return (int(g.sh_bus[c.idx]),)


class ContingencyEngine:
    def __init__(self, g: Grid, crit: Criteria, base: PFResult | None = None):
        self.g, self.crit = g, crit
        self.base = base if base is not None else solve_robust(g)
        if not self.base.converged:
            raise RuntimeError("pre-contingency power flow did not converge")
        ld_p, _ = g.bus_load()
        self.load_bus = ld_p > 0
        self.radial = radial_buses(g)
        self.base_loading = loading_pct(g, self.base)

    # ---------- one event ----------
    def run(self, ctg: Contingency | None, keep_flows: bool = False):
        """Solve one event (None = P0). Returns (summary dict, list of violation dicts, MW flows or None)."""
        g, c = self.g, self.crit
        saved = (g.g_p.copy(), g.br_on.copy(), g.g_on.copy(), g.sh_on.copy())
        n1 = ctg is not None
        lost_load = lost_gen = 0.0
        island = 0
        try:
            if n1:
                if ctg.kind == "branch":
                    g.br_on[ctg.idx] = False
                elif ctg.kind == "gen":
                    lost_gen += float(self.base.pg[ctg.idx])      # solved output (slack unit included)
                    g.g_on[ctg.idx] = False
                else:
                    g.sh_on[ctg.idx] = False
                ref, live = slack_and_live(g)
                dead = self.base.live & ~live
                island = int(dead.sum())
                if island:
                    on = g.ld_on & dead[g.ld_bus]
                    lost_load = float(g.ld_p[on].sum())
                    gon = g.g_on & dead[g.g_bus]
                    lost_gen += float(g.g_p[gon].sum())
                if lost_gen or lost_load:
                    redispatch(g, lost_gen - lost_load, live=live)
                r = solve_robust(g, V0=self.base.V, pin0=self.base.pin)
            else:
                r = self.base
            return self._evaluate(ctg, r, island, lost_load, lost_gen, keep_flows)
        finally:
            g.g_p, g.br_on, g.g_on, g.sh_on = saved

    def _evaluate(self, ctg, r: PFResult, island, lost_load, lost_gen, keep_flows):
        g, c = self.g, self.crit
        n1 = ctg is not None
        s = {"cid": ctg.cid if n1 else "BASE", "kind": ctg.kind if n1 else "base",
             "label": ctg.label if n1 else "System intact (P0)", "category": "P1" if n1 else "P0",
             "converged": bool(r.converged), "island_buses": island, "lost_load_mw": lost_load,
             "lost_gen_mw": lost_gen, "slack_moved": bool(r.ref != self.base.ref), "note": r.note}
        viol: list[dict] = []
        if not r.converged:
            s.update(status="diverged", max_loading_pct=np.nan, worst_branch="", vmin=np.nan, vmin_bus="", vmax=np.nan,
                     n_thermal=0, n_voltage=0, n_deviation=0)
            viol.append({"cid": s["cid"], "label": s["label"], "vtype": "diverged", "element": "", "value": np.nan,
                         "limit": np.nan})
            return s, viol, None
        limit = c.n1_limit_pct_of_rate_a if n1 else c.normal_rating_pct
        vmin, vmax = (c.v_min_emergency, c.v_max_emergency) if n1 else (c.v_min_normal, c.v_max_normal)
        th = thermal_violations(g, r, limit, c.monitor_kv)
        vv = voltage_violations(g, r, vmin, vmax, c.monitor_kv)
        dv = deviation_violations(g, r, self.base.vm, c.max_voltage_deviation, c.monitor_kv, self.load_bus,
                                  self.radial) if n1 else pd.DataFrame(columns=["bus", "element", "vtype", "value", "limit"])
        ld = np.where(monitored_branches(g, c.monitor_kv) & g.br_on, loading_pct(g, r), -np.inf)
        if n1 and ctg.kind == "branch":
            ld[ctg.idx] = -np.inf
        w = int(np.argmax(ld))
        mb = monitored_buses(g, r, c.monitor_kv)
        mbi = np.flatnonzero(mb)
        lo = int(mbi[np.argmin(r.vm[mbi])])
        at_ref = np.flatnonzero(g.g_on & (g.g_bus == r.ref))
        s.update(status="island" if island else "ok", max_loading_pct=float(ld[w]), worst_branch=str(g.br_name[w]),
                 slack_pg_mw=float(r.pg[at_ref].sum()), slack_pmax_mw=float(g.g_pmax[at_ref].sum()),
                 slack_pmin_mw=float(g.g_pmin[at_ref].sum()),
                 vmin=float(r.vm[mb].min()), vmin_bus=f"{g.bus_name[lo]} ({g.kv[lo]:.0f} kV)", vmax=float(r.vm[mb].max()), n_thermal=len(th), n_voltage=len(vv),
                 n_deviation=len(dv))
        for t in th.itertuples():
            viol.append({"cid": s["cid"], "label": s["label"], "vtype": "thermal", "element": t.element,
                         "row": int(t.row), "value": float(t.value), "limit": float(t.limit)})
        for v in [t for df in (vv, dv) if len(df) for t in df.itertuples()]:
            viol.append({"cid": s["cid"], "label": s["label"], "vtype": v.vtype, "element": v.element,
                         "bus": int(v.bus), "value": float(v.value), "limit": float(v.limit)})
        flows = r.sf.real.astype(np.float32) if keep_flows else None
        return s, viol, flows

    # ---------- many events ----------
    def run_many(self, ctgs, keep_flows: bool = False, workers: int | None = None, progress: int = 0):
        ctgs = list(ctgs)
        workers = workers if workers is not None else int(os.environ.get("TPS_WORKERS", "4"))
        if workers > 1 and len(ctgs) >= 40 and "fork" in mp.get_all_start_methods():
            global _ENGINE
            _ENGINE = self
            ctx = mp.get_context("fork")
            with ctx.Pool(workers) as pool:
                out = pool.map(_run_one, [(c, keep_flows) for c in ctgs], chunksize=8)
            _ENGINE = None
        else:
            out = []
            for k, c in enumerate(ctgs):
                out.append(self.run(c, keep_flows))
                if progress and (k + 1) % progress == 0:
                    print(f"  {k + 1}/{len(ctgs)} contingencies", flush=True)
        rows = [o[0] for o in out]
        viols = [v for o in out for v in o[1]]
        flows = {c.cid: o[2] for c, o in zip(ctgs, out) if o[2] is not None}
        cols = ["cid", "label", "vtype", "element", "value", "limit", "row", "bus"]
        return pd.DataFrame(rows), pd.DataFrame(viols, columns=cols), flows


_ENGINE: ContingencyEngine | None = None


def _run_one(args):
    c, keep = args
    return _ENGINE.run(c, keep)


# ---------- attribution ----------
ATTR_COUNTED = ("new", "worsened", "new_collapse")


def attributable(viol: pd.DataFrame, ref: pd.DataFrame, crit: Criteria) -> pd.DataFrame:
    """Classify each with-project violation against the pre-project reference.

    basis: new | worsened | new_collapse (counted) ; pre_existing | below_margin |
    not_comparable (listed, not counted). An event that diverges with the project and solved
    before it is a new collapse, whatever violations it had before. An event that already
    diverged before the project is pre-existing; if it now solves, its violations are not
    comparable with the reference and are listed only.
    """
    cols = ["cid", "label", "vtype", "element", "value", "limit", "row", "bus", "ref_value", "basis", "counts"]
    if viol is None or not len(viol):
        return pd.DataFrame(columns=cols + ["review_flag"])
    if ref is None or "cid" not in getattr(ref, "columns", []):
        ref = pd.DataFrame(columns=["cid", "vtype", "element", "value"])
    ref_map = {(a, b, e): v for a, b, e, v in zip(ref.cid, ref.vtype, ref.element.fillna(""), ref.value)}
    ref_div = set(ref.cid[ref.vtype == "diverged"])
    basis, refv = [], []
    for r in viol.itertuples():
        el = "" if pd.isna(r.element) else r.element
        key = (r.cid, r.vtype, el)
        old = ref_map.get(key, np.nan)
        if r.cid in ref_div:
            basis.append("pre_existing" if r.vtype == "diverged" else "not_comparable")
        elif r.vtype == "diverged":
            basis.append("new_collapse")
        elif key not in ref_map:
            if r.vtype == "low_v":
                basis.append("new" if r.limit - r.value > crit.new_voltage_margin_pu else "below_margin")
            elif r.vtype in ("high_v", "dev_v"):
                basis.append("new" if r.value - r.limit > crit.new_voltage_margin_pu else "below_margin")
            else:
                basis.append("new")
        else:
            if r.vtype == "thermal":
                worse = r.value - old > crit.worsen_loading_pp
            elif r.vtype == "low_v":
                worse = old - r.value > crit.worsen_voltage_pu
            elif r.vtype == "high_v":
                worse = r.value - old > crit.worsen_voltage_pu
            else:
                worse = r.value - old > crit.worsen_deviation
            basis.append("worsened" if worse else "pre_existing")
        refv.append(old)
    out = viol.copy()
    for c in ("row", "bus"):
        if c not in out:
            out[c] = np.nan
    out["ref_value"] = refv
    out["basis"] = basis
    # the 8% deviation is a voltage-stability review flag (PG 4.1.1.4(1)(c)), not a pass/fail limit
    out["counts"] = out.basis.isin(ATTR_COUNTED) & (out.vtype != "dev_v")
    out["review_flag"] = (out.vtype == "dev_v") & out.basis.isin(("new", "worsened"))
    return out[cols + ["review_flag"]].reset_index(drop=True)


def concat(frames) -> pd.DataFrame:
    """pd.concat that ignores empty frames."""
    frames = [f for f in frames if f is not None and len(f)]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def worst_violation(att: pd.DataFrame) -> pd.Series | None:
    """Governing violation: non-convergence, then the highest overload, then the worst voltage."""
    if att is None or not len(att):
        return None
    if (att.vtype == "diverged").any():
        return att[att.vtype == "diverged"].iloc[0]
    th = att[att.vtype == "thermal"]
    if len(th):
        return th.loc[th.value.idxmax()]
    lo = att[att.vtype == "low_v"]
    if len(lo):
        return lo.loc[lo.value.idxmin()]
    hi = att[att.vtype == "high_v"]
    if len(hi):
        return hi.loc[hi.value.idxmax()]
    return att.loc[att.value.idxmax()]
