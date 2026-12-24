"""Study pipeline: base case -> N-1 (AC + DC screening) -> large load -> solar+BESS.

Every number in the report and README is written by this pipeline to results/.
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__
from .case import CASE_SHA256, CASE_URL, load_activsg2000, solve
from .contingency import ContingencyEngine, p1_contingencies
from .criteria import DEFAULT, Criteria
from .dcscreen import DCScreen, agreement
from .dispatch import headroom, scale_load
from .interconnect import GenInterconnectStudy
from .large_load import LargeLoadStudy
from .network import branch_table, system_totals


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(_jsonable(obj), indent=2, sort_keys=False) + "\n")


def base_case_stage(cfg: dict, crit: Criteria, out: Path) -> tuple:
    """Load, validate, build the summer-peak case. Returns (sp_net, summary dict)."""
    net = load_activsg2000()
    br = branch_table(net, crit.monitor_kv)
    solve(net)
    pub = system_totals(net)
    dv = (net.res_bus.vm_pu - net.bus.mpc_vm_pu).abs()
    da = (net.res_bus.va_degree - net.bus.mpc_va_degree).abs()
    validation = {
        "buses": int(len(net.bus)), "lines": int(len(net.line)), "transformers": int(len(net.impedance) + len(net.trafo)),
        "generators_in_service": int(net.gen.in_service.sum() + net.ext_grid.in_service.sum()),
        "generators_total": int(len(net.gen) + len(net.ext_grid)), "renewable_sgens": int(len(net.sgen)),
        "loads": int(len(net.load)), "kv_levels": sorted(float(k) for k in net.bus.vn_kv.unique()),
        "published": pub,
        "vm_abs_err_vs_published_median": float(dv.median()), "vm_abs_err_vs_published_p95": float(dv.quantile(0.95)),
        "vm_abs_err_vs_published_max": float(dv.max()), "va_abs_err_vs_published_p95_deg": float(da.quantile(0.95)),
    }
    lf = cfg["summer_peak"]["load_factor"]
    sp = copy.deepcopy(net)
    unplaced = scale_load(sp, lf)
    eng = ContingencyEngine(sp, branch_table(sp, crit.monitor_kv), crit)
    s0, v0, _ = eng.run(None)
    tot = system_totals(sp)
    vm = sp.res_bus.vm_pu[sp.bus.vn_kv >= crit.monitor_kv]
    up, down = headroom(sp)
    sp_summary = {
        "load_factor": lf, "unplaced_mw": unplaced, **{f"sp_{k}": v for k, v in tot.items()},
        "loss_pct_of_load": 100 * tot["losses_mw"] / tot["load_mw"],
        "p0_max_loading_pct": s0["max_loading_pct"], "p0_worst_branch": s0["worst_branch"],
        "p0_thermal_violations": s0["n_thermal"], "p0_voltage_violations": s0["n_voltage"],
        "vmin_pu": float(vm.min()), "vmax_pu": float(vm.max()), "vmean_pu": float(vm.mean()),
        "monitored_buses": int(len(vm)), "monitored_branches": int(br.monitored.sum()),
        "headroom_up_mw": up, "headroom_down_mw": down,
    }
    pd.DataFrame(v0).to_csv(out / "p0_violations.csv", index=False)
    # bus voltage table for plots
    pd.DataFrame({"bus": sp.bus.index, "kv": sp.bus.vn_kv.values, "vm_pu": sp.res_bus.vm_pu.values}).to_csv(
        out / "sp_bus_voltages.csv", index=False)
    fl = eng.base_flows.join(branch_table(sp, crit.monitor_kv)[["name", "kind", "from_bus", "to_bus", "kv_from", "kv_to", "rate_a_mva", "monitored"]])
    fl.round(4).to_csv(out / "sp_branch_flows.csv", index_label="row")
    return sp, {"validation": validation, "summer_peak": sp_summary, "p0_violations": v0}


def n1_stage(sp, cfg: dict, crit: Criteria, out: Path, quick: bool = False) -> dict:
    net = copy.deepcopy(sp)
    br = branch_table(net, crit.monitor_kv)
    eng = ContingencyEngine(net, br, crit)
    ctgs = p1_contingencies(net, br, gens=cfg["n1"]["include_generators"], min_gen_mw=cfg["n1"]["min_gen_mw"])
    t0 = time.time()
    scr = DCScreen(net, br, eng.base_flows)
    dc = scr.screen(ctgs, crit.n1_limit_pct_of_rate_a, crit.dc_flag_pct)
    t_dc = time.time() - t0
    if quick:
        keep = set(dc.sort_values("dc_rank").cid.head(cfg["quick"]["n1_ac_top_n"]))
        run = [c for c in ctgs if c.cid in keep]
    else:
        run = ctgs
    t0 = time.time()
    ac, viol, flows = eng.run_many(run, keep_flows=True, progress=0 if quick else 500)
    t_ac = time.time() - t0
    stats = agreement(dc, ac, scr, run, flows, crit.n1_limit_pct_of_rate_a, tuple(cfg["n1"]["dc_top_n"]))
    m = ac.merge(dc, on="cid", how="left")
    m.round(4).to_csv(out / "n1_results.csv", index=False)
    viol.round(4).to_csv(out / "n1_violations.csv", index=False)
    isl = ac[ac.status == "island"]
    vv = viol if len(viol) else pd.DataFrame(columns=["vtype", "cid"])
    summary = {
        "events_total": len(ctgs), "events_ac_solved": len(run),
        "branch_events": int(sum(c.kind == "branch" for c in run)), "gen_events": int(sum(c.kind == "gen" for c in run)),
        "converged": int(ac.converged.sum()), "diverged": int((~ac.converged).sum()),
        "islanding_events": int(len(isl)), "islanding_load_loss_mw_max": float(isl.lost_load_mw.max()) if len(isl) else 0.0,
        "islanding_events_with_load_loss": int((isl.lost_load_mw > 0.1).sum()) if len(isl) else 0,
        "events_with_thermal_violation": int(ac.n_thermal.gt(0).sum()),
        "events_with_voltage_violation": int(ac.n_voltage.gt(0).sum()),
        "thermal_violations": int((vv.vtype == "thermal").sum()),
        "low_voltage_violations": int((vv.vtype == "low_v").sum()),
        "high_voltage_violations": int((vv.vtype == "high_v").sum()),
        "overloaded_elements": int(vv[vv.vtype == "thermal"].element.nunique()) if len(vv) else 0,
        "max_post_ctg_loading_pct": float(ac.max_loading_pct.max()),
        "min_post_ctg_vm_pu": float(ac.vmin.min()),
        "ac_seconds": t_ac, "dc_seconds": t_dc, "ac_ms_per_event": 1000 * t_ac / max(len(run), 1),
        "dc_agreement": stats,
    }
    top = ac.sort_values("max_loading_pct", ascending=False).head(15)
    summary["worst_events"] = top[["cid", "label", "max_loading_pct", "worst_branch", "vmin", "n_thermal", "n_voltage"]].to_dict("records")
    return {"summary": summary, "violations": viol}


def large_load_stage(sp, cfg: dict, crit: Criteria, out: Path, ref_p0, ref_p1, quick: bool = False) -> dict:
    lc = cfg["large_load"]
    pois = lc["pois"][: cfg["quick"]["large_load_pois"]] if quick else lc["pois"]
    study = LargeLoadStudy(sp, crit, pd.DataFrame(ref_p0), ref_p1, pf=lc["pf"],
                           step_mw=cfg["quick"]["large_load_step_mw"] if quick else lc["step_mw"],
                           max_mw=lc["max_mw"], hops=lc["hops"], top_n=lc["top_n"])
    res = []
    t0 = time.time()
    for poi in pois:
        assert sp.bus.name.at[poi["bus"]] == poi["name"], f"POI bus mismatch for {poi['key']}"
        print(f"large load at {poi['key']} (bus {poi['bus']} {poi['name']}, {sp.bus.vn_kv.at[poi['bus']]:.0f} kV)", flush=True)
        r = study.run_poi(poi, rounds=cfg["quick"]["large_load_rounds"] if quick else lc["rounds"])
        r["poi"]["kv"] = float(sp.bus.vn_kv.at[poi["bus"]])
        pd.DataFrame(r["curve"]).to_csv(out / f"large_load_curve_{poi['key']}.csv", index=False)
        res.append(r)
    return {"runtime_s": time.time() - t0, "pois": [{k: v for k, v in r.items() if k != "curve"} for r in res],
            "assumptions": {"pf": lc["pf"], "step_mw": study.step, "max_mw": lc["max_mw"], "hops": lc["hops"],
                            "top_n": lc["top_n"]}}


def gen_stage(sp, cfg: dict, crit: Criteria, out: Path, quick: bool = False) -> dict:
    gc = cfg["gen_interconnect"]
    scen = gc["scenarios"][: cfg["quick"]["gen_scenarios"]] if quick else gc["scenarios"]
    assert sp.bus.name.at[gc["poi"]["bus"]] == gc["poi"]["name"]
    print(f"solar+BESS at {gc['poi']['key']}", flush=True)
    st = GenInterconnectStudy(sp, crit, gc["poi"], gc["plant"], scen, hops=gc["hops"], top_n=gc["top_n"])
    r = st.run(rounds=cfg["quick"]["gen_rounds"] if quick else gc["rounds"])
    rounds = []
    for rd in r["rounds"]:
        rd["table"].round(4).to_csv(out / f"gen_round{rd['round']}_table.csv", index=False)
        if len(rd["violations"]):
            rd["violations"].round(4).to_csv(out / f"gen_round{rd['round']}_violations.csv", index=False)
        rounds.append({"round": rd["round"], "upgrades": rd["upgrades"], "table": rd["table"].to_dict("records"),
                       "n_attributable": int(len(rd["violations"])),
                       "violations": rd["violations"].head(30).to_dict("records") if len(rd["violations"]) else []})
    return {"poi": {**gc["poi"], "kv": float(sp.bus.vn_kv.at[gc["poi"]["bus"]])}, "plant": gc["plant"],
            "scenarios": scen, "rounds": rounds, "final_upgrades": r["upgrades"]}


def run_study(cfg_path: Path, out: Path, quick: bool = False, stages=("base", "n1", "large_load", "gen")) -> dict:
    cfg = json.loads(Path(cfg_path).read_text())
    crit = DEFAULT
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    summary: dict = {"tool_version": __version__, "quick": quick, "case": {"name": cfg["case"], "url": CASE_URL,
                     "sha256": CASE_SHA256}, "criteria": crit.as_dict()}
    sp, base = base_case_stage(cfg, crit, out)
    summary["validation"] = base["validation"]
    summary["summer_peak"] = base["summer_peak"]
    summary["summer_peak_note"] = cfg["summer_peak"]["note"]
    print("base case done", flush=True)
    previous = json.loads((out / "summary.json").read_text()) if (out / "summary.json").exists() else {}
    if "n1" in stages:
        n1 = n1_stage(sp, cfg, crit, out, quick)
        summary["n1"] = n1["summary"]
        print("N-1 done", flush=True)
    elif "n1" in previous:
        summary["n1"] = previous["n1"]          # reuse the N-1 results already in `out`
    if "large_load" in stages:
        ref_p1 = pd.read_csv(out / "n1_violations.csv") if (out / "n1_violations.csv").exists() else pd.DataFrame()
        if not len(ref_p1):
            ref_p1 = pd.DataFrame(columns=["cid", "label", "vtype", "element", "value", "limit"])
        ref_p1["element"] = ref_p1["element"].fillna("")
        summary["large_load"] = large_load_stage(sp, cfg, crit, out, base["p0_violations"], ref_p1, quick)
    elif "large_load" in previous:
        summary["large_load"] = previous["large_load"]
    if "gen" in stages:
        summary["gen_interconnect"] = gen_stage(sp, cfg, crit, out, quick)
    summary["runtime_s"] = time.time() - t0
    if "n1" not in stages and "n1" in summary:
        summary["runtime_s"] += summary["n1"]["ac_seconds"] + summary["n1"]["dc_seconds"]
    if "large_load" not in stages and "large_load" in summary:
        summary["runtime_s"] += summary["large_load"].get("runtime_s", 0.0)
    write_json(out / "summary.json", summary)
    return summary
