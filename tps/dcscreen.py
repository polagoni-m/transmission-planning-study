"""Linear (DC) contingency screening with PTDF / LODF.

Post-contingency MW flows are estimated from the solved AC base case:
    branch outage k :  F' = F + LODF[:, k] * F[k]
    generator trip  :  F' = F + PTDF @ dP_inj     (dP_inj = lost unit + participation redispatch)
MVA loading is approximated with the branch's base-case Mvar held constant. The screen is
used to rank events; the AC engine (contingency.py) is the reference.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandapower.pypower.idx_bus import BUS_TYPE, REF
from pandapower.pypower.makeLODF import makeLODF
from pandapower.pypower.makePTDF import makePTDF

from .dispatch import redispatch
from .network import branch_flows


class DCScreen:
    def __init__(self, net, br: pd.DataFrame, base_flows: pd.DataFrame | None = None):
        """`net` must be solved (AC) in its pre-contingency state."""
        self.net, self.br = net, br
        ppc = net._ppc
        lk = net._pd2ppc_lookups["branch"]
        rows = np.empty(len(br), dtype=int)
        for et in ("line", "trafo", "impedance"):
            sel = (br.etype == et).to_numpy()
            if sel.any():
                start = lk[et][0]
                rows[sel] = start + br.loc[sel, "eidx"].to_numpy()  # elements are indexed 0..n-1
        self.ppc_rows = rows
        slack = int(np.flatnonzero(ppc["bus"][:, BUS_TYPE] == REF)[0])
        ptdf = makePTDF(ppc["baseMVA"], ppc["bus"], ppc["branch"], slack=slack)
        self.ptdf = ptdf[rows, :]                                   # br order x ppc bus
        with np.errstate(divide="ignore", invalid="ignore"):
            lodf = makeLODF(ppc["branch"], ptdf)
        self.lodf = lodf[np.ix_(rows, rows)]                        # br order x br order
        from pandapower.pypower.idx_brch import F_BUS, T_BUS
        fb = ppc["branch"][rows, F_BUS].real.astype(int)
        tb = ppc["branch"][rows, T_BUS].real.astype(int)
        h = self.ptdf[np.arange(len(rows)), fb] - self.ptdf[np.arange(len(rows)), tb]
        self.islanding = np.abs(1.0 - h) < 1e-5                     # outage splits the network
        self.bus_lookup = net._pd2ppc_lookups["bus"]
        f = base_flows if base_flows is not None else branch_flows(net, br)
        self.F = f.p_from.to_numpy(float)
        self.Q = np.maximum(np.abs(f.q_from.to_numpy(float)), np.abs(f.q_to.to_numpy(float)))
        self.rate = br.rate_a_mva.to_numpy(float)
        self.mon = (br.monitored & br.in_service).to_numpy(bool)

    # ---- post-contingency MW flow vectors ----
    def branch_outage_flows(self, k: int) -> np.ndarray | None:
        col = self.lodf[:, k]
        if self.islanding[k] or not np.all(np.isfinite(col)):
            return None  # island-forming outage: LODF undefined
        post = self.F + col * self.F[k]
        post[k] = 0.0
        return post

    def gen_outage_flows(self, gi: int) -> np.ndarray:
        net = self.net
        p0 = net.gen.p_mw.to_numpy(float).copy()
        lost = float(net.gen.at[gi, "p_mw"])
        net.gen.at[gi, "in_service"] = False
        redispatch(net, lost)
        dp = net.gen.p_mw.to_numpy(float) - p0
        dp[net.gen.index.get_loc(gi)] = -lost
        net.gen["p_mw"] = p0
        net.gen.at[gi, "in_service"] = True
        inj = np.zeros(self.ptdf.shape[1])
        np.add.at(inj, self.bus_lookup[net.gen.bus.to_numpy(int)], dp)
        return self.F + self.ptdf @ inj

    def loading_pct(self, post_mw: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(self.rate > 0, 100.0 * np.hypot(post_mw, self.Q) / self.rate, 0.0)

    def screen(self, ctgs, limit_pct: float, flag_pct: float) -> pd.DataFrame:
        out = []
        for c in ctgs:
            post = self.branch_outage_flows(c.idx) if c.kind == "branch" else self.gen_outage_flows(c.idx)
            if post is None:
                out.append({"cid": c.cid, "dc_island": True, "dc_max_loading_pct": np.nan,
                            "dc_worst_row": -1, "dc_n_over": 0})
                continue
            ld = self.loading_pct(post)
            mask = self.mon.copy()
            if c.kind == "branch":
                mask[c.idx] = False
            ldm = np.where(mask, ld, -np.inf)
            w = int(np.argmax(ldm))
            out.append({"cid": c.cid, "dc_island": False, "dc_max_loading_pct": float(ldm[w]),
                        "dc_worst_row": w, "dc_n_over": int((ldm > limit_pct).sum())})
        df = pd.DataFrame(out)
        df["dc_flag"] = df.dc_max_loading_pct >= limit_pct * flag_pct / 100.0
        df["dc_rank"] = df.dc_max_loading_pct.rank(ascending=False, method="first", na_option="bottom").astype(int)
        return df


def agreement(dc: pd.DataFrame, ac: pd.DataFrame, screen: DCScreen, ctgs, ac_flows: dict,
              limit_pct: float, top_ns=(50, 100, 200, 400)) -> dict:
    """Compare DC screening with full AC N-1 results."""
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
        "recall_dc_over_limit": (len(ac_bad & dc_bad) / len(ac_bad)) if ac_bad else 1.0,
        "recall_dc_flagged": (len(ac_bad & dc_flag) / len(ac_bad)) if ac_bad else 1.0,
        "max_loading_pearson_r": float(np.corrcoef(m.dc_max_loading_pct, m.max_loading_pct)[0, 1]),
        "max_loading_mae_pp": float(np.mean(np.abs(m.dc_max_loading_pct - m.max_loading_pct))),
    }
    ranked = m.sort_values("dc_rank")
    stats["recall_top_n"] = {int(n): (len(ac_bad & set(ranked.cid.head(n))) / len(ac_bad) if ac_bad else 1.0)
                             for n in top_ns}
    # branch-level MW flow comparison over monitored, in-service branches
    by_cid = {c.cid: c for c in ctgs}
    errs, ac_all, dc_all = [], [], []
    for cid in m.cid:
        if cid not in ac_flows:
            continue
        c = by_cid[cid]
        post = screen.branch_outage_flows(c.idx) if c.kind == "branch" else screen.gen_outage_flows(c.idx)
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


def select_events(net, br, ctgs, crit, base_flows, local_bus: int | None = None, hops: int = 2,
                  top_n: int = 40, extra_cids=(), max_flagged: int = 150) -> tuple[list, pd.DataFrame]:
    """Screened AC event list: DC-flagged + DC top-N + branch outages near the POI + extras."""
    from .network import neighbourhood

    scr = DCScreen(net, br, base_flows)
    dc = scr.screen(ctgs, crit.n1_limit_pct_of_rate_a, crit.dc_flag_pct)
    ranked = dc.sort_values("dc_rank")
    flagged = ranked[ranked.dc_flag].cid.head(max_flagged)   # bounded when a P0 change lifts every event
    keep = set(flagged) | set(ranked.cid.head(top_n)) | set(extra_cids)
    if local_bus is not None:
        rows = neighbourhood(br[br.in_service], local_bus, hops)
        local = {f"{br.at[r, 'etype'][0].upper()}{int(br.at[r, 'eidx'])}" for r in rows}
        keep |= local
    return [c for c in ctgs if c.cid in keep], dc


def project_dfax(scr: DCScreen, net, poi_bus: int, inject: bool) -> np.ndarray:
    """Per-MW flow change on every branch for a project at `poi_bus` (+1 MW injection if `inject`,
    else +1 MW load), balanced by the participation-factor redispatch of the other units."""
    p0 = net.gen.p_mw.to_numpy(float).copy()
    step = 100.0
    redispatch(net, -step if inject else step)
    dp = net.gen.p_mw.to_numpy(float) - p0
    net.gen["p_mw"] = p0
    inj = np.zeros(scr.ptdf.shape[1])
    np.add.at(inj, scr.bus_lookup[net.gen.bus.to_numpy(int)], dp)
    inj[scr.bus_lookup[poi_bus]] += step if inject else -step
    return (scr.ptdf @ inj) / step


def bus_hops(br: pd.DataFrame, poi_bus: int, cutoff: int) -> dict:
    import networkx as nx

    g = nx.Graph()
    live = br[br.in_service]
    g.add_edges_from(zip(live.from_bus.astype(int), live.to_bus.astype(int)))
    return nx.single_source_shortest_path_length(g, poi_bus, cutoff=cutoff)


def impact_filter(att: pd.DataFrame, dfax: np.ndarray, hops: dict, crit) -> pd.DataFrame:
    """Keep violations the project materially affects (see Criteria.min_dfax / voltage_hops)."""
    if att is None or not len(att):
        return att
    keep = []
    for _, r in att.iterrows():
        if r["vtype"] == "thermal":
            keep.append(abs(dfax[int(r["row"])]) >= crit.min_dfax)
        elif r["vtype"] in ("low_v", "high_v"):
            keep.append(int(r["bus"]) in hops)
        else:
            keep.append(True)
    return att[np.array(keep, dtype=bool)].reset_index(drop=True)
