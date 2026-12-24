"""Figures for the study report (all drawn from files in results/)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

from .large_load import best_stage  # noqa: E402

BLUE, ORANGE, GREEN, RED, GREY, PURPLE = "#2b6cb0", "#dd6b20", "#2f855a", "#c53030", "#718096", "#6b46c1"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 150, "figure.dpi": 100, "svg.hashsalt": "tps", "path.simplify": True})
SAVE_KW = dict(bbox_inches="tight", metadata={"Software": None})


def _short(name: str, n: int = 42) -> str:
    return name if len(name) <= n else name[: n - 1] + "~"


def _key(k: str) -> str:
    return k.replace("_", " ")


def network_layout(flows: pd.DataFrame, seed: int = 7) -> dict:
    g = nx.Graph()
    g.add_edges_from(zip(flows.from_bus.astype(int), flows.to_bus.astype(int)))
    return nx.spring_layout(g, seed=seed, iterations=80, k=0.6 / np.sqrt(g.number_of_nodes()))


def fig_network(ax, summary: dict, flows: pd.DataFrame) -> None:
    pos = network_layout(flows)
    segs = [(pos[int(a)], pos[int(b)]) for a, b in zip(flows.from_bus, flows.to_bus)]
    widths = 0.4 + 1.6 * (np.maximum(flows.kv_from, flows.kv_to) >= 500)
    lc = LineCollection(segs, array=np.clip(flows.loading_pct.to_numpy(), 0, 100), cmap="viridis", linewidths=widths,
                        alpha=0.85)
    ax.add_collection(lc)
    cb = plt.colorbar(lc, ax=ax, fraction=0.035, pad=0.01)
    cb.set_label("Study-case P0 loading, % of Rate A")
    marks = [(p["poi"], ORANGE, "s", "") for p in summary.get("large_load", {}).get("pois", [])]
    gi = summary.get("gen_interconnect", {}).get("poi")
    if gi:
        marks.append((gi, GREEN, "*", " (solar+BESS)"))
    placed = []
    for poi, col, mk, suffix in marks:
        b = int(poi["bus"])
        if b not in pos:
            continue
        ax.scatter(*pos[b], s=110, marker=mk, color=col, edgecolor="k", zorder=5)
        # put the label on the side away from markers already labelled nearby
        near = [q for q in placed if np.hypot(*(np.subtract(q, pos[b]))) < 0.25]
        below = any(q[1] > pos[b][1] for q in near)
        right = not any(q[0] > pos[b][0] for q in near)
        off = ((14 if right else -14), (-22 if below else 14))
        ax.annotate(_key(poi["key"]) + suffix, pos[b], xytext=off, textcoords="offset points", fontsize=8,
                    weight="bold", ha="left" if right else "right", va="center",
                    arrowprops=dict(arrowstyle="-", lw=0.6, color="k"),
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        placed.append(tuple(pos[b]))
    ax.autoscale()
    ax.set_axis_off()
    ax.set_title("ACTIVSg2000 synthetic Texas grid (force-directed layout, not geographic)")


def fig_hero(res: Path, figs: Path, summary: dict) -> None:
    flows = pd.read_csv(res / "sp_branch_flows.csv")
    fig = plt.figure(figsize=(13, 5.6))
    ax1 = fig.add_axes([0.0, 0.0, 0.55, 1.0])
    fig_network(ax1, summary, flows)
    ax2 = fig.add_axes([0.66, 0.14, 0.33, 0.72])
    _large_load_bars(ax2, summary)
    fig.savefig(figs / "hero.png", **SAVE_KW)
    plt.close(fig)


def _large_load_bars(ax, summary: dict) -> None:
    pois = summary.get("large_load", {}).get("pois", [])
    if not pois:
        ax.set_axis_off()
        return
    step = summary["large_load"].get("assumptions", {}).get("step_mw", 100)
    labels, vals = [], {k: [] for k in ("s0", "s1", "a0", "a1")}
    for p in pois:
        st = p["stages"]
        labels.append(_key(p["poi"]["key"]))
        vals["s0"].append(st[0]["strict_mw"])
        vals["s1"].append(best_stage(st, "strict_mw")["strict_mw"])
        vals["a0"].append(st[0]["attributable_mw"])
        vals["a1"].append(best_stage(st, "attributable_mw")["attributable_mw"])
    x = np.arange(len(labels))
    spec = (("s0", -0.3, "#a0aec0", "strict, existing network"), ("s1", -0.1, BLUE, "strict, best tested upgrades"),
            ("a0", 0.1, "#f6ad55", "attributable, existing network"), ("a1", 0.3, ORANGE, "attributable, best tested upgrades"))
    top = max(max(v) for v in vals.values()) or 1
    for k, dx, col, lab in spec:
        ax.bar(x + dx, vals[k], 0.2, color=col, label=lab)
        for i, v in enumerate(vals[k]):
            ax.text(i + dx, v + 0.015 * top, f"<{step:.0f}" if v == 0 else f"{v:.0f}", ha="center", va="bottom",
                    fontsize=7, rotation=90)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Data-center load (MW)")
    ax.set_title("Load each POI can take (limits confirmed with full N-1)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=8)
    ax.set_ylim(0, top * 1.25)


def fig_voltage(res: Path, figs: Path, summary: dict) -> None:
    v = pd.read_csv(res / "sp_bus_voltages.csv")
    fl = pd.read_csv(res / "sp_branch_flows.csv")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
    for kv, c in ((500, RED), (230, BLUE), (161, ORANGE), (115, GREEN)):
        sel = v.vm_pu[(v.kv == kv) & (v.vm_pu > 0)]
        if len(sel):
            axs[0].hist(sel, bins=40, alpha=0.6, color=c, label=f"{kv} kV")
    c = summary["criteria"]
    for x in (c["v_min_normal"], c["v_max_normal"]):
        axs[0].axvline(x, color="k", ls="--", lw=0.8)
    axs[0].set_xlabel("Bus voltage (pu)")
    axs[0].set_ylabel("Buses")
    axs[0].set_title("Study-case P0 voltage profile (>= 100 kV)")
    axs[0].legend(frameon=False, loc="upper left")
    m = fl[fl.monitored]
    axs[1].hist(m.loading_pct, bins=50, color=BLUE)
    axs[1].axvline(100, color="k", ls="--", lw=0.8)
    axs[1].set_xlabel("Branch loading (% of Rate A)")
    axs[1].set_ylabel("Monitored branches")
    axs[1].set_title("Study-case P0 branch loading")
    fig.tight_layout()
    fig.savefig(figs / "base_case.png", **SAVE_KW)
    plt.close(fig)


def fig_n1(res: Path, figs: Path, summary: dict) -> None:
    n1 = pd.read_csv(res / "n1_results.csv")
    lim = summary["criteria"]["n1_limit_pct_of_rate_a"]
    top = n1[n1.converged].sort_values("max_loading_pct", ascending=False).head(15)[::-1]
    fig, axs = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.4, 1]})
    ax = axs[0]
    ax.barh([_short(s, 48) for s in top.label], top.max_loading_pct,
            color=[RED if x > lim else BLUE for x in top.max_loading_pct])
    ax.axvline(lim, color="k", ls="--", lw=0.8, label=f"P1 limit ({lim:.0f}% of Rate A)")
    ax.set_xlabel("Highest post-contingency branch loading (% of Rate A)")
    ax.set_title("Worst 15 P1 events by loading (full AC)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax = axs[1]
    ok = n1[n1.converged]
    c = summary["criteria"]
    ax.scatter(ok.vmin, ok.vmax, s=6, color=GREY, alpha=0.5, label="P1 events")
    bad = ok[(ok.vmin < c["v_min_emergency"]) | (ok.vmax > c["v_max_emergency"])]
    ax.scatter(bad.vmin, bad.vmax, s=10, color=RED, label="voltage outside 0.90-1.05 pu")
    ax.axvline(c["v_min_emergency"], color="k", ls="--", lw=0.8)
    ax.axhline(c["v_max_emergency"], color="k", ls="--", lw=0.8)
    ax.set_xlabel("Lowest monitored voltage (pu)")
    ax.set_ylabel("Highest monitored voltage (pu)")
    ax.set_title("Post-contingency voltage range per event")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(figs / "n1_worst.png", **SAVE_KW)
    plt.close(fig)


def fig_dc_vs_ac(res: Path, figs: Path, summary: dict) -> None:
    n1 = pd.read_csv(res / "n1_results.csv")
    m = n1[n1.converged & (n1.status == "ok") & n1.dc_max_loading_pct.notna()]
    lim = summary["criteria"]["n1_limit_pct_of_rate_a"]
    fig, ax = plt.subplots(figsize=(5.4, 4.8))
    for kind, c in (("branch", BLUE), ("gen", ORANGE), ("shunt", PURPLE)):
        s = m[m.kind == kind]
        if len(s):
            ax.scatter(s.dc_max_loading_pct, s.max_loading_pct, s=6, alpha=0.6, color=c, label=f"{kind} outages")
    cols = ["dc_max_loading_pct", "max_loading_pct"]
    lo, hi = m[cols].min().min(), m[cols].max().max()
    ax.plot([lo, hi], [lo, hi], color="k", lw=0.8)
    ax.axhline(lim, color=RED, ls="--", lw=0.8)
    ax.axvline(lim, color=RED, ls="--", lw=0.8)
    st = summary["n1"]["dc_agreement"]
    ax.set_title(f"DC (LODF/PTDF) vs full AC, r = {st['max_loading_pearson_r']:.3f}")
    ax.set_xlabel("DC-estimated worst loading (% of Rate A)")
    ax.set_ylabel("AC worst loading (% of Rate A)")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(figs / "dc_vs_ac.png", **SAVE_KW)
    plt.close(fig)


def fig_large_load_curves(res: Path, figs: Path, summary: dict) -> None:
    """Strict and attributable limits after each tested upgrade round, per POI."""
    pois = summary.get("large_load", {}).get("pois", [])
    if not pois:
        return
    fig, axs = plt.subplots(1, len(pois), figsize=(4.2 * len(pois), 3.8), sharey=True, squeeze=False)
    for ax, p in zip(axs[0], pois):
        st = p["stages"]
        x = [s["round"] for s in st]
        ax.plot(x, [s["strict_mw"] for s in st], "o-", color=BLUE, label="strict limit (no new violation)")
        ax.plot(x, [s["attributable_mw"] for s in st], "s--", color=ORANGE,
                label="attributable limit (project-related violations)")
        ax.set_xticks(x)
        ax.set_xlabel("Upgrade round (0 = existing network)")
        ax.set_title(f"{_key(p['poi']['key'])} ({p['poi']['kv']:.0f} kV)")
    axs[0][0].set_ylabel("Data-center load (MW)")
    h, lab = axs[0][0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(figs / "large_load_curves.png", **SAVE_KW)
    plt.close(fig)


def fig_gen(res: Path, figs: Path, summary: dict) -> None:
    g = summary.get("gen_interconnect")
    if not g:
        return
    t0 = pd.DataFrame(g["rounds"][0]["table"])
    lim = summary["criteria"]["n1_limit_pct_of_rate_a"]
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
    x = np.arange(len(t0))
    for ax, cat, limit in ((axs[0], "p0", 100.0), (axs[1], "p1", lim)):
        ax.bar(x - 0.2, t0[f"{cat}_max_loading_pre"], 0.4, color=GREY, label="without project")
        ax.bar(x + 0.2, t0[f"{cat}_max_loading_post"], 0.4, color=GREEN, label="with project")
        ax.axhline(limit, color="k", ls="--", lw=0.8)
        ax.set_xticks(x, t0.scenario)
        ax.set_ylabel("Highest loading (% of Rate A)")
        ax.set_title(f"{cat.upper()}: highest branch loading (existing network)")
        ax.set_ylim(0, max(t0[f"{cat}_max_loading_post"].max(), t0[f"{cat}_max_loading_pre"].max(), limit) * 1.25)
        ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=8)
    ax = axs[2]
    ax.bar(x, t0.plant_q_mvar, 0.5, color=GREEN)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x, t0.scenario)
    ax.set_ylabel("Plant reactive output (Mvar)")
    ax.set_title("Plant Mvar holding the POI voltage (existing network)")
    fig.tight_layout()
    fig.savefig(figs / "gen_interconnect.png", **SAVE_KW)
    plt.close(fig)


def make_all(res: Path, figs: Path) -> list[str]:
    figs.mkdir(parents=True, exist_ok=True)
    summary = json.loads((res / "summary.json").read_text())
    fig_voltage(res, figs, summary)
    if "n1" in summary:
        fig_n1(res, figs, summary)
        fig_dc_vs_ac(res, figs, summary)
    fig_large_load_curves(res, figs, summary)
    fig_gen(res, figs, summary)
    if "n1" in summary:
        fig_hero(res, figs, summary)
    return sorted(p.name for p in figs.glob("*.png"))
