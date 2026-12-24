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

from .large_load import best_stage  # noqa: E402

BLUE, ORANGE, GREEN, RED, GREY = "#2b6cb0", "#dd6b20", "#2f855a", "#c53030", "#718096"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 150, "figure.dpi": 100, "svg.hashsalt": "tps",
                     "path.simplify": True})
SAVE_KW = dict(bbox_inches="tight", metadata={"Software": None})


def _short(name: str, n: int = 42) -> str:
    return name if len(name) <= n else name[: n - 1] + "~"


def network_layout(flows: pd.DataFrame, seed: int = 7) -> tuple[nx.Graph, dict]:
    g = nx.Graph()
    for r in flows.itertuples():
        g.add_edge(int(r.from_bus), int(r.to_bus), row=int(r.Index))
    pos = nx.spring_layout(g, seed=seed, iterations=80, k=0.6 / np.sqrt(g.number_of_nodes()))
    return g, pos


def fig_network(ax, res: Path, summary: dict, flows: pd.DataFrame, n1: pd.DataFrame) -> None:
    g, pos = network_layout(flows)
    base_ld = flows.loading_pct.to_numpy()
    segs, cols, widths = [], [], []
    for r in flows.itertuples():
        a, b = int(r.from_bus), int(r.to_bus)
        segs.append((pos[a], pos[b]))
        cols.append(base_ld[r.Index])
        widths.append(0.4 + 1.6 * (max(r.kv_from, r.kv_to) >= 500))
    from matplotlib.collections import LineCollection
    lc = LineCollection(segs, array=np.clip(cols, 0, 100), cmap="viridis", linewidths=widths, alpha=0.85)
    ax.add_collection(lc)
    cb = plt.colorbar(lc, ax=ax, fraction=0.035, pad=0.01)
    cb.set_label("Summer-peak P0 loading, % of Rate A")
    ll = summary.get("large_load", {}).get("pois", [])
    for p in ll:
        b = int(p["poi"]["bus"])
        if b in pos:
            ax.scatter(*pos[b], s=90, marker="s", color=ORANGE, edgecolor="k", zorder=5)
            ax.annotate(p["poi"]["key"].replace("_", " "), pos[b], xytext=(5, 5), textcoords="offset points",
                        fontsize=8, weight="bold")
    gi = summary.get("gen_interconnect", {}).get("poi")
    if gi and int(gi["bus"]) in pos:
        ax.scatter(*pos[int(gi["bus"])], s=110, marker="*", color=GREEN, edgecolor="k", zorder=5)
        ax.annotate(gi["key"].replace("_", " ") + " (solar+BESS)", pos[int(gi["bus"])], xytext=(-40, -16),
                    textcoords="offset points", fontsize=8, weight="bold")
    ax.autoscale()
    ax.set_axis_off()
    ax.set_title("ACTIVSg2000 synthetic Texas grid (force-directed layout, not geographic)")


def fig_hero(res: Path, figs: Path, summary: dict) -> None:
    flows = pd.read_csv(res / "sp_branch_flows.csv", index_col="row")
    n1 = pd.read_csv(res / "n1_results.csv")
    fig = plt.figure(figsize=(13, 5.6))
    ax1 = fig.add_axes([0.0, 0.0, 0.55, 1.0])
    fig_network(ax1, res, summary, flows, n1)
    ax2 = fig.add_axes([0.64, 0.12, 0.34, 0.76])
    _large_load_bars(ax2, summary)
    fig.savefig(figs / "hero.png", **SAVE_KW)
    plt.close(fig)


def _large_load_bars(ax, summary: dict) -> None:
    pois = summary.get("large_load", {}).get("pois", [])
    if not pois:
        ax.set_axis_off()
        return
    labels, before, after, nup = [], [], [], []
    for p in pois:
        st = p["stages"]
        b = best_stage(st)
        labels.append(p["poi"]["key"].replace("_", " "))
        before.append(st[0]["max_mw"])
        after.append(b["max_mw"])
        nup.append(len(b["upgrades"]))
    x = np.arange(len(labels))
    ax.bar(x - 0.2, before, 0.4, color=GREY, label="existing network")
    ax.bar(x + 0.2, after, 0.4, color=BLUE, label="with tested upgrades")
    for i, (b, a, n) in enumerate(zip(before, after, nup)):
        ax.text(i - 0.2, b, f"{b:.0f}", ha="center", va="bottom", fontsize=8)
        ax.text(i + 0.2, a, f"{a:.0f}\n({n} upg.)", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Max data-center load without new P0/P1 violations (MW)")
    ax.set_title("Large-load interconnection capacity by POI")
    ax.legend(frameon=False, loc="upper left")
    ax.set_ylim(0, max(after + before) * 1.3 + 1)


def fig_voltage(res: Path, figs: Path, summary: dict) -> None:
    v = pd.read_csv(res / "sp_bus_voltages.csv")
    fl = pd.read_csv(res / "sp_branch_flows.csv")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
    for kv, c in ((500, RED), (230, BLUE), (161, ORANGE), (115, GREEN)):
        axs[0].hist(v.vm_pu[v.kv == kv], bins=40, alpha=0.6, color=c, label=f"{kv} kV")
    c = summary["criteria"]
    for x in (c["v_min_normal"], c["v_max_normal"]):
        axs[0].axvline(x, color="k", ls="--", lw=0.8)
    axs[0].set_xlabel("Bus voltage (pu)")
    axs[0].set_ylabel("Buses")
    axs[0].set_title("Summer-peak P0 voltage profile (>=100 kV)")
    axs[0].legend(frameon=False)
    m = fl[fl.monitored]
    axs[1].hist(m.loading_pct, bins=50, color=BLUE)
    axs[1].axvline(100, color="k", ls="--", lw=0.8)
    axs[1].set_xlabel("Branch loading (% of Rate A)")
    axs[1].set_ylabel("Monitored branches")
    axs[1].set_title("Summer-peak P0 branch loading")
    fig.tight_layout()
    fig.savefig(figs / "base_case.png", **SAVE_KW)
    plt.close(fig)


def fig_n1(res: Path, figs: Path, summary: dict) -> None:
    n1 = pd.read_csv(res / "n1_results.csv")
    lim = summary["criteria"]["n1_limit_pct_of_rate_a"]
    top = n1[n1.converged].sort_values("max_loading_pct", ascending=False).head(15)[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([_short(s, 48) for s in top.label], top.max_loading_pct,
            color=[RED if x > lim else BLUE for x in top.max_loading_pct])
    ax.axvline(lim, color="k", ls="--", lw=0.8, label=f"P1 limit = Rate B ({lim:.0f}% of Rate A)")
    ax.set_xlabel("Highest post-contingency branch loading (% of Rate A)")
    ax.set_title("Worst 15 P1 events (full AC)")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(figs / "n1_worst.png", **SAVE_KW)
    plt.close(fig)


def fig_dc_vs_ac(res: Path, figs: Path, summary: dict) -> None:
    n1 = pd.read_csv(res / "n1_results.csv")
    m = n1[n1.converged & (n1.status == "ok") & n1.dc_max_loading_pct.notna()]
    lim = summary["criteria"]["n1_limit_pct_of_rate_a"]
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    for kind, c in (("branch", BLUE), ("gen", ORANGE)):
        s = m[m.kind == kind]
        ax.scatter(s.dc_max_loading_pct, s.max_loading_pct, s=6, alpha=0.6, color=c, label=f"{kind} outages")
    lo, hi = m[["dc_max_loading_pct", "max_loading_pct"]].min().min(), m[["dc_max_loading_pct", "max_loading_pct"]].max().max()
    ax.plot([lo, hi], [lo, hi], color="k", lw=0.8)
    ax.axhline(lim, color=RED, ls="--", lw=0.8)
    ax.axvline(lim, color=RED, ls="--", lw=0.8)
    st = summary["n1"]["dc_agreement"]
    ax.set_title(f"DC (LODF/PTDF) vs full AC, r = {st['max_loading_pearson_r']:.3f}")
    ax.set_xlabel("DC-estimated worst loading (% of Rate A)")
    ax.set_ylabel("AC worst loading (% of Rate A)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(figs / "dc_vs_ac.png", **SAVE_KW)
    plt.close(fig)


def fig_large_load_curves(res: Path, figs: Path, summary: dict) -> None:
    """Maximum acceptable load after each tested upgrade round, per POI."""
    pois = summary.get("large_load", {}).get("pois", [])
    if not pois:
        return
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for p, c in zip(pois, (BLUE, ORANGE, GREEN, RED)):
        st = p["stages"]
        x = [s["round"] for s in st]
        y = [s["max_mw"] for s in st]
        ax.step(x, y, where="post", color=c, lw=1.8, label=p["poi"]["key"].replace("_", " "))
        ax.plot(x, y, "o", color=c)
        for s in st[:-1]:
            up = s.get("next_upgrade", "")
            short = up.replace("Reconductor ", "Recond. ").split(":")[0].replace("Add 150 Mvar shunt capacitor at", "Cap @")
            ax.annotate(short, (s["round"] + 0.5, s["max_mw"]), xytext=(0, 4), textcoords="offset points",
                        fontsize=6.5, color=c, ha="center")
    ax.set_xticks(range(max(len(p["stages"]) for p in pois)))
    ax.set_xlabel("Upgrade round (0 = existing network)")
    ax.set_ylabel("Max data-center load without attributable violations (MW)")
    ax.set_title("Large-load capacity after each tested upgrade (label = upgrade applied after that round)")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(figs / "large_load_curves.png", **SAVE_KW)
    plt.close(fig)


def fig_gen(res: Path, figs: Path, summary: dict) -> None:
    g = summary.get("gen_interconnect")
    if not g:
        return
    t0 = pd.DataFrame(g["rounds"][0]["table"])
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    x = np.arange(len(t0))
    axs[0].bar(x - 0.2, t0.p1_max_loading_pre, 0.4, color=GREY, label="without project")
    axs[0].bar(x + 0.2, t0.p1_max_loading_post, 0.4, color=GREEN, label="with project")
    axs[0].axhline(summary["criteria"]["n1_limit_pct_of_rate_a"], color="k", ls="--", lw=0.8)
    axs[0].set_xticks(x, t0.scenario)
    axs[0].set_ylabel("Worst screened P1 loading (% of Rate A)")
    axs[0].set_title("Solar + BESS: thermal impact by dispatch scenario")
    axs[0].legend(frameon=False, loc="lower left")
    axs[1].bar(x - 0.2, t0.poi_vm_pre, 0.4, color=GREY, label="POI voltage, without project")
    axs[1].bar(x + 0.2, t0.poi_vm_post, 0.4, color=GREEN, label="POI voltage, with project")
    axs[1].set_ylim(0.9, 1.1)
    axs[1].set_xticks(x, t0.scenario)
    axs[1].set_ylabel("pu")
    ax2 = axs[1].twinx()
    ax2.plot(x, t0.plant_q_mvar, "kD", label="plant Q (Mvar)")
    ax2.set_ylabel("Plant reactive output (Mvar)")
    axs[1].set_title("POI voltage and plant reactive output (P0)")
    axs[1].legend(frameon=False, loc="lower left", fontsize=7)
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
