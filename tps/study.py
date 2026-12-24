"""Study pipeline: base case -> N-1 (AC + DC screening) -> large load -> solar+BESS.

Every number in the report and README is written by this pipeline to results/.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__
from .case import CASE_DOI, CASE_SHA256, CASE_URL, load_activsg2000
from .contingency import ContingencyEngine, p1_contingencies
from .criteria import DEFAULT, Criteria
from .dcscreen import DCScreen, agreement
from .dispatch import balance_slack, headroom, scale_load, units_outside_limits
from .interconnect import GenInterconnectStudy
from .large_load import LargeLoadStudy
from .network import loading_pct, monitored_branches, system_totals
from .powerflow import solve
from .shortcircuit import fault_level

VIOL_COLS = ["cid", "label", "vtype", "element", "value", "limit", "row", "bus"]


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(_jsonable(obj), indent=2, sort_keys=False) + "\n")


def wrong_side_count(g, r) -> int:
    """Regulated buses held at a reactive limit although the limit is not binding."""
    act = g.g_on & r.live[g.g_bus]
    vset = np.ones(g.nb)
    first = act.nonzero()[0][::-1]
    vset[g.g_bus[first]] = g.g_vset[first]
    vm = r.vm
    return int((((r.pin > 0) & (vm > vset + 1e-4)) | ((r.pin < 0) & (vm < vset - 1e-4))).sum())


def base_case_stage(cfg: dict, crit: Criteria, out: Path):
    g = load_activsg2000()
    r = solve(g)
    dv = np.abs(r.vm - g.vm_pub)
    da = np.abs(np.rad2deg(np.angle(r.V)) - g.va_pub)
    fuels = pd.DataFrame({"fuel": g.g_fuel, "on": g.g_on, "p": g.g_p, "pmax": g.g_pmax})
    mix = fuels[fuels.on].groupby("fuel").agg(units=("p", "size"), mw=("p", "sum"), pmax_mw=("pmax", "sum"))
    validation = {
        "buses": g.nb, "branches": g.nl, "lines": int((g.br_kind == "line").sum()),
        "transformers": int((g.br_kind == "xfmr").sum()), "generators_total": g.ng,
        "generators_in_service": int(g.g_on.sum()), "loads": int(len(g.ld_bus)),
        "shunts": int(len(g.sh_bus)), "capacitors": int((g.sh_mvar > 0).sum()),
        "capacitor_mvar": float(g.sh_mvar[g.sh_mvar > 0].sum()), "reactors": int((g.sh_mvar < 0).sum()),
        "kv_levels": sorted(float(k) for k in np.unique(g.kv)),
        "published": system_totals(g, r), "converged": bool(r.converged),
        "pinned_buses": int((r.pin != 0).sum()), "wrong_side_buses": wrong_side_count(g, r),
        "vm_abs_err_vs_published_median": float(np.median(dv)), "vm_abs_err_vs_published_p95": float(np.percentile(dv, 95)),
        "vm_abs_err_vs_published_max": float(dv.max()), "va_abs_err_vs_published_max_deg": float(da.max()),
        "generation_mix": mix.reset_index().to_dict("records"),
    }
    lf = cfg["study_case"]["load_factor"]
    sc = g.copy()
    unplaced = scale_load(sc, lf)
    eng = ContingencyEngine(sc, crit, balance_slack(sc))
    s0, v0, _ = eng.run(None)
    rb = eng.base
    tot = system_totals(sc, rb)
    mon = (sc.kv >= crit.monitor_kv) & rb.live
    vm = rb.vm
    up, down = headroom(sc)
    sp_summary = {
        "load_factor": lf, "unplaced_mw": unplaced, **{f"sp_{k}": v for k, v in tot.items()},
        "loss_pct_of_load": 100 * tot["losses_mw"] / tot["load_mw"],
        "p0_max_loading_pct": s0["max_loading_pct"], "p0_worst_branch": s0["worst_branch"],
        "p0_thermal_violations": s0["n_thermal"], "p0_voltage_violations": s0["n_voltage"],
        "vmin_pu": float(vm[mon].min()), "vmax_pu": float(vm[mon].max()), "vmean_pu": float(vm[mon].mean()),
        "monitored_buses": int(mon.sum()), "monitored_branches": int(monitored_branches(sc, crit.monitor_kv).sum()),
        "headroom_up_mw": up, "headroom_down_mw": down, "pinned_buses": int((rb.pin != 0).sum()),
        "wrong_side_buses": wrong_side_count(sc, rb), "pf_note": rb.note,
        "slack_unit": str(sc.g_name[np.flatnonzero(sc.g_on & (sc.g_bus == rb.ref))[0]]),
        "slack_pg_mw": s0["slack_pg_mw"], "slack_pmax_mw": s0["slack_pmax_mw"], "slack_pmin_mw": s0["slack_pmin_mw"],
        "units_outside_limits": units_outside_limits(sc),
    }
    pd.DataFrame(v0, columns=VIOL_COLS).to_csv(out / "p0_violations.csv", index=False)
    pd.DataFrame({"bus": np.arange(sc.nb), "name": sc.bus_name, "kv": sc.kv, "vm_pu": vm}).round(5).to_csv(
        out / "sp_bus_voltages.csv", index=False)
    ld = loading_pct(sc, rb)
    pd.DataFrame({"row": np.arange(sc.nl), "id": sc.br_id, "name": sc.br_name, "kind": sc.br_kind,
                  "from_bus": sc.br_f, "to_bus": sc.br_t, "kv_from": sc.kv[sc.br_f], "kv_to": sc.kv[sc.br_t],
                  "rate_a_mva": sc.br_rate_a, "p_from_mw": rb.sf.real, "q_from_mvar": rb.sf.imag, "s_mva": rb.smax,
                  "loading_pct": ld, "monitored": monitored_branches(sc, crit.monitor_kv)}).round(4).to_csv(
        out / "sp_branch_flows.csv", index=False)
    return sc, {"validation": validation, "study_case": sp_summary, "p0_violations": v0}


def slack_stats(ac: pd.DataFrame) -> dict:
    """Largest slack output over converged events, against the Pmax of the unit(s) acting as slack."""
    ok = ac[ac.converged]
    same = ok[~ok.slack_moved]
    moved = ok[ok.slack_moved]
    d = {"max_event_slack_pg_mw": float(same.slack_pg_mw.max()) if len(same) else None,
         "min_event_slack_pg_mw": float(same.slack_pg_mw.min()) if len(same) else None,
         "slack_pmax_mw": float(same.slack_pmax_mw.iloc[0]) if len(same) else None,
         "slack_pmin_mw": float(same.slack_pmin_mw.iloc[0]) if len(same) else None,
         "events_slack_above_pmax": int((ok.slack_pg_mw > ok.slack_pmax_mw + 1e-6).sum()),
         "events_slack_below_pmin": int((ok.slack_pg_mw < ok.slack_pmin_mw - 1e-6).sum())}
    if len(moved):
        d["moved_slack_max_over_pmax_mw"] = float((moved.slack_pg_mw - moved.slack_pmax_mw).max())
    over = ok[ok.slack_pg_mw > ok.slack_pmax_mw + 1e-6]
    d["slack_above_pmax_events"] = over.assign(over_mw=over.slack_pg_mw - over.slack_pmax_mw).sort_values(
        "over_mw", ascending=False).head(10)[["cid", "label", "slack_pg_mw", "slack_pmax_mw", "over_mw"]].to_dict("records")
    return d


def n1_stage(sc, cfg: dict, crit: Criteria, out: Path, quick: bool = False) -> dict:
    g = sc.copy()
    eng = ContingencyEngine(g, crit)
    ctgs = p1_contingencies(g, gens=cfg["n1"]["include_generators"], shunts=cfg["n1"]["include_shunts"],
                            min_gen_mw=cfg["n1"]["min_gen_mw"])
    t0 = time.time()
    scr = DCScreen(g, eng.base, crit.monitor_kv)
    dc = scr.screen(ctgs, crit.n1_limit_pct_of_rate_a, crit.dc_flag_pct)
    t_dc = time.time() - t0
    if quick:
        keep = set(dc.sort_values("dc_rank").cid.head(cfg["quick"]["n1_ac_top_n"]))
        run = [c for c in ctgs if c.cid in keep]
    else:
        run = ctgs
    t0 = time.time()
    ac, viol, flows = eng.run_many(run, keep_flows=True)
    t_ac = time.time() - t0
    stats = agreement(dc, ac, scr, run, flows, crit.n1_limit_pct_of_rate_a, tuple(cfg["n1"]["dc_top_n"]))
    m = ac.merge(dc, on="cid", how="left")
    m.round(5).to_csv(out / "n1_results.csv", index=False)
    viol.round(5).to_csv(out / "n1_violations.csv", index=False)
    isl = ac[ac.status == "island"]
    by_kind = {k: int(sum(c.kind == k for c in run)) for k in ("branch", "gen", "shunt")}
    vt = viol.vtype.value_counts()
    summary = {
        "events_total": len(ctgs), "events_ac_solved": len(run), "events_by_kind": by_kind,
        "converged": int(ac.converged.sum()), "diverged": int((~ac.converged).sum()),
        "diverged_events": ac[~ac.converged][["cid", "label"]].to_dict("records"),
        "fallback_start_events": int(ac.note.str.contains("fallback").sum()),
        "held_at_limit_events": int(ac.note.str.contains("held").sum()),
        "islanding_events": int(len(isl)),
        "islanding_events_with_load_loss": int((isl.lost_load_mw > 0.1).sum()),
        "islanding_load_loss_mw_max": float(isl.lost_load_mw.max()) if len(isl) else 0.0,
        "slack_moved_events": int(ac.slack_moved.sum()),
        "events_with_thermal_violation": int(ac.n_thermal.gt(0).sum()),
        "events_with_voltage_violation": int(ac.n_voltage.gt(0).sum()),
        "events_with_deviation_violation": int(ac.n_deviation.gt(0).sum()),
        "events_with_any_violation": int(((ac.n_thermal + ac.n_voltage) > 0).sum() + (~ac.converged).sum()),
        "events_with_review_flag": int(ac.n_deviation.gt(0).sum()),
        "thermal_violations": int(vt.get("thermal", 0)), "low_voltage_violations": int(vt.get("low_v", 0)),
        "high_voltage_violations": int(vt.get("high_v", 0)), "deviation_violations": int(vt.get("dev_v", 0)),
        "overloaded_elements": int(viol[viol.vtype == "thermal"].element.nunique()),
        "buses_with_voltage_violation": int(viol[viol.vtype.isin(["low_v", "high_v", "dev_v"])].bus.nunique()),
        "max_post_ctg_loading_pct": float(ac.max_loading_pct.max()), "min_post_ctg_vm_pu": float(ac.vmin.min()),
        "max_post_ctg_vm_pu": float(ac.vmax.max()),
        **slack_stats(ac),
        "ac_seconds": t_ac, "dc_seconds": t_dc, "workers": int(os.environ.get("TPS_WORKERS", "4")), "ac_ms_per_event": 1000 * t_ac / max(len(run), 1),
        "dc_agreement": stats,
    }
    cols = ["cid", "label", "max_loading_pct", "worst_branch", "vmin", "vmax", "n_thermal", "n_voltage", "n_deviation"]
    summary["worst_events"] = ac.sort_values("max_loading_pct", ascending=False).head(15)[cols].to_dict("records")
    summary["lowest_voltage_events"] = ac.sort_values("vmin").head(10)[cols].to_dict("records")
    summary["highest_voltage_events"] = ac.sort_values("vmax", ascending=False).head(10)[cols].to_dict("records")
    return {"summary": summary, "violations": viol}


def large_load_stage(sc, cfg: dict, crit: Criteria, out: Path, ref_p0, ref_p1, quick: bool = False) -> dict:
    lc = cfg["large_load"]
    pois = lc["pois"][: cfg["quick"]["large_load_pois"]] if quick else lc["pois"]
    study = LargeLoadStudy(sc, crit, pd.DataFrame(ref_p0, columns=VIOL_COLS), ref_p1, pf=lc["pf"],
                           step_mw=cfg["quick"]["large_load_step_mw"] if quick else lc["step_mw"],
                           max_mw=lc["max_mw"], hops=lc["hops"], top_n=lc["top_n"])
    res = []
    t0 = time.time()
    for poi in pois:
        poi = {**poi, "bus": sc.bus_pos(poi["bus_id"])}
        assert sc.bus_name[poi["bus"]] == poi["name"], f"POI bus mismatch for {poi['key']}"
        print(f"large load at {poi['key']} (bus {poi['bus_id']} {poi['name']}, {sc.kv[poi['bus']]:.0f} kV)", flush=True)
        r = study.run_poi(poi, rounds=cfg["quick"]["large_load_rounds"] if quick else lc["rounds"])
        r["poi"]["kv"] = float(sc.kv[poi["bus"]])
        pd.DataFrame(r["curve"]).to_csv(out / f"large_load_curve_{poi['key']}.csv", index=False)
        pd.DataFrame(r["filtered"]).round(5).to_csv(out / f"large_load_set_aside_{poi['key']}.csv", index=False)
        r["n_set_aside"] = len(r["filtered"])
        res.append(r)
    conf = [{"load_factor": cfg["study_case"]["load_factor"], "poi": r["poi"]["key"], **c}
            for r in res for c in r["confirmations"]]
    pd.DataFrame(conf).round(5).to_csv(out / "large_load_confirmations.csv", index=False)
    return {"runtime_s": time.time() - t0,
            "pois": [{k: v for k, v in r.items() if k not in ("curve", "filtered", "confirmations")} for r in res],
            "assumptions": {"pf": lc["pf"], "step_mw": study.step, "max_mw": lc["max_mw"], "hops": lc["hops"],
                            "top_n": lc["top_n"]}}


MAX_LISTED = 400   # rows of a list kept in summary.json; the CSV files hold every row


def gen_stage(sc, cfg: dict, crit: Criteria, out: Path, quick: bool = False) -> dict:
    gc = cfg["gen_interconnect"]
    scen = gc["scenarios"][: cfg["quick"]["gen_scenarios"]] if quick else gc["scenarios"]
    poi = {**gc["poi"], "bus": sc.bus_pos(gc["poi"]["bus_id"])}
    bus = poi["bus"]
    assert sc.bus_name[bus] == poi["name"]
    print(f"solar+BESS at {gc['poi']['key']}", flush=True)
    t0 = time.time()
    st = GenInterconnectStudy(sc, crit, poi, gc["plant"], scen, hops=gc["hops"], top_n=gc["top_n"])
    r = st.run(rounds=cfg["quick"]["gen_rounds"] if quick else gc["rounds"])
    rounds = []
    for rd in r["rounds"]:
        rd["table"].round(5).to_csv(out / f"gen_round{rd['round']}_table.csv", index=False)
        v = rd["violations"]
        if len(v):
            v.round(5).to_csv(out / f"gen_round{rd['round']}_violations.csv", index=False)
        cnt = v[v.counts & v.impact] if len(v) else v
        rounds.append({"round": rd["round"], "upgrades": rd["upgrades"], "table": rd["table"].to_dict("records"),
                       "n_new": int(len(cnt)), "n_set_aside": int((v.counts & ~v.impact).sum()) if len(v) else 0,
                       "n_review_flags": int((v.review_flag & v.impact).sum()) if len(v) else 0,
                       "violations": cnt.to_dict("records") if len(cnt) else [],
                       "set_aside": v[v.counts & ~v.impact].head(MAX_LISTED).to_dict("records") if len(v) else [],
                       "review_flags": v[v.review_flag & v.impact].to_dict("records") if len(v) else []})
    # events that do not solve before the project (light load): restore nearby capacitors one at a time
    diag = []
    t0r = pd.DataFrame(r["rounds"][0]["table"])
    for row in t0r.itertuples():
        for lab in [x for x in str(getattr(row, "p1_diverged_pre_events", "") or "").split("; ") if x and x != "nan"]:
            scd = next(s for s in scen if s["key"] == row.scenario)
            d = st.diagnose_divergence(scd, lab)
            diag.append(d)
            print(f"  pre-project non-convergence {row.scenario} {lab}: "
                  + "; ".join(f"{t['capacitor']} back in -> {'solves' if t['converged'] else 'fails'}" for t in d["tries"][:3]),
                  flush=True)
    # non-convergent events new with the project on the existing network: plant MW at which they stop solving
    collapse = []
    v0 = r["rounds"][0]["violations"]
    if len(v0):
        new_col = v0[(v0.vtype == "diverged") & v0.counts & (v0.category == "P1")]
        for (sk, cid), _ in new_col.groupby(["scenario", "cid"]):
            scd = next(s for s in scen if s["key"] == sk)
            x = st.collapse_threshold(scd, cid)
            x["label"] = str(new_col[(new_col.scenario == sk) & (new_col.cid == cid)].label.iloc[0])
            pd.DataFrame(x["sweep"]).round(5).to_csv(out / f"gen_collapse_sweep_{sk}_{cid}.csv", index=False)
            collapse.append(x)
            print(f"  collapse sweep {sk} {cid}: solves to {x['last_solved_mw']} MW, fails at {x['first_failed_mw']} MW",
                  flush=True)
    # short circuit at the POI: existing network, and with the recommended upgrades in place
    rating = gc["plant"]["solar_mw"] + gc["plant"]["bess_mw"]
    proj_mva = rating / gc["plant"]["pf"]
    sc_exist = fault_level(sc, bus, project_mva=proj_mva)
    upg = sc.copy()
    hist: list = []
    for fn in r["upgrade_fns"]:
        hist.append(fn(upg, hist))
    sc_upg = fault_level(upg, bus, project_mva=proj_mva)
    short = {"existing": {**sc_exist, "scr": sc_exist["sk_mva_sync"] / rating},
             "with_upgrades": {**sc_upg, "scr": sc_upg["sk_mva_sync"] / rating, "upgrades": [h.description for h in hist]},
             "project_mva": proj_mva, "rating_mw": rating}
    return {"poi": {**poi, "kv": float(sc.kv[bus])}, "plant": gc["plant"], "scenarios": scen,
            "rounds": rounds, "final_upgrades": r["upgrades"], "short_circuit": short, "collapse": collapse,
            "pre_project_divergence": diag,
            "runtime_s": time.time() - t0}


def round0_limits(g, cfg: dict, crit: Criteria, pois: list, quick: bool = False, tag: str = "") -> tuple[list, list]:
    """Round-0 (existing network) strict and attributable limits at every POI for the case `g`
    (already scaled and dispatched), with its own pre-project N-1 as the attribution reference and
    every limit confirmed with full N-1. Returns (rows, confirmation records)."""
    lc = cfg["large_load"]
    keys = ("strict_mw", "strict_mw_screened", "strict_type", "strict_element", "strict_event", "strict_value",
            "attributable_mw", "attributable_mw_screened", "attr_type", "attr_element", "attr_event", "attr_value",
            "monotonic")
    eng = ContingencyEngine(g, crit, balance_slack(g))
    s0, v0, _ = eng.run(None)
    print(f"{tag}: N-1 reference", flush=True)
    _, viol, _ = eng.run_many(p1_contingencies(g))
    viol["element"] = viol["element"].fillna("")
    study = LargeLoadStudy(g, crit, pd.DataFrame(v0, columns=VIOL_COLS), viol, pf=lc["pf"],
                           step_mw=cfg["quick"]["large_load_step_mw"] if quick else lc["step_mw"],
                           max_mw=lc["max_mw"], hops=lc["hops"], top_n=lc["top_n"])
    rows, conf = [], []
    for poi in pois:
        poi = {**poi, "bus": g.bus_pos(poi["bus_id"])}
        print(f"  {tag} {poi['key']}", flush=True)
        rp = study.run_poi(poi, rounds=0)
        st = rp["stages"][0]
        rows.append({"poi": poi["key"], "load_mw": float(g.ld_p[g.ld_on].sum()), "slack_pg_mw": s0["slack_pg_mw"],
                     **{k: st.get(k) for k in keys}})
        conf += [{"poi": poi["key"], **c} for c in rp["confirmations"]]
    return rows, conf


def sensitivity_stage(cfg: dict, crit: Criteria, out: Path, main_ll: dict | None, quick: bool = False,
                      loader=load_activsg2000) -> dict:
    """Strict and attributable limits on the existing network (round 0) at other load levels."""
    lc = cfg["large_load"]
    pois = lc["pois"][: cfg["quick"]["large_load_pois"]] if quick else lc["pois"]
    levels = cfg.get("sensitivity", {}).get("load_factors", [1.00, 1.03])
    if quick:
        levels = levels[:1]
    keys = ("strict_mw", "strict_mw_screened", "strict_type", "strict_element", "strict_event", "strict_value",
            "attributable_mw", "attributable_mw_screened", "attr_type", "attr_element", "attr_event", "attr_value",
            "monotonic")
    rows, conf = [], []
    t0 = time.time()
    for lf in levels:
        g = loader()
        scale_load(g, lf)
        r, c = round0_limits(g, cfg, crit, pois, quick, tag=f"sensitivity x{lf:.2f}")
        rows += [{"load_factor": lf, **x} for x in r]
        conf += [{"load_factor": lf, **x} for x in c]
    pd.DataFrame(conf).round(5).to_csv(out / "sensitivity_confirmations.csv", index=False)
    for p in (main_ll or {}).get("pois", []):
        st = p["stages"][0]
        rows.append({"load_factor": cfg["study_case"]["load_factor"], "poi": p["poi"]["key"],
                     **{k: st.get(k) for k in keys}})
    df = pd.DataFrame(rows).sort_values(["poi", "load_factor"])
    df.round(5).to_csv(out / "load_sensitivity.csv", index=False)
    return {"rows": df.to_dict("records"), "runtime_s": time.time() - t0}


def run_study(cfg_path: Path, out: Path, quick: bool = False,
              stages=("base", "n1", "large_load", "gen", "sensitivity")) -> dict:
    cfg = json.loads(Path(cfg_path).read_text())
    crit = DEFAULT
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    summary: dict = {"tool_version": __version__, "quick": quick,
                     "case": {"name": cfg["case"], "url": CASE_URL, "sha256": CASE_SHA256, "doi": CASE_DOI},
                     "criteria": crit.as_dict()}
    sc, base = base_case_stage(cfg, crit, out)
    summary["validation"] = base["validation"]
    summary["study_case"] = base["study_case"]
    summary["study_case_note"] = cfg["study_case"]["note"]
    print("base case done", flush=True)
    previous = json.loads((out / "summary.json").read_text()) if (out / "summary.json").exists() else {}
    if "n1" in stages:
        summary["n1"] = n1_stage(sc, cfg, crit, out, quick)["summary"]
        write_json(out / "summary.json", {**previous, **summary})
        print("N-1 done", flush=True)
    elif "n1" in previous:
        summary["n1"] = previous["n1"]
    if "large_load" in stages:
        ref_p1 = pd.read_csv(out / "n1_violations.csv")
        ref_p1["element"] = ref_p1["element"].fillna("")
        summary["large_load"] = large_load_stage(sc, cfg, crit, out, base["p0_violations"], ref_p1, quick)
        write_json(out / "summary.json", {**previous, **summary})
    elif "large_load" in previous:
        summary["large_load"] = previous["large_load"]
    if "gen" in stages:
        summary["gen_interconnect"] = gen_stage(sc, cfg, crit, out, quick)
    elif "gen_interconnect" in previous:
        summary["gen_interconnect"] = previous["gen_interconnect"]
    if "sensitivity" in stages:
        summary["sensitivity"] = sensitivity_stage(cfg, crit, out, summary.get("large_load"), quick)
        write_json(out / "summary.json", {**previous, **summary})
    elif "sensitivity" in previous:
        summary["sensitivity"] = previous["sensitivity"]
    stage_time = sum(summary.get(k, {}).get(t, 0.0) or 0.0 for k, t in
                     (("n1", "ac_seconds"), ("n1", "dc_seconds"), ("large_load", "runtime_s"),
                      ("gen_interconnect", "runtime_s"), ("sensitivity", "runtime_s")))
    summary["runtime_s"] = stage_time
    summary["runtime_this_invocation_s"] = time.time() - t0
    write_json(out / "summary.json", summary)
    return summary
