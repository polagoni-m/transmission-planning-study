"""AC contingency engine (TPL-001-style P0 / P1 events).

P1 events modelled: loss of one branch (line or transformer) and loss of one generator.
Each event is solved with a full AC Newton-Raphson power flow, warm-started from the
pre-contingency solution, with fall-back initialisations (DC, flat) before an event is
declared non-convergent. Outages that split the network (bridges) are handled explicitly:
the de-energised island is removed, its load is reported as consequential load loss, its
generation is replaced by participation-factor redispatch.
"""
from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np
import pandas as pd

from .case import solve, solve_robust
from .criteria import Criteria
from .dispatch import redispatch
from .network import branch_flows, set_branch, thermal_violations, voltage_violations


@dataclass(frozen=True)
class Contingency:
    cid: str
    kind: str      # "branch" | "gen"
    idx: int       # branch-table row or net.gen index
    label: str


def branch_cid(br: pd.DataFrame, row: int) -> str:
    """Stable event id (survives branch-table re-ordering when upgrades add elements)."""
    return f"{br.at[row, 'etype'][0].upper()}{int(br.at[row, 'eidx'])}"


def p1_contingencies(net, br: pd.DataFrame, gens: bool = True, min_gen_mw: float = 1.0) -> list[Contingency]:
    out = [Contingency(branch_cid(br, i), "branch", int(i), f"Open {br.at[i, 'name']}")
           for i in br.index[br.in_service]]
    if gens:
        g = net.gen
        for gi in g.index[g.in_service & (g.p_mw >= min_gen_mw)]:
            name = net.bus.name.at[g.at[gi, "bus"]]
            out.append(Contingency(f"G{gi}", "gen", int(gi), f"Trip gen {gi} at {name} ({g.at[gi, 'p_mw']:.0f} MW)"))
    return out


class ContingencyEngine:
    def __init__(self, net, br: pd.DataFrame, crit: Criteria):
        self.net, self.br, self.crit = net, br, crit
        solve_robust(net)
        self.base_res_bus = net.res_bus[["vm_pu", "va_degree"]].copy()
        self.base_gen_p = net.gen.p_mw.to_numpy(float).copy()
        self.base_flows = branch_flows(net, br)
        self.slack_buses = set(net.ext_grid.bus[net.ext_grid.in_service].astype(int))
        self._graph = self._build_graph()
        self.bridges = self._bridges()

    # ---------- topology ----------
    def _build_graph(self) -> nx.Graph:
        g = nx.Graph()
        g.add_nodes_from(self.net.bus.index[self.net.bus.in_service].astype(int))
        for i in self.br.index[self.br.in_service]:
            a, b = int(self.br.at[i, "from_bus"]), int(self.br.at[i, "to_bus"])
            if g.has_edge(a, b):
                g[a][b]["rows"].append(int(i))
            else:
                g.add_edge(a, b, rows=[int(i)])
        return g

    def _bridges(self) -> set[int]:
        rows = set()
        for a, b in nx.bridges(self._graph):
            r = self._graph[a][b]["rows"]
            if len(r) == 1:
                rows.add(r[0])
        return rows

    def island_buses(self, row: int) -> set[int]:
        """Buses disconnected from the slack if branch `row` opens (empty if none)."""
        if row not in self.bridges:
            return set()
        a, b = int(self.br.at[row, "from_bus"]), int(self.br.at[row, "to_bus"])
        g = self._graph
        data = g[a][b]
        g.remove_edge(a, b)
        try:
            ca = nx.node_connected_component(g, a)
            cb = nx.node_connected_component(g, b)
            comp = ca if len(ca) <= len(cb) else cb      # the smaller side is the island
        finally:
            g.add_edge(a, b, **data)
        return set(comp)

    # ---------- solving ----------
    def _solve(self) -> bool:
        net = self.net
        for init in ("results", "dc", "flat"):
            if init == "results":
                net.res_bus["vm_pu"] = self.base_res_bus.vm_pu.values
                net.res_bus["va_degree"] = self.base_res_bus.va_degree.values
            try:
                solve(net, init=init)
                if net.converged:
                    return True
            except Exception:  # pandapower raises LoadflowNotConverged and friends
                continue
        return False

    def _island_balance(self, buses: set[int]) -> tuple[float, float]:
        net = self.net
        ld = net.load[net.load.in_service & net.load.bus.isin(buses)].p_mw.sum()
        gp = net.gen[net.gen.in_service & net.gen.bus.isin(buses)].p_mw.sum()
        if len(net.sgen):
            gp += net.sgen[net.sgen.in_service & net.sgen.bus.isin(buses)].p_mw.sum()
        return float(ld), float(gp)

    def run(self, ctg: Contingency | None, keep_flows: bool = False) -> tuple[dict, list[dict], pd.DataFrame | None]:
        """Solve one event (None = P0 base). Returns (summary, violations, flows)."""
        net, br, c = self.net, self.br, self.crit
        n1 = ctg is not None
        island: set[int] = set()
        lost_load = lost_gen = 0.0
        out_rows: tuple[int, ...] = ()
        if ctg is not None and ctg.kind == "branch" and self.island_buses(ctg.idx) & self.slack_buses:
            # radial connection of the slack unit: equivalent to a slack-unit outage, not studied
            return ({"cid": ctg.cid, "kind": ctg.kind, "label": ctg.label, "category": "P1", "converged": True,
                     "island_buses": 0, "lost_load_mw": 0.0, "lost_gen_mw": 0.0, "status": "slack_radial",
                     "max_loading_pct": np.nan, "worst_branch": "", "vmin": np.nan, "vmax": np.nan,
                     "n_thermal": 0, "n_voltage": 0}, [], None)
        if ctg is not None and ctg.kind == "branch":
            island = self.island_buses(ctg.idx)
            if island:
                lost_load, lost_gen = self._island_balance(island)
            set_branch(net, br, ctg.idx, False)
            br.at[ctg.idx, "in_service"] = False
            out_rows = (ctg.idx,)
            if island:
                redispatch(net, lost_gen - lost_load)
        elif ctg is not None and ctg.kind == "gen":
            lost_gen = float(net.gen.at[ctg.idx, "p_mw"])
            net.gen.at[ctg.idx, "in_service"] = False
            redispatch(net, lost_gen)
        try:
            ok = self._solve()
            summary = {
                "cid": ctg.cid if n1 else "BASE", "kind": ctg.kind if n1 else "base",
                "label": ctg.label if n1 else "System intact (P0)", "category": "P1" if n1 else "P0",
                "converged": ok, "island_buses": len(island), "lost_load_mw": lost_load,
                "lost_gen_mw": lost_gen,
            }
            viol: list[dict] = []
            flows = None
            if not ok:
                summary.update(status="diverged", max_loading_pct=np.nan, worst_branch="", vmin=np.nan,
                               vmax=np.nan, n_thermal=0, n_voltage=0)
                viol.append({"cid": summary["cid"], "label": summary["label"], "vtype": "diverged",
                             "element": "", "value": np.nan, "limit": np.nan})
                return summary, viol, None
            flows = branch_flows(net, br)
            limit = c.n1_limit_pct_of_rate_a if n1 else c.normal_rating_pct
            vmin, vmax = (c.v_min_emergency, c.v_max_emergency) if n1 else (c.v_min_normal, c.v_max_normal)
            th = thermal_violations(br, flows, limit, out_rows)
            vv = voltage_violations(net, vmin, vmax, c.monitor_kv)
            mon = br.monitored & br.in_service
            ld = flows.loading_pct.where(mon, -np.inf)
            wrow = int(ld.idxmax())
            vm = net.res_bus.vm_pu.loc[net.bus.vn_kv >= c.monitor_kv].dropna()
            summary.update(status="island" if island else "ok", max_loading_pct=float(ld.max()),
                           worst_branch=br.at[wrow, "name"], vmin=float(vm.min()), vmax=float(vm.max()),
                           n_thermal=len(th), n_voltage=len(vv))
            for r, t in th.iterrows():
                viol.append({"cid": summary["cid"], "label": summary["label"], "vtype": "thermal",
                             "element": t["name"], "row": int(r), "value": float(t.loading_pct_rate_a),
                             "limit": limit})
            for _, v in vv.iterrows():
                viol.append({"cid": summary["cid"], "label": summary["label"], "vtype": f"{v.type}_v",
                             "element": f"{v['name']} ({v.kv:.0f} kV)", "bus": int(v.bus), "value": float(v.vm_pu),
                             "limit": vmin if v.type == "low" else vmax})
            return summary, viol, (flows if keep_flows else None)
        finally:
            if ctg is not None and ctg.kind == "branch":
                set_branch(net, br, ctg.idx, True)
                br.at[ctg.idx, "in_service"] = True
            elif ctg is not None:
                net.gen.at[ctg.idx, "in_service"] = True
            net.gen["p_mw"] = self.base_gen_p

    def run_many(self, ctgs, keep_flows: bool = False, progress: int = 0):
        rows, viols, flows = [], [], {}
        for k, ctg in enumerate(ctgs):
            s, v, f = self.run(ctg, keep_flows=keep_flows)
            rows.append(s)
            viols.extend(v)
            if keep_flows and f is not None:
                flows[ctg.cid] = f.p_from.to_numpy(np.float32)
            if progress and (k + 1) % progress == 0:
                print(f"  {k + 1}/{len(ctgs)} contingencies", flush=True)
        # leave the net solved at its base state
        self._solve()
        return pd.DataFrame(rows), pd.DataFrame(viols), flows


def violation_key(row) -> tuple:
    return (row["cid"], row["vtype"], row["element"])


def attributable(viol: pd.DataFrame, ref: pd.DataFrame, crit: Criteria) -> pd.DataFrame:
    """Violations that are new, or pre-existing and worsened beyond the attribution margins."""
    if viol is None or not len(viol):
        return pd.DataFrame(columns=["cid", "label", "vtype", "element", "value", "limit", "ref_value"])
    ref_map = {violation_key(r): r["value"] for _, r in ref.iterrows()} if ref is not None and len(ref) else {}
    ref_cids = set(ref.cid) if ref is not None and len(ref) else set()
    # events that did not solve pre-project: any later solution is not comparable, so not attributed
    ref_div = set(ref.cid[ref.vtype == "diverged"]) if ref is not None and len(ref) else set()
    keep, refv = [], []
    for _, r in viol.iterrows():
        k = violation_key(r)
        if r["cid"] in ref_div:
            keep.append(False)
            refv.append(np.nan)
            continue
        if k not in ref_map:
            if r["vtype"] == "diverged":
                # an event that already had violations pre-project is a pre-existing weak spot
                keep.append(r["cid"] not in ref_cids)
            elif r["vtype"] == "low_v":
                keep.append(r["limit"] - r["value"] > crit.new_voltage_margin_pu)
            elif r["vtype"] == "high_v":
                keep.append(r["value"] - r["limit"] > crit.new_voltage_margin_pu)
            else:
                keep.append(True)
            refv.append(np.nan)
            continue
        old = ref_map[k]
        if r["vtype"] == "thermal":
            keep.append(r["value"] - old > crit.worsen_loading_pp)
        elif r["vtype"] == "low_v":
            keep.append(old - r["value"] > crit.worsen_voltage_pu)
        elif r["vtype"] == "high_v":
            keep.append(r["value"] - old > crit.worsen_voltage_pu)
        else:
            keep.append(False)
        refv.append(old)
    out = viol.copy()
    out["ref_value"] = refv
    return out[np.array(keep, dtype=bool)].reset_index(drop=True)


def worst_violation(att: pd.DataFrame) -> pd.Series | None:
    """Pick the governing violation: divergence, then the highest overload, then the worst voltage."""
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
    return att.loc[att.value.idxmax()]
