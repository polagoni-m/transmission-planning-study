"""Linear (DC) contingency screening with PTDF / LODF, and project distribution factors.

DC model: branch susceptance 1 / (x * tap), angles referenced to the slack bus.
    PTDF[l, n]  MW change on branch l per MW injected at bus n (withdrawn at the slack)
    LODF[l, k]  share of branch k's pre-outage flow that moves onto branch l when k opens
Post-contingency MW flows are estimated from the solved AC base case:
    branch outage k :  F' = F + LODF[:, k] * F[k]
    generator trip  :  F' = F + PTDF @ dP      (dP = lost unit + participation redispatch)
    shunt trip      :  F' = F                  (no MW effect in the DC model)
MVA loading is approximated with the branch's base-case Mvar held constant. The screen ranks
events; the AC engine (contingency.py) is the reference.

Project distribution factor (DFAX) of a project at a POI on branch l: (DC flow on l with the
project - DC flow without it) / project MW, using the actual redispatch of the other units.
After the outage of branch k it becomes DFAX'[l] = DFAX[l] + LODF[l, k] * DFAX[k].
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp

from .dispatch import redispatch
from .grid import Grid
from .network import bus_hops, monitored_branches
from .powerflow import PFResult


def dc_matrices(g: Grid, ref: int) -> tuple[np.ndarray, np.ndarray]:
    """PTDF (nl x nb) and LODF (nl x nl) for the in-service topology."""
    nl, nb = g.nl, g.nb
    on = g.br_on
    b = np.where(on, 1.0 / (g.br_x * np.where(g.br_tap == 0, 1.0, g.br_tap)), 0.0)
    i = np.arange(nl)
    cft = sp.csr_matrix((np.r_[np.ones(nl), -np.ones(nl)], (np.r_[i, i], np.r_[g.br_f, g.br_t])), shape=(nl, nb))
    bf = sp.diags(b) @ cft
    bbus = (cft.T @ bf).tocsc()
    keep = np.flatnonzero(np.arange(nb) != ref)
    binv = np.linalg.inv(bbus[keep][:, keep].toarray())
    ptdf = np.zeros((nl, nb))
    ptdf[:, keep] = np.asarray(bf[:, keep] @ binv)
    h = ptdf[:, g.br_f] - ptdf[:, g.br_t]   # nl x nl: flow on l per MW transferred f_k -> t_k
    den = 1.0 - np.diag(h)
    with np.errstate(divide="ignore", invalid="ignore"):
        lodf = h / den[None, :]
    np.fill_diagonal(lodf, -1.0)
    lodf[:, ~on] = 0.0
    island = np.abs(den) < 1e-6
    lodf[:, island] = np.nan
    return ptdf, lodf


class DCScreen:
    def __init__(self, g: Grid, base: PFResult, monitor_kv: float = 100.0, matrices=None,
                 flows_mw: np.ndarray | None = None):
        self.g = g
        self.ref = base.ref
        self.ptdf, self.lodf = matrices if matrices is not None else dc_matrices(g, base.ref)
        self.islanding = ~np.all(np.isfinite(self.lodf), axis=0) & g.br_on
        self.F = base.sf.real.copy() if flows_mw is None else np.asarray(flows_mw, float).copy()
        self.Q = np.maximum(np.abs(base.sf.imag), np.abs(base.st.imag))
        self.rate = g.br_rate_a.copy()
        self.mon = monitored_branches(g, monitor_kv) & g.br_on

    # ---- post-contingency MW flow vectors ----
    def branch_outage_flows(self, k: int) -> np.ndarray | None:
        if self.islanding[k]:
            return None
        post = self.F + self.lodf[:, k] * self.F[k]
        post[k] = 0.0
        return post

    def gen_outage_flows(self, gi: int) -> np.ndarray:
        g = self.g
        p0 = g.g_p.copy()
        on0 = g.g_on.copy()
        lost = float(g.g_p[gi])
        g.g_on[gi] = False
        redispatch(g, lost)
        dp = g.g_p - p0
        dp[gi] = -lost
        g.g_p, g.g_on = p0, on0
        inj = np.bincount(g.g_bus, dp, g.nb)
        return self.F + self.ptdf @ inj

    def event_flows(self, c) -> np.ndarray | None:
        if c.kind == "branch":
            return self.branch_outage_flows(c.idx)
        if c.kind == "gen":
            return self.gen_outage_flows(c.idx)
        return self.F.copy()

    def loading_pct(self, post_mw: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(self.rate > 0, 100.0 * np.hypot(post_mw, self.Q) / self.rate, 0.0)

    def screen(self, ctgs, limit_pct: float, flag_pct: float) -> pd.DataFrame:
        out = []
        for c in ctgs:
            post = self.event_flows(c)
            if post is None:
                out.append({"cid": c.cid, "dc_island": True, "dc_max_loading_pct": np.nan, "dc_worst_row": -1,
                            "dc_n_over": 0})
                continue
            ld = self.loading_pct(post)
            mask = self.mon.copy()
            if c.kind == "branch":
                mask[c.idx] = False
            ldm = np.where(mask, ld, -np.inf)
            w = int(np.argmax(ldm))
            out.append({"cid": c.cid, "dc_island": False, "dc_max_loading_pct": float(ldm[w]), "dc_worst_row": w,
                        "dc_n_over": int((ldm > limit_pct).sum())})
        df = pd.DataFrame(out)
        df["dc_flag"] = df.dc_max_loading_pct >= limit_pct * flag_pct / 100.0
        df["dc_rank"] = df.dc_max_loading_pct.rank(ascending=False, method="first", na_option="bottom").astype(int)
        return df


def agreement(dc: pd.DataFrame, ac: pd.DataFrame, screen: DCScreen, ctgs, ac_flows: dict, limit_pct: float,
              top_ns=(50, 100, 200, 400)) -> dict:
    """Compare the DC screen with full AC N-1 results (converged, non-islanding events)."""
    m = ac.merge(dc, on="cid")
    m = m[m.converged & ~m.dc_island & (m.status == "ok")]
    ac_bad = set(m.cid[m.n_thermal > 0])
    dc_bad = set(m.cid[m.dc_max_loading_pct > limit_pct])
    dc_flag = set(m.cid[m.dc_flag])
    stats = {
        "events_compared": int(len(m)),
        "ac_thermal_events": len(ac_bad),
        "dc_over_limit_events": len(dc_bad),
        "dc_flagged_events": len(dc_flag),
        "both_over_limit": len(ac_bad & dc_bad),
        "recall_dc_over_limit": (len(ac_bad & dc_bad) / len(ac_bad)) if ac_bad else None,
        "recall_dc_flagged": (len(ac_bad & dc_flag) / len(ac_bad)) if ac_bad else None,
        "max_loading_pearson_r": float(np.corrcoef(m.dc_max_loading_pct, m.max_loading_pct)[0, 1]),
        "max_loading_mae_pp": float(np.mean(np.abs(m.dc_max_loading_pct - m.max_loading_pct))),
    }
    # how many of the AC-worst events the DC ranking puts in its top N
    ranked = m.sort_values("dc_rank")
    ac_top = set(m.sort_values("max_loading_pct", ascending=False).cid.head(20))
    stats["ac_top20_in_dc_top_n"] = {int(n): len(ac_top & set(ranked.cid.head(n))) for n in top_ns}
    by_cid = {c.cid: c for c in ctgs}
    errs, ac_all, dc_all = [], [], []
    for cid in m.cid:
        if cid not in ac_flows:
            continue
        c = by_cid[cid]
        post = screen.event_flows(c)
        mask = screen.mon.copy()
        if c.kind == "branch":
            mask[c.idx] = False
        a = ac_flows[cid][mask].astype(float)
        d = post[mask]
        errs.append(np.abs(a - d))
        ac_all.append(a)
        dc_all.append(d)
    if errs:
        e = np.concatenate(errs)
        a = np.concatenate(ac_all)
        d = np.concatenate(dc_all)
        stats["flow_points"] = int(e.size)
        stats["flow_mae_mw"] = float(e.mean())
        stats["flow_p95_abs_err_mw"] = float(np.percentile(e, 95))
        stats["flow_r2"] = float(1 - np.sum((a - d) ** 2) / np.sum((a - a.mean()) ** 2))
    return stats


def dc_flows(g: Grid, ref: int | None = None) -> np.ndarray:
    """DC power-flow MW flows (from end) for the current dispatch; the slack absorbs the balance."""
    from .powerflow import dc_angles, slack_and_live

    r0, live = slack_and_live(g)
    ref = r0 if ref is None else ref
    th = dc_angles(g, ref, live)
    b = np.where(g.br_on, 1.0 / (g.br_x * np.where(g.br_tap == 0, 1.0, g.br_tap)), 0.0)
    return b * (th[g.br_f] - th[g.br_t]) * g.base_mva


def select_events(g: Grid, scr: DCScreen, ctgs, crit, local_bus: int | None = None, hops: int = 2,
                  top_n: int = 40, extra_cids=(), max_flagged: int = 150) -> tuple[list, pd.DataFrame]:
    """Screened AC event list: DC-flagged + DC top-N + every outage within `hops` buses of the POI
    (branches, units, shunts) + extras (e.g. events that violated before the project)."""
    dc = scr.screen(ctgs, crit.n1_limit_pct_of_rate_a, crit.dc_flag_pct)
    ranked = dc.sort_values("dc_rank")
    n_flag = int(ranked.dc_flag.sum())
    dc.attrs["flagged"] = n_flag
    dc.attrs["flag_cap_bound"] = n_flag > max_flagged
    if n_flag > max_flagged:
        print(f"    note: {n_flag} DC-flagged events, AC run on the top {max_flagged} of them", flush=True)
    keep = set(ranked[ranked.dc_flag].cid.head(max_flagged)) | set(ranked.cid.head(top_n)) | set(extra_cids)
    if local_bus is not None:
        near = bus_hops(g, local_bus, hops)
        for c in ctgs:
            if c.kind == "branch":
                if near.get(int(g.br_f[c.idx]), hops + 1) < hops or near.get(int(g.br_t[c.idx]), hops + 1) < hops:
                    keep.add(c.cid)
            elif c.kind == "gen" and int(g.g_bus[c.idx]) in near:
                keep.add(c.cid)
            elif c.kind == "shunt" and int(g.sh_bus[c.idx]) in near:
                keep.add(c.cid)
    return [c for c in ctgs if c.cid in keep], dc


def project_dfax(scr: DCScreen, g: Grid, p_without: np.ndarray, poi_bus: int, mw: float, inject: bool) -> np.ndarray:
    """Pre-outage project distribution factor on every branch: (DC flow with the project - DC flow
    without it) / project MW. `g` holds the with-project dispatch, `p_without` the unit outputs
    before the project (same unit order; a unit added for the project is not in it). The flow
    difference comes from the actual redispatch, so units reaching Pmax are accounted for."""
    if abs(mw) < 1e-9:
        return np.zeros(g.nl)
    n = len(p_without)
    dp = np.where(g.g_on[:n], g.g_p[:n], 0.0) - np.asarray(p_without, float)
    inj = np.bincount(g.g_bus[:n], dp, g.nb)
    inj[poi_bus] += mw if inject else -mw
    return (scr.ptdf @ inj) / mw


def project_dfax_losses_at_loads(scr: DCScreen, g: Grid, p_without: np.ndarray, poi_bus: int, mw: float,
                                 inject: bool) -> tuple[np.ndarray, float]:
    """Comparison only. The redispatch difference in project_dfax includes the change in losses, so
    its injections do not sum to zero and the DC model takes the remainder at the slack bus. Here
    that remainder is withdrawn at the load buses in proportion to load instead. Returns the
    alternative factors and the remainder as a share of the project MW."""
    if abs(mw) < 1e-9:
        return np.zeros(g.nl), 0.0
    n = len(p_without)
    dp = np.where(g.g_on[:n], g.g_p[:n], 0.0) - np.asarray(p_without, float)
    inj = np.bincount(g.g_bus[:n], dp, g.nb)
    inj[poi_bus] += mw if inject else -mw
    net = float(inj.sum())
    ld_p, _ = g.bus_load()
    inj = inj - net * ld_p / ld_p.sum()
    return (scr.ptdf @ inj) / mw, net / abs(mw)


def impact_filter(att: pd.DataFrame, g: Grid, scr: DCScreen, dfax: np.ndarray, poi_bus: int, crit,
                  ctg_by_cid: dict, dfax_alt: np.ndarray | None = None) -> pd.DataFrame:
    """Add columns `dfax`, `hops` and `impact` (does the project materially affect the violation).

    * overload: the project's post-outage distribution factor on the overloaded branch is
      >= min_dfax;
    * voltage violation or deviation flag: the bus is within `voltage_hops` buses of the POI, or
      the event is a branch outage whose branch carries >= min_dfax of the project's output;
    * non-convergence that is new with the project: always counted, wherever it is.

    With `dfax_alt` (project_dfax_losses_at_loads) the same rule is also applied to the alternative
    factors, in column `impact_loss_alt`, for comparison only.
    """
    if att is None or not len(att):
        a = att.copy() if att is not None else pd.DataFrame()
        for c in ("dfax", "hops", "impact", "impact_old_rule", "impact_loss_alt"):
            a[c] = pd.Series(dtype=bool if c.startswith("impact") else float)
        return a
    near = bus_hops(g, poi_bus, crit.voltage_hops)

    def outaged(c):
        if c is None:
            return 0, np.nan
        if c.kind == "branch":
            k = c.idx
            return min(near.get(int(g.br_f[k]), 99), near.get(int(g.br_t[k]), 99)), float(dfax[k])
        b = int(g.g_bus[c.idx]) if c.kind == "gen" else int(g.sh_bus[c.idx])
        return near.get(b, 99), np.nan

    dfx, hp, imp, old = [], [], [], []   # old: the earlier rule, kept for comparison only
    for r in att.itertuples():
        c = ctg_by_cid.get(r.cid)
        if r.vtype == "thermal":
            row = int(r.row)
            f = dfax[row]
            if c is not None and c.kind == "branch" and not scr.islanding[c.idx]:
                f = dfax[row] + scr.lodf[row, c.idx] * dfax[c.idx]
            dfx.append(float(f))
            hp.append(min(near.get(int(g.br_f[row]), 99), near.get(int(g.br_t[row]), 99)))
            imp.append(abs(f) >= crit.min_dfax)
            old.append(imp[-1])
        elif r.vtype in ("low_v", "high_v", "dev_v"):
            h = near.get(int(r.bus), 99)
            _, f = outaged(c)
            dfx.append(f)
            hp.append(h)
            imp.append(h <= crit.voltage_hops or (np.isfinite(f) and abs(f) >= crit.min_dfax))
            old.append(h <= crit.voltage_hops)
        else:   # diverged
            h, f = outaged(c)
            dfx.append(f)
            hp.append(h)
            imp.append(True)
            old.append(h <= crit.voltage_hops or (np.isfinite(f) and abs(f) >= crit.min_dfax))
    out = att.copy()
    out["dfax"] = dfx
    out["hops"] = hp
    out["impact"] = imp
    out["impact_old_rule"] = old
    out["impact_loss_alt"] = imp if dfax_alt is None else _impact_only(att, g, scr, dfax_alt, near, crit, ctg_by_cid)
    return out


def _impact_only(att, g, scr, dfax, near, crit, ctg_by_cid) -> list:
    """The impact rule of impact_filter for another set of factors (comparison column)."""
    imp = []
    for r in att.itertuples():
        c = ctg_by_cid.get(r.cid)
        if r.vtype == "thermal":
            row = int(r.row)
            f = dfax[row]
            if c is not None and c.kind == "branch" and not scr.islanding[c.idx]:
                f = dfax[row] + scr.lodf[row, c.idx] * dfax[c.idx]
            imp.append(abs(f) >= crit.min_dfax)
        elif r.vtype in ("low_v", "high_v", "dev_v"):
            f = float(dfax[c.idx]) if c is not None and c.kind == "branch" else np.nan
            imp.append(near.get(int(r.bus), 99) <= crit.voltage_hops or (np.isfinite(f) and abs(f) >= crit.min_dfax))
        else:
            imp.append(True)
    return imp
