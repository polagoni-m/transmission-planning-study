"""Branch loadings, limit checks, totals and topology helpers shared by all study stages."""
from __future__ import annotations

from collections import deque

import numpy as np
import pandas as pd

from .grid import Grid
from .powerflow import PFResult


def loading_pct(g: Grid, r: PFResult) -> np.ndarray:
    """MVA loading, max(|S_from|, |S_to|), in % of Rate A (0 for unrated branches)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(g.br_rate_a > 0, 100.0 * r.smax / g.br_rate_a, 0.0)


def monitored_branches(g: Grid, monitor_kv: float) -> np.ndarray:
    return (np.minimum(g.kv[g.br_f], g.kv[g.br_t]) >= monitor_kv) & (g.br_rate_a > 0)


def monitored_buses(g: Grid, r: PFResult, monitor_kv: float) -> np.ndarray:
    return (g.kv >= monitor_kv) & r.live


def radial_buses(g: Grid) -> np.ndarray:
    """Buses connected to the rest of the network through a single neighbour."""
    on = g.br_on
    nbrs: list[set] = [set() for _ in range(g.nb)]
    for f, t in zip(g.br_f[on], g.br_t[on]):
        nbrs[f].add(t)
        nbrs[t].add(f)
    return np.array([len(s) <= 1 for s in nbrs])


def thermal_violations(g: Grid, r: PFResult, limit_pct: float, monitor_kv: float) -> pd.DataFrame:
    ld = loading_pct(g, r)
    mask = monitored_branches(g, monitor_kv) & g.br_on & (ld > limit_pct + 1e-9)
    idx = np.flatnonzero(mask)
    return pd.DataFrame({"row": idx, "element": g.br_name[idx].astype(str), "br_id": g.br_id[idx].astype(str),
                         "value": ld[idx], "limit": limit_pct, "mva": r.smax[idx]})


def voltage_violations(g: Grid, r: PFResult, vmin: float, vmax: float, monitor_kv: float) -> pd.DataFrame:
    vm = r.vm
    mon = monitored_buses(g, r, monitor_kv)
    bad = np.flatnonzero(mon & ((vm < vmin - 1e-9) | (vm > vmax + 1e-9)))
    low = vm[bad] < vmin
    return pd.DataFrame({"bus": bad, "element": [f"{g.bus_name[b]} ({g.kv[b]:.0f} kV)" for b in bad],
                         "vtype": np.where(low, "low_v", "high_v"), "value": vm[bad],
                         "limit": np.where(low, vmin, vmax)})


def deviation_violations(g: Grid, r: PFResult, v_pre: np.ndarray, max_dev: float, monitor_kv: float,
                         load_bus: np.ndarray, radial: np.ndarray) -> pd.DataFrame:
    """Post-contingency voltage deviation |V_post - V_pre| / V_pre above `max_dev` at energised,
    non-radial, load-serving buses at or above monitor_kv."""
    vm = r.vm
    with np.errstate(divide="ignore", invalid="ignore"):
        dev = np.where(v_pre > 0, np.abs(vm - v_pre) / v_pre, 0.0)
    mon = monitored_buses(g, r, monitor_kv) & load_bus & ~radial
    bad = np.flatnonzero(mon & (dev > max_dev + 1e-9))
    return pd.DataFrame({"bus": bad, "element": [f"{g.bus_name[b]} ({g.kv[b]:.0f} kV)" for b in bad],
                         "vtype": "dev_v", "value": dev[bad], "limit": max_dev})


def system_totals(g: Grid, r: PFResult) -> dict:
    ld_p, ld_q = g.bus_load()
    live = r.live
    load_p = float(ld_p[live].sum())
    gen_p = float(r.pg.sum())
    vm2 = r.vm ** 2
    sh_on = r.sh_on
    shunt_p = float((g.sh_mw[sh_on] * vm2[g.sh_bus[sh_on]]).sum()) if sh_on.any() else 0.0
    loss = r.losses_mw()
    return {"load_mw": load_p, "load_mvar": float(ld_q[live].sum()), "gen_mw": gen_p, "gen_mvar": float(r.qg.sum()),
            "shunt_mw": shunt_p, "losses_mw": loss, "mismatch_mw": gen_p - load_p - shunt_p - loss}


def adjacency(g: Grid) -> list[list[tuple[int, int]]]:
    adj: list[list[tuple[int, int]]] = [[] for _ in range(g.nb)]
    for k in np.flatnonzero(g.br_on):
        f, t = int(g.br_f[k]), int(g.br_t[k])
        adj[f].append((t, k))
        adj[t].append((f, k))
    return adj


def bus_hops(g: Grid, start: int, cutoff: int) -> dict[int, int]:
    """Bus -> number of branches from `start` (in-service topology), up to `cutoff`."""
    adj = adjacency(g)
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        if dist[u] >= cutoff:
            continue
        for v, _ in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def branches_near(g: Grid, start: int, hops: int) -> set[int]:
    """In-service branch rows with at least one end within `hops - 1` buses of `start`."""
    near = bus_hops(g, start, hops)
    return {int(k) for k in np.flatnonzero(g.br_on)
            if near.get(int(g.br_f[k]), hops + 1) < hops or near.get(int(g.br_t[k]), hops + 1) < hops}
