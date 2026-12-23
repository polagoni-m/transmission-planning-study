"""Branch table, flows, loadings and limit checks shared by all study stages."""
from __future__ import annotations

import numpy as np
import pandas as pd

BRANCH_TYPES = ("line", "trafo", "impedance")
_RES_COLS = {
    "line": ("p_from_mw", "q_from_mvar", "p_to_mw", "q_to_mvar"),
    "trafo": ("p_hv_mw", "q_hv_mvar", "p_lv_mw", "q_lv_mvar"),
    "impedance": ("p_from_mw", "q_from_mvar", "p_to_mw", "q_to_mvar"),
}
_ENDS = {"line": ("from_bus", "to_bus"), "trafo": ("hv_bus", "lv_bus"), "impedance": ("from_bus", "to_bus")}


def branch_table(net, monitor_kv: float = 100.0) -> pd.DataFrame:
    """One row per branch element (lines, then transformers, then impedances).

    The row order matches pandapower's internal ppc branch order, which the DC
    (PTDF/LODF) screening relies on. ``kind`` is 'line' or 'xfmr' (trafo or
    impedance elements, which the MATPOWER converter uses for tap-changing branches).
    """
    rows = []
    vn = net.bus.vn_kv
    names = net.bus.name.astype(str)
    for et in BRANCH_TYPES:
        tab = net[et]
        if not len(tab):
            continue
        fb, tb = _ENDS[et]
        df = pd.DataFrame({
            "etype": et,
            "eidx": tab.index.astype(int),
            "from_bus": tab[fb].astype(int).values,
            "to_bus": tab[tb].astype(int).values,
            "rate_a_mva": tab["rate_a_mva"].astype(float).values,
            "in_service": tab["in_service"].astype(bool).values,
        })
        df["kind"] = "line" if et == "line" else "xfmr"
        df["kv_from"] = vn.loc[df.from_bus].values
        df["kv_to"] = vn.loc[df.to_bus].values
        df["name"] = [f"{names.loc[a]} - {names.loc[b]} ({et[0].upper()}{i})"
                      for a, b, i in zip(df.from_bus, df.to_bus, df.eidx)]
        rows.append(df)
    br = pd.concat(rows, ignore_index=True)
    br["monitored"] = (br[["kv_from", "kv_to"]].min(axis=1) >= monitor_kv) & (br.rate_a_mva > 0)
    return br


def set_branch(net, br: pd.DataFrame, i: int, status: bool) -> None:
    net[br.at[i, "etype"]].at[br.at[i, "eidx"], "in_service"] = status


def branch_flows(net, br: pd.DataFrame) -> pd.DataFrame:
    """P, Q, S at both ends and MVA loading (% of Rate A) for every branch row."""
    out = []
    for et in BRANCH_TYPES:
        sel = br.etype == et
        if not sel.any():
            continue
        pc, qc, pt, qt = _RES_COLS[et]
        res = net[f"res_{et}"].loc[br.loc[sel, "eidx"]]
        out.append(pd.DataFrame({
            "p_from": res[pc].values, "q_from": res[qc].values,
            "p_to": res[pt].values, "q_to": res[qt].values,
        }, index=br.index[sel]))
    f = pd.concat(out).loc[br.index].fillna(0.0)
    s_from = np.hypot(f.p_from, f.q_from)
    s_to = np.hypot(f.p_to, f.q_to)
    f["s_mva"] = np.maximum(s_from, s_to)
    with np.errstate(divide="ignore", invalid="ignore"):
        f["loading_pct"] = np.where(br.rate_a_mva > 0, 100.0 * f.s_mva / br.rate_a_mva, 0.0)
    return f


def monitored_buses(net, monitor_kv: float = 100.0) -> np.ndarray:
    return net.bus.index[(net.bus.vn_kv >= monitor_kv) & net.bus.in_service].to_numpy()


def thermal_violations(br, flows, limit_pct_of_rate_a: float, out_of_service=()) -> pd.DataFrame:
    """Monitored, in-service branches loaded above the limit (expressed in % of Rate A)."""
    mask = br.monitored & br.in_service & (flows.loading_pct > limit_pct_of_rate_a + 1e-9)
    if len(out_of_service):
        mask &= ~br.index.isin(list(out_of_service))
    v = br.loc[mask, ["name", "etype", "eidx", "kv_from", "kv_to", "rate_a_mva"]].copy()
    v["loading_pct_rate_a"] = flows.loc[mask, "loading_pct"].values
    v["mva"] = flows.loc[mask, "s_mva"].values
    return v


def voltage_violations(net, vmin: float, vmax: float, monitor_kv: float = 100.0) -> pd.DataFrame:
    vm = net.res_bus.vm_pu
    buses = monitored_buses(net, monitor_kv)
    v = vm.loc[buses]
    v = v[v.notna()]
    bad = v[(v < vmin - 1e-9) | (v > vmax + 1e-9)]
    return pd.DataFrame({"bus": bad.index.astype(int), "name": net.bus.name.loc[bad.index].astype(str).values,
                         "kv": net.bus.vn_kv.loc[bad.index].values, "vm_pu": bad.values,
                         "type": np.where(bad.values < vmin, "low", "high")})


def system_totals(net) -> dict:
    """Load, generation and losses from a solved net (MW / Mvar)."""
    load_p = float(net.res_load.p_mw.sum())
    load_q = float(net.res_load.q_mvar.sum())
    gen_p = float(net.res_gen.p_mw.sum() + net.res_ext_grid.p_mw.sum()
                  + (net.res_sgen.p_mw.sum() if len(net.sgen) else 0.0))
    shunt_p = float(net.res_shunt.p_mw.sum()) if len(net.shunt) else 0.0
    loss_p = 0.0
    for et in BRANCH_TYPES:
        if len(net[et]):
            loss_p += float(net[f"res_{et}"].pl_mw.sum())
    return {"load_mw": load_p, "load_mvar": load_q, "gen_mw": gen_p, "shunt_mw": shunt_p,
            "losses_mw": loss_p, "mismatch_mw": gen_p - load_p - shunt_p - loss_p}


def neighbourhood(br: pd.DataFrame, bus: int, hops: int) -> set[int]:
    """Branch rows within `hops` buses of `bus` (in-service topology)."""
    adj: dict[int, list[tuple[int, int]]] = {}
    for i, a, b in zip(br.index, br.from_bus, br.to_bus):
        adj.setdefault(a, []).append((b, i))
        adj.setdefault(b, []).append((a, i))
    frontier, seen, rows = {bus}, {bus}, set()
    for _ in range(hops):
        nxt = set()
        for u in frontier:
            for v, i in adj.get(u, []):
                rows.add(i)
                if v not in seen:
                    seen.add(v)
                    nxt.add(v)
        frontier = nxt
    return rows
