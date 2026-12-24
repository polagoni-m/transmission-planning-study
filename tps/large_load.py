"""Large-load (data-center) interconnection study.

For each candidate point of interconnection (POI) a constant-power load (0.98 pf lagging) is
stepped up in fixed increments from the first step. At each step the case is redispatched
(participation factors) and the slack unit is brought back inside its limits
(tps.dispatch.balance_slack), P0 is solved, and a screened P1 set (DC-flagged events, DC top-N,
every outage within two buses of the POI, plus every event that violated in the pre-project N-1)
is solved in full AC. Each with-project violation is compared with the pre-project reference
(tps.contingency.attributable) and with the project impact screen (tps.dcscreen.impact_filter).

Two limits are reported for every round:
  * strict limit: the highest step below the first step with ANY new or worsened violation
    (thermal, voltage or non-convergence, anywhere in the monitored system);
  * attributable limit: the same, counting only violations the project materially affects
    (post-outage distribution factor >= 3% for overloads; within five buses of the POI or a
    distribution factor >= 3% on the outaged branch for voltage; every new non-convergence).
    Violations set aside by this screen are listed.

Voltage-deviation review flags are counted and listed but never decide a limit. The distribution
factor is (DC flow with the project - flow without) / project MW, taken from the actual dispatch
difference. The search continues two steps past the first attributable failure and reports
whether pass/fail is monotonic in MW; the limit is always the highest step below the first failure.

The governing attributable violation at the first failing step selects an upgrade; the search
then restarts from the first step with the upgrade in place, so every lower load is rechecked.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contingency import ContingencyEngine, attributable, concat, p1_contingencies, worst_violation
from .criteria import Criteria
from .dcscreen import DCScreen, dc_matrices, impact_filter, project_dfax, select_events
from .dispatch import balance_slack, redispatch
from .grid import Grid
from .powerflow import solve_robust
from .shortcircuit import fault_level

RECONDUCTOR_RATE_FACTOR = 1.5   # assumed: higher-capacity conductor on the same right of way
RECONDUCTOR_R_FACTOR = 0.7      # assumed: lower resistance of the larger conductor
BANK_PCT_OF_FAULT_MVA = 0.03    # shunt bank sized at 3% of the bus's synchronous fault MVA ...
BANK_STEP_MVAR = 25.0           # ... rounded to 25 Mvar, between 25 and 300 Mvar
BANK_MIN_MVAR, BANK_MAX_MVAR = 25.0, 300.0
BANK_V_IN, BANK_V_OUT = 0.97, 1.03   # capacitor switches in below 0.97 pu and out above 1.03 pu


@dataclass
class Upgrade:
    kind: str
    description: str
    element: str = ""


@dataclass
class StepResult:
    mw: float
    strict_ok: bool
    attr_ok: bool
    events_run: int
    max_loading_pct: float
    vmin_pu: float
    vmax_pu: float
    violations: pd.DataFrame = field(default_factory=pd.DataFrame)
    slack_pg_mw: float = np.nan
    slack_pmax_mw: float = np.nan
    max_event_slack_pg_mw: float = np.nan
    flag_cap_bound: bool = False
    attr_ok_old_rule: bool = True


def bank_size_mvar(g: Grid, bus: int) -> float:
    sk = fault_level(g, bus)["sk_mva_sync"]
    q = round(BANK_PCT_OF_FAULT_MVA * sk / BANK_STEP_MVAR) * BANK_STEP_MVAR
    return float(min(max(q, BANK_MIN_MVAR), BANK_MAX_MVAR))


def add_switched_bank(g: Grid, bus: int, reactor: bool = False) -> Upgrade:
    q = bank_size_mvar(g, bus)
    if reactor:
        g.add_shunt(bus, -q, f"Switched reactor {g.bus_name[bus]} (new)", auto=True, vlow=BANK_V_IN,
                    vhigh=BANK_V_OUT, on=False)
        return Upgrade("reactor", f"Add {q:.0f} Mvar switched shunt reactor at {g.bus_name[bus]} "
                                  f"({g.kv[bus]:.0f} kV)", f"reactor@{bus}")
    g.add_shunt(bus, q, f"Switched capacitor {g.bus_name[bus]} (new)", auto=True, vlow=BANK_V_IN, vhigh=BANK_V_OUT,
                on=False)
    return Upgrade("cap_bank", f"Add {q:.0f} Mvar switched shunt capacitor at {g.bus_name[bus]} "
                               f"({g.kv[bus]:.0f} kV)", f"cap@{bus}")


def _corridor(g: Grid, k: int) -> np.ndarray:
    """In-service branches of the same kind between the same two buses as branch k."""
    f, t = sorted((int(g.br_f[k]), int(g.br_t[k])))
    lo, hi = np.minimum(g.br_f, g.br_t), np.maximum(g.br_f, g.br_t)
    return np.flatnonzero(g.br_on & (lo == f) & (hi == t) & (g.br_kind == g.br_kind[k]))


def strengthen_branch(g: Grid, k: int, history: list[Upgrade]) -> Upgrade:
    """Reconductor every parallel circuit of a line corridor once; after that, or for a
    transformer, add one more parallel element."""
    group = _corridor(g, k)
    f, t = sorted((int(g.br_f[k]), int(g.br_t[k])))
    key = f"{g.bus_name[f]} - {g.bus_name[t]}"
    done = any(u.kind == "reconductor" and u.element == key for u in history)
    if g.br_kind[k] == "line" and not done:
        g.br_rate_a[group] *= RECONDUCTOR_RATE_FACTOR
        g.br_r[group] *= RECONDUCTOR_R_FACTOR
        n = len(group)
        return Upgrade("reconductor", f"Reconductor {key} ({n} circuit{'s' if n > 1 else ''}): "
                                      f"Rate A x{RECONDUCTOR_RATE_FACTOR:g}", key)
    g.add_parallel_branch(k, "new")
    n = len(group) + 1
    if g.br_kind[k] == "line":
        return Upgrade("new_circuit", f"Add circuit {n} between {key}", key)
    return Upgrade("new_xfmr", f"Add transformer {n} between {key}", key)


def apply_upgrade(g: Grid, worst: pd.Series, poi_bus: int, history: list[Upgrade], ctg_by_cid: dict) -> Upgrade:
    """Choose and apply a mitigation for the governing violation (already screened as project-related)."""
    vt = worst["vtype"]
    if vt == "thermal":
        return strengthen_branch(g, g.branch_index(str(g.br_id[int(worst["row"])])), history)
    if vt == "diverged":
        c = ctg_by_cid.get(str(worst["cid"]))
        if c is not None and c.kind == "branch":
            return _parallel(g, c.idx)
        return add_switched_bank(g, poi_bus)
    bus = int(worst["bus"])
    if vt == "high_v":
        return add_switched_bank(g, bus, reactor=True)
    return add_switched_bank(g, bus)


def _parallel(g: Grid, k: int) -> Upgrade:
    """A non-convergent outage of branch k: add one more element in parallel so the outage leaves a path."""
    n = len(_corridor(g, k)) + 1
    f, t = sorted((int(g.br_f[k]), int(g.br_t[k])))
    key = f"{g.bus_name[f]} - {g.bus_name[t]}"
    g.add_parallel_branch(k, "new")
    what = "circuit" if g.br_kind[k] == "line" else "transformer"
    return Upgrade("new_circuit" if what == "circuit" else "new_xfmr", f"Add {what} {n} between {key}", key)


class LargeLoadStudy:
    def __init__(self, base: Grid, crit: Criteria, ref_p0: pd.DataFrame, ref_p1: pd.DataFrame, pf: float = 0.98,
                 step_mw: float = 100.0, max_mw: float = 3000.0, hops: int = 2, top_n: int = 40,
                 progress: bool = True, extra_steps: int = 2):
        self.base, self.crit = base, crit
        self.ref_p0, self.ref_p1 = ref_p0, ref_p1
        self.tanphi = float(np.tan(np.arccos(pf)))
        self.step, self.max_mw, self.hops, self.top_n = step_mw, max_mw, hops, top_n
        self.ref_cids = set(ref_p1.cid) if len(ref_p1) else set()
        self.progress = progress
        self.extra_steps = extra_steps
        self._dc = None

    def evaluate(self, g: Grid, lidx: int, poi_bus: int, mw: float) -> StepResult:
        """`g` holds the pre-project dispatch with the load at 0 MW; it is left unchanged."""
        saved = g.g_p.copy()
        g.ld_p[lidx], g.ld_q[lidx] = mw, mw * self.tanphi
        redispatch(g, mw)
        try:
            base = balance_slack(g)
            if not base.converged:
                v = attributable(pd.DataFrame([{"cid": "BASE", "label": "System intact (P0)", "vtype": "diverged",
                                                "element": "", "value": np.nan, "limit": np.nan}]),
                                 self.ref_p0, self.crit)
                v["dfax"], v["hops"], v["impact"] = np.nan, 0, True
                return StepResult(mw, False, False, 0, np.nan, np.nan, np.nan, v, attr_ok_old_rule=False)
            eng = ContingencyEngine(g, self.crit, base)
            scr = DCScreen(g, base, self.crit.monitor_kv, matrices=self._dc)
            dfax = project_dfax(scr, g, saved, poi_bus, mw, inject=False)
            s0, v0, _ = eng.run(None)
            ctgs = p1_contingencies(g)
            by_cid = {c.cid: c for c in ctgs}
            sel, dc = select_events(g, scr, ctgs, self.crit, poi_bus, self.hops, self.top_n, self.ref_cids)
            res, viol, _ = eng.run_many(sel)
            att = concat([attributable(pd.DataFrame(v0), self.ref_p0, self.crit),
                          attributable(viol, self.ref_p1, self.crit)])
            att = impact_filter(att, g, scr, dfax, poi_bus, self.crit, by_cid)
            counted = att[att.counts] if len(att) else att.assign(impact=pd.Series(dtype=bool))
            conv = res[res.converged]
            return StepResult(mw, not len(counted), not counted.impact.any(), len(sel),
                              float(max(conv.max_loading_pct.max(), s0["max_loading_pct"])),
                              float(min(conv.vmin.min(), s0["vmin"])), float(max(conv.vmax.max(), s0["vmax"])), att,
                              slack_pg_mw=s0.get("slack_pg_mw", np.nan), slack_pmax_mw=s0.get("slack_pmax_mw", np.nan),
                              max_event_slack_pg_mw=float(conv.slack_pg_mw.max()) if len(conv) else np.nan,
                              flag_cap_bound=bool(dc.attrs.get("flag_cap_bound", False)),
                              attr_ok_old_rule=not counted.impact_old_rule.astype(bool).any() if len(counted) else True)
        finally:
            g.ld_p[lidx], g.ld_q[lidx] = 0.0, 0.0
            g.g_p = saved

    def search(self, g: Grid, lidx: int, poi_bus: int, rnd: int, curve: list, filtered: list):
        """Step up from the first step. Each limit is the highest step below the first failing step.
        After the first attributable failure, `extra_steps` more steps are run to check whether
        pass/fail is monotonic in MW. Returns (strict limit, attributable limit, first strict-failing
        step, first attributable-failing step, monotonic)."""
        self._dc = dc_matrices(g, solve_robust(g).ref)
        strict = attr = 0.0
        strict_fail = attr_fail = None
        monotonic = True
        mw = self.step
        after = 0
        while mw <= self.max_mw + 1e-9:
            r = self.evaluate(g, lidx, poi_bus, mw)
            v = r.violations
            cnt = v[v.counts] if len(v) else v
            flags = int(v.review_flag.sum()) if len(v) and "review_flag" in v else 0
            curve.append({"round": rnd, "mw": mw, "strict_ok": r.strict_ok, "attr_ok": r.attr_ok,
                          "attr_ok_old_rule": r.attr_ok_old_rule,
                          "after_first_failure": attr_fail is not None,
                          "max_loading_pct": r.max_loading_pct, "vmin_pu": r.vmin_pu, "vmax_pu": r.vmax_pu,
                          "events_run": r.events_run, "n_new": int(len(cnt)),
                          "n_new_project_related": int(cnt.impact.sum()) if len(cnt) else 0,
                          "n_review_flags": flags, "slack_pg_mw": r.slack_pg_mw, "slack_pmax_mw": r.slack_pmax_mw,
                          "max_event_slack_pg_mw": r.max_event_slack_pg_mw, "flag_cap_bound": r.flag_cap_bound})
            if len(cnt) and attr_fail is None:
                aside = cnt[~cnt.impact.astype(bool)]
                filtered.extend(aside.assign(round=rnd, mw=mw).to_dict("records"))
            if self.progress:
                print(f"    round {rnd} {mw:6.0f} MW strict={r.strict_ok} attributable={r.attr_ok} "
                      f"events={r.events_run} new={len(cnt)}", flush=True)
            if attr_fail is not None:
                if r.attr_ok:
                    monotonic = False
                after += 1
                if after >= self.extra_steps:
                    break
                mw += self.step
                continue
            if strict_fail is None:
                if r.strict_ok:
                    strict = mw
                else:
                    strict_fail = r
            elif r.strict_ok:
                monotonic = False
            if not r.attr_ok:
                attr_fail = r
                if self.extra_steps <= 0:
                    break
            else:
                attr = mw
            mw += self.step
        return strict, attr, strict_fail, attr_fail, monotonic

    def run_poi(self, poi: dict, rounds: int = 3) -> dict:
        g = self.base.copy()
        bus = int(poi["bus"])
        lidx = g.add_load(bus, 0.0, 0.0, f"DATA CENTER {poi['key']}")
        history: list[Upgrade] = []
        stages, curve, filtered = [], [], []
        for rnd in range(rounds + 1):
            strict, attr, sfail, afail, mono = self.search(g, lidx, bus, rnd, curve, filtered)
            stage = {"round": rnd, "upgrades": [u.description for u in history], "strict_mw": strict,
                     "attributable_mw": attr, "monotonic": mono, **_old_rule_limit(curve, rnd)}
            if sfail is not None:
                v = sfail.violations[sfail.violations.counts]
                w = worst_violation(v)
                stage.update(strict_limit_step_mw=sfail.mw, strict_type=w["vtype"], strict_element=w["element"],
                             strict_event=w["label"], strict_value=_num(w["value"]),
                             strict_ref_value=_num(w["ref_value"]), strict_project_related=bool(w["impact"]),
                             strict_n_new=int(len(v)))
            if afail is not None:
                v = afail.violations[afail.violations.counts & afail.violations.impact]
                w = worst_violation(v)
                stage.update(attr_limit_step_mw=afail.mw, attr_type=w["vtype"], attr_element=w["element"],
                             attr_event=w["label"], attr_value=_num(w["value"]), attr_ref_value=_num(w["ref_value"]),
                             attr_dfax=_num(w["dfax"]), attr_n=int(len(v)))
            stages.append(stage)
            if afail is None or rnd == rounds:
                break
            by_cid = {c.cid: c for c in p1_contingencies(g)}
            up = apply_upgrade(g, w, bus, history, by_cid)
            history.append(up)
            stage["next_upgrade"] = up.description
            if self.progress:
                print(f"  upgrade: {up.description}", flush=True)
        return {"poi": poi, "stages": stages, "curve": curve, "filtered": filtered,
                "upgrades": [{"kind": u.kind, "description": u.description} for u in history]}


def _old_rule_limit(curve: list, rnd: int) -> dict:
    """Attributable limit under the earlier impact rule (voltage: within the hop radius only; collapse: outaged
    element within the radius or DFAX >= threshold), from the steps run in this round. Comparison only."""
    rows = [c for c in curve if c["round"] == rnd]
    bad = [c["mw"] for c in rows if not c.get("attr_ok_old_rule", True)]
    first = min(bad) if bad else None
    ok = [c["mw"] for c in rows if c.get("attr_ok_old_rule", True) and (first is None or c["mw"] < first)]
    return {"attributable_mw_old_rule": max(ok) if ok else 0.0, "old_rule_failed_in_run": first is not None}


def _num(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) or pd.isna(x) else float(x)


def best_stage(stages: list[dict], key: str = "strict_mw") -> dict:
    """Highest limit, reached with the fewest upgrades (later upgrades may not help)."""
    top = max(s[key] for s in stages)
    return next(s for s in stages if s[key] == top)
