"""Build report/STUDY_REPORT.md and figures from results/ (every number comes from results/)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tps.large_load import best_stage  # noqa: E402
from tps.plotting import make_all  # noqa: E402


def f(x, d=1):
    return "n/a" if x is None else f"{x:,.{d}f}"


def best_round(rounds: list[dict]) -> dict:
    """Round with the fewest attributable violations (an upgrade that made things worse is rejected)."""
    return min(rounds, key=lambda r: (r["n_attributable"], r["round"]))


def limit_text(st: dict) -> str:
    if not st.get("limit_type"):
        return "no limit reached"
    if st["limit_type"] == "diverged":
        return f"non-convergence for \"{st.get('limit_event')}\""
    v = st.get("limit_value")
    val = "" if v is None else (f" ({v:.1f}% of Rate A)" if st["limit_type"] == "thermal" else f" ({v:.3f} pu)")
    kind = {"thermal": "overload", "low_v": "low voltage", "high_v": "high voltage"}[st["limit_type"]]
    return f"{kind} on {st.get('limit_element')}{val} for \"{st.get('limit_event')}\""


def table(rows, cols, heads=None) -> str:
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


def build(res: Path, rep: Path) -> str:
    s = json.loads((res / "summary.json").read_text())
    figs = rep / "figures"
    make_all(res, figs)
    c, v, sp, n1 = s["criteria"], s["validation"], s["summer_peak"], s["n1"]
    ag = n1["dc_agreement"]
    ll = s.get("large_load", {})
    gi = s.get("gen_interconnect", {})
    L = []
    w = L.append
    w("# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid")
    w("")
    w("Steady-state reliability assessment with TPL-001-style P0/P1 events, a large-load (data-center) "
      "interconnection study and a solar + battery storage interconnection impact study.")
    w("")
    w("> Study system: ACTIVSg2000, a public, entirely synthetic 2000-bus test case on the footprint of Texas "
      "(Texas A&M Electric Grid Test Case Repository, CC BY 4.0). It does not represent the actual ERCOT grid; "
      "no ERCOT or utility data are used. Criteria and ratings are stated assumptions. Tool: pandapower (AC Newton-Raphson).")
    w("")
    # ---------------- executive summary
    w("## 1. Executive summary")
    w("")
    w(f"* **Base case.** The published case solves and reproduces the published voltage solution "
      f"(median |dV| = {v['vm_abs_err_vs_published_median']:.5f} pu). The summer-peak study case "
      f"(loads x{sp['load_factor']:.2f}) carries {f(sp['sp_load_mw'], 0)} MW of load with "
      f"{f(sp['sp_losses_mw'], 0)} MW of losses ({sp['loss_pct_of_load']:.2f}% of load); "
      f"P0 has {sp['p0_thermal_violations']} thermal and {sp['p0_voltage_violations']} voltage exceedances "
      f"(highest loading {sp['p0_max_loading_pct']:.1f}% of Rate A).")
    w(f"* **N-1 (P1).** {n1['events_ac_solved']:,} single-element events solved in full AC "
      f"({n1['branch_events']:,} branch, {n1['gen_events']} generator): "
      f"{n1['events_with_thermal_violation']} events with thermal violations, "
      f"{n1['events_with_voltage_violation']} with voltage violations, {n1['diverged']} non-convergent, "
      f"{n1['islanding_events']} island-forming (radial) outages. Highest post-contingency loading "
      f"{n1['max_post_ctg_loading_pct']:.1f}% of Rate A; lowest voltage {n1['min_post_ctg_vm_pu']:.3f} pu.")
    if ag["ac_thermal_events"]:
        cap = f"the DC flag set captures {100 * ag['recall_dc_flagged']:.0f}% of the AC thermal-violation events."
    else:
        cap = (f"no event overloads in AC, and the DC screen agrees ({ag['dc_over_limit_events']} DC over-limit events; "
               f"{ag['dc_flagged_events']} flagged for AC review, all confirmed within limits).")
    w(f"* **DC screening vs AC.** LODF/PTDF screening ranks the same events in {n1['dc_seconds']:.1f} s versus "
      f"{n1['ac_seconds']:.0f} s for full AC. Worst-loading correlation r = {ag['max_loading_pearson_r']:.3f}, "
      f"mean absolute difference {ag['max_loading_mae_pp']:.2f} percentage points; " + cap)
    for p in ll.get("pois", []):
        st = p["stages"]
        a, b = st[0], best_stage(st)
        w(f"* **Large load at {p['poi']['key'].replace('_', ' ')}** ({p['poi']['kv']:.0f} kV): "
          f"{f(a['max_mw'], 0)} MW on the existing network, limited by {limit_text(a)}; "
          f"{f(b['max_mw'], 0)} MW after {len(b['upgrades'])} tested upgrade(s).")
    if gi:
        r0 = gi["rounds"][0]
        rl = best_round(gi["rounds"])
        t0 = pd.DataFrame(r0["table"])
        w(f"* **Solar + BESS at {gi['poi']['key'].replace('_', ' ')}** ({gi['plant']['solar_mw']} MW solar + "
          f"{gi['plant']['bess_mw']} MW BESS): {r0['n_attributable']} attributable violations across "
          f"{len(t0)} dispatch scenarios on the existing network; {rl['n_attributable']} after "
          f"{len(rl['upgrades'])} tested upgrade(s). Short-circuit ratio at the POI {t0.scr.iloc[0]:.1f}.")
    w("")
    w("![Study overview](figures/hero.png)")
    w("")
    # ---------------- system / assumptions
    w("## 2. Study system and data")
    w("")
    w(table([{"k": "Case", "v": "ACTIVSg2000 (synthetic, Texas footprint), MATPOWER format"},
             {"k": "Source", "v": f"`{s['case']['url']}`"},
             {"k": "SHA-256", "v": f"`{s['case']['sha256']}`"},
             {"k": "Buses / lines / transformers", "v": f"{v['buses']} / {v['lines']} / {v['transformers']}"},
             {"k": "Generators in service / total", "v": f"{v['generators_in_service']} / {v['generators_total']} (+{v['renewable_sgens']} static renewable units)"},
             {"k": "Loads", "v": v["loads"]},
             {"k": "Voltage levels (kV)", "v": ", ".join(f"{k:g}" for k in v["kv_levels"])},
             {"k": "Published case load / generation / losses (MW)",
              "v": f"{f(v['published']['load_mw'], 1)} / {f(v['published']['gen_mw'], 1)} / {f(v['published']['losses_mw'], 1)}"}],
            ["k", "v"], ["Item", "Value"]))
    w("")
    w("Licence and credit: ACTIVSg2000 by A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, "
      "CC BY 4.0; reference: Birchfield et al., \"Grid Structural Characteristics as Validation Criteria for "
      "Synthetic Networks,\" IEEE Trans. Power Systems 32(4), 2017. pandapower: BSD-3-Clause.")
    w("")
    w("## 3. Study criteria and assumptions")
    w("")
    w(table([
        {"a": "P0 thermal limit", "b": f"{c['normal_rating_pct']:.0f}% of Rate A (normal rating)"},
        {"a": "P1 thermal limit", "b": f"{c['emergency_rating_pct']:.0f}% of Rate B; Rate B assumed = {c['rate_b_factor']:.2f} x Rate A (the case has no Rate B)"},
        {"a": "Loading measure", "b": "larger of the from-end and to-end apparent power (MVA) / rating"},
        {"a": "P0 voltage range", "b": f"{c['v_min_normal']:.2f} - {c['v_max_normal']:.2f} pu"},
        {"a": "P1 voltage range", "b": f"{c['v_min_emergency']:.2f} - {c['v_max_emergency']:.2f} pu"},
        {"a": "Monitored elements", "b": f"buses and branches >= {c['monitor_kv']:.0f} kV ({sp['monitored_buses']} buses, {sp['monitored_branches']} branches)"},
        {"a": "P1 events", "b": "every in-service branch (line or transformer) and every in-service generator above 1 MW; the slack unit and its radial connection are excluded"},
        {"a": "Island-forming outages", "b": "de-energised island removed; its load reported as consequential load loss; its generation redispatched"},
        {"a": "Non-convergence", "b": "warm start, then DC start, then flat start; still failing = reported as non-convergent (potential voltage instability)"},
        {"a": "Generator response", "b": "lost or added MW shared by in-service units in proportion to Pmax within Pmin/Pmax; slack absorbs residual and losses"},
        {"a": "Reactive limits", "b": "generator Q limits enforced (PV to PQ switching)"},
        {"a": "Project attribution", "b": f"new violation, or pre-existing violation worsened by > {c['worsen_loading_pp']:.0f} pp loading / > {c['worsen_voltage_pu']:.2f} pu; new voltage violations counted beyond {c['new_voltage_margin_pu']:.3f} pu of the limit"},
    ], ["a", "b"], ["Criterion", "Value"]))
    w("")
    w("These criteria are modelled on typical planning criteria and the NERC TPL-001 event categories. "
      "They are study assumptions, not any planning authority's criteria.")
    w("")
    # ---------------- base case
    w("## 4. Study case and base-case (P0) results")
    w("")
    w(f"Summer-peak study case: {s.get('summer_peak_note', 'published loads scaled')} "
      f"Load factor {sp['load_factor']:.2f}; the {f(sp['sp_load_mw'] - v['published']['load_mw'], 0)} MW increase "
      f"is redispatched (unplaced: {f(sp['unplaced_mw'], 1)} MW). Remaining upward headroom on committed units: "
      f"{f(sp['headroom_up_mw'], 0)} MW.")
    w("")
    w(table([
        {"m": "Load (MW / Mvar)", "x": f"{f(sp['sp_load_mw'], 1)} / {f(sp['sp_load_mvar'], 1)}"},
        {"m": "Generation (MW)", "x": f(sp["sp_gen_mw"], 1)},
        {"m": "Losses (MW, % of load)", "x": f"{f(sp['sp_losses_mw'], 1)} ({sp['loss_pct_of_load']:.2f}%)"},
        {"m": "Power-balance mismatch (MW)", "x": f"{sp['sp_mismatch_mw']:.2e}"},
        {"m": "Monitored voltage min / mean / max (pu)", "x": f"{sp['vmin_pu']:.4f} / {sp['vmean_pu']:.4f} / {sp['vmax_pu']:.4f}"},
        {"m": "Highest branch loading", "x": f"{sp['p0_max_loading_pct']:.1f}% of Rate A ({sp['p0_worst_branch']})"},
        {"m": "P0 thermal / voltage exceedances", "x": f"{sp['p0_thermal_violations']} / {sp['p0_voltage_violations']}"},
    ], ["m", "x"], ["Quantity", "Summer peak"]))
    w("")
    p0 = pd.read_csv(res / "p0_violations.csv") if (res / "p0_violations.csv").stat().st_size > 2 else pd.DataFrame()
    if len(p0):
        w("P0 exceedances (pre-existing in the study case; used as the reference for project attribution):")
        w("")
        w(table(p0.assign(value=p0.value.round(4)).to_dict("records"), ["vtype", "element", "value", "limit"],
                ["Type", "Element", "Value", "Limit"]))
        w("")
    w(f"Case validation: re-solving the published case gives median / 95th-percentile / max |dV| of "
      f"{v['vm_abs_err_vs_published_median']:.5f} / {v['vm_abs_err_vs_published_p95']:.4f} / "
      f"{v['vm_abs_err_vs_published_max']:.4f} pu against the voltages stored in the case file "
      f"(95th-percentile angle difference {v['va_abs_err_vs_published_p95_deg']:.3f} deg).")
    w("")
    w("![Base case](figures/base_case.png)")
    w("")
    # ---------------- N-1
    w("## 5. Contingency analysis (P1)")
    w("")
    w(table([
        {"m": "P1 events defined / solved in AC", "x": f"{n1['events_total']:,} / {n1['events_ac_solved']:,}"},
        {"m": "Branch / generator events", "x": f"{n1['branch_events']:,} / {n1['gen_events']}"},
        {"m": "Converged / non-convergent", "x": f"{n1['converged']:,} / {n1['diverged']}"},
        {"m": "Island-forming outages (with load loss)", "x": f"{n1['islanding_events']} ({n1['islanding_events_with_load_loss']})"},
        {"m": "Largest consequential load loss (MW)", "x": f(n1["islanding_load_loss_mw_max"], 1)},
        {"m": "Events with thermal violations", "x": n1["events_with_thermal_violation"]},
        {"m": "Events with voltage violations", "x": n1["events_with_voltage_violation"]},
        {"m": "Thermal / low-V / high-V violations", "x": f"{n1['thermal_violations']} / {n1['low_voltage_violations']} / {n1['high_voltage_violations']}"},
        {"m": "Distinct overloaded elements", "x": n1["overloaded_elements"]},
        {"m": "Highest post-contingency loading", "x": f"{n1['max_post_ctg_loading_pct']:.1f}% of Rate A"},
        {"m": "Lowest post-contingency voltage", "x": f"{n1['min_post_ctg_vm_pu']:.3f} pu"},
        {"m": "AC solve time", "x": f"{n1['ac_seconds']:.0f} s ({n1['ac_ms_per_event']:.0f} ms per event)"},
    ], ["m", "x"], ["Result", "Value"]))
    w("")
    w("Worst events by post-contingency loading:")
    w("")
    rows = [{**e, "max_loading_pct": f"{e['max_loading_pct']:.1f}", "vmin": f"{e['vmin']:.3f}"} for e in n1["worst_events"][:12]]
    w(table(rows, ["label", "max_loading_pct", "worst_branch", "vmin", "n_thermal", "n_voltage"],
            ["Event", "Max loading (% Rate A)", "Most loaded element", "Vmin (pu)", "Thermal", "Voltage"]))
    w("")
    viol = pd.read_csv(res / "n1_violations.csv") if (res / "n1_violations.csv").stat().st_size > 2 else pd.DataFrame()
    if len(viol):
        w(f"<details><summary>P1 violation table (all {len(viol)} violations)</summary>")
        w("")
        vv = viol.copy()
        vv["value"] = vv.value.map(lambda x: "" if pd.isna(x) else f"{x:.3f}")
        vv["limit"] = vv.limit.map(lambda x: "" if pd.isna(x) else f"{x:.2f}")
        vv["element"] = vv.element.fillna("(no solution)")
        w(table(vv.to_dict("records"), ["label", "vtype", "element", "value", "limit"],
                ["Event", "Type", "Element", "Value", "Limit"]))
        w("")
        w("</details>")
        w("")
    if len(viol):
        kv = sorted({float(e.split("(")[-1].split(" kV")[0]) for e in viol.element.dropna() if " kV)" in e})
        w(f"Mitigation notes for the base-case P1 results: the voltage violations are at {', '.join(f'{k:g}' for k in kv)} kV buses; "
          "low-voltage cases are candidates for local reactive support (shunt capacitors) or a second source, high-voltage "
          "cases for reactors or capacitor switching, and the non-convergent events are flagged for a detailed "
          "voltage-stability (PV/QV) review. These pre-existing conditions are the reference against which both projects are measured.")
    w("")
    w("![Worst P1 events](figures/n1_worst.png)")
    w("")
    w("### DC (PTDF/LODF) screening compared with full AC")
    w("")
    rec = ", ".join(f"top {k}: {100 * x:.0f}%" for k, x in ag["recall_top_n"].items())
    w(table([
        {"m": "Events compared (converged, non-islanding)", "x": f"{ag['events_compared']:,}"},
        {"m": "AC thermal-violation events / DC over-limit events", "x": f"{ag['ac_thermal_events']} / {ag['dc_over_limit_events']}"},
        {"m": "DC-flagged events (>= {0:.0f}% of limit)".format(c['dc_flag_pct']), "x": ag["dc_flagged_events"]},
        {"m": "Recall of AC thermal events: DC over limit / DC flagged", "x": (f"{100 * ag['recall_dc_over_limit']:.0f}% / {100 * ag['recall_dc_flagged']:.0f}%" if ag["ac_thermal_events"] else "no AC thermal events to recall")},
        {"m": "Recall within DC top-N ranking", "x": rec if ag["ac_thermal_events"] else "n/a"},
        {"m": "Worst-loading Pearson r / MAE", "x": f"{ag['max_loading_pearson_r']:.3f} / {ag['max_loading_mae_pp']:.2f} pp"},
        {"m": "Branch-flow points compared", "x": f"{ag.get('flow_points', 0):,}"},
        {"m": "Flow MAE / 95th pct abs error / R^2", "x": f"{ag.get('flow_mae_mw', float('nan')):.2f} MW / {ag.get('flow_p95_abs_err_mw', float('nan')):.2f} MW / {ag.get('flow_r2', float('nan')):.6f}"},
        {"m": "Screening time vs AC time", "x": f"{n1['dc_seconds']:.1f} s vs {n1['ac_seconds']:.0f} s"},
    ], ["m", "x"], ["Statistic", "Value"]))
    w("")
    w("The linear screen is applied to the solved AC base case (base Mvar held constant), so it captures "
      "active-power redistribution well; voltage violations and non-convergence are AC phenomena that the "
      "DC screen does not see, which is why the study keeps a full AC check on every screened event set.")
    w("")
    w("![DC vs AC](figures/dc_vs_ac.png)")
    w("")
    # ---------------- large load
    if ll:
        a = ll["assumptions"]
        w("## 6. Large-load (data-center) interconnection study")
        w("")
        w(f"A constant-power load at {a['pf']:.2f} power factor (lagging) is added at each candidate POI in "
          f"{a['step_mw']:.0f} MW steps up to {a['max_mw']:.0f} MW. Each step is redispatched and solved for P0 and "
          f"for a screened P1 set (DC-flagged events, DC top-{a['top_n']}, all branch outages within "
          f"{a['hops']} buses of the POI, and every event that violated pre-project) in full AC. "
          "The maximum load is the last step with no violation attributable to the load. The governing "
          "violation selects the next upgrade: reconductor (Rate A x1.5, R x0.7, assumed) for a line on first "
          "overload, a second circuit / parallel transformer after that, and a 150 Mvar shunt capacitor for "
          "low voltage or non-convergence.")
        w("")
        for p in ll["pois"]:
            w(f"### POI {p['poi']['key'].replace('_', ' ')}: {p['poi']['name']} ({p['poi']['kv']:.0f} kV, {p['poi'].get('region', '')})")
            w("")
            rows = []
            for st in p["stages"]:
                rows.append({"r": st["round"], "u": "; ".join(st["upgrades"]) or "existing network",
                             "m": f(st["max_mw"], 0),
                             "l": (f"{limit_text(st)} at {f(st.get('limit_mw'), 0)} MW")
                             if st.get("limit_type") else f"no limit reached up to {f(a['max_mw'], 0)} MW"})
            w(table(rows, ["r", "u", "m", "l"], ["Round", "Network", "Max load (MW)", "Limiting violation"]))
            w("")
        w("![Large-load capacity by upgrade round](figures/large_load_curves.png)")
        w("")
    # ---------------- gen
    if gi:
        w("## 7. Solar + BESS interconnection impact study")
        w("")
        pl = gi["plant"]
        w(f"Project: {pl['solar_mw']} MW solar PV + {pl['bess_mw']} MW battery storage behind one POI at "
          f"{gi['poi']['name']} ({gi['poi']['kv']:.0f} kV, {gi['poi'].get('region', '')}). The plant regulates the POI "
          f"voltage to its pre-project value within +/-{pl['pf']:.2f} power factor at "
          f"{pl['solar_mw'] + pl['bess_mw']} MW (assumed reactive capability). Its output displaces other units by "
          "participation-factor redispatch. Each scenario is compared with the same case without the project, on "
          "the same screened P1 event set (both cases' DC screens, outages within three buses of the POI, loss of the plant).")
        w("")
        w(table([{"k": sc["key"], "d": sc["desc"]} for sc in gi["scenarios"]], ["k", "d"], ["Scenario", "Dispatch"]))
        w("")
        for rd in gi["rounds"]:
            t = pd.DataFrame(rd["table"])
            w(f"**Round {rd['round']}** - network: {'; '.join(rd['upgrades']) or 'existing'}; attributable violations: {rd['n_attributable']}")
            w("")
            def g(x, d):
                return "P0 first" if pd.isna(x) else f"{x:.{d}f}"
            rows = [{"s": r.scenario, "p": f"{r.plant_mw:.0f}", "q": f"{r.plant_q_mvar:.0f}",
                     "a": g(r.p1_max_loading_pre, 1), "b": g(r.p1_max_loading_post, 1),
                     "v": f"{r.poi_vm_post:.3f}", "vm": f"{g(r.p1_vmin_pre, 3)} / {g(r.p1_vmin_post, 3)}",
                     "n": f"{r.n_att_thermal} / {r.n_att_voltage} / {r.n_att_diverged}", "e": r.events_run}
                    for r in t.itertuples()]
            w(table(rows, ["s", "p", "q", "a", "b", "v", "vm", "n", "e"],
                    ["Scenario", "Plant MW", "Plant Mvar", "P1 max load pre (%)", "P1 max load post (%)",
                     "POI V (pu)", "P1 Vmin pre / post", "Attrib. thermal / V / div.", "Events"]))
            w("")
            if rd["violations"]:
                vt = pd.DataFrame(rd["violations"])
                vt["value"] = vt.value.map(lambda x: "" if pd.isna(x) else f"{x:.3f}")
                vt["ref_value"] = vt.ref_value.map(lambda x: "new" if pd.isna(x) else f"{x:.3f}")
                w(table(vt.to_dict("records"), ["scenario", "label", "vtype", "element", "value", "ref_value"],
                        ["Scenario", "Event", "Type", "Element", "With project", "Without project"]))
                w("")
        b = best_round(gi["rounds"])
        rejected = [rd for rd in gi["rounds"] if rd["round"] > b["round"]]
        w(f"Recommended mitigation set (round {b['round']}): {'; '.join(b['upgrades']) or 'none'}; "
          f"{b['n_attributable']} attributable violation(s) remain.")
        for rd in rejected:
            new = rd["upgrades"][len(b["upgrades"]):]
            w(f"Tested and rejected: {'; '.join(new)} (attributable violations rose to {rd['n_attributable']}).")
        if b["violations"]:
            w("")
            w("Remaining attributable violation(s) with the recommended set:")
            w("")
            vt = pd.DataFrame(b["violations"])
            vt["value"] = vt.value.map(lambda x: "" if pd.isna(x) else f"{x:.3f}")
            w(table(vt.to_dict("records"), ["scenario", "label", "vtype", "element", "value", "limit"],
                    ["Scenario", "Event", "Type", "Element", "Value", "Limit"]))
        w("")
        t0 = pd.DataFrame(gi["rounds"][0]["table"]).iloc[0]
        w("### Short-circuit contribution")
        w("")
        w(f"Method: Thevenin impedance from the network admittance matrix with synchronous units as "
          f"x''d = 0.20 pu on their MVA base (assumed), loads neglected, voltage factor c = 1.10 (IEC 60909 style); "
          f"the inverter-based plant is a current source at 1.2 x rated current (assumed).")
        w("")
        w(table([{"m": "Grid fault level at POI (MVA)", "x": f(t0.sk_mva_pre, 0)},
                 {"m": "Three-phase fault current without project (kA)", "x": f"{t0.ik_ka_pre:.2f}"},
                 {"m": "Plant contribution (kA)", "x": f"{t0.ik_ka_ibr:.2f}"},
                 {"m": "Fault current with project (kA)", "x": f"{t0.ik_ka_post:.2f}"},
                 {"m": "Short-circuit ratio (fault MVA / plant MW)", "x": f"{t0.scr:.1f}"}], ["m", "x"], ["Quantity", "Value"]))
        w("")
        w("![Solar + BESS](figures/gen_interconnect.png)")
        w("")
    # ---------------- conclusions
    w("## 8. Conclusions")
    w("")
    w(f"* The summer-peak study case is P0-secure thermally (highest loading {sp['p0_max_loading_pct']:.1f}% of Rate A); "
      f"P1 analysis of {n1['events_ac_solved']:,} events finds {n1['events_with_thermal_violation']} thermal-violation events, "
      f"{n1['events_with_voltage_violation']} voltage-violation events and {n1['diverged']} non-convergent events.")
    w(f"* Linear PTDF/LODF screening tracks the AC worst loading with r = {ag['max_loading_pearson_r']:.3f} "
      f"(MAE {ag['max_loading_mae_pp']:.2f} pp) at about 1/{n1['ac_seconds'] / max(n1['dc_seconds'], 1e-9):.0f} of the AC time, "
      "supporting DC ranking + AC verification for the repeated project studies; voltage and convergence problems still need AC.")
    for p in ll.get("pois", []):
        st = p["stages"]
        b = best_stage(st)
        w(f"* {p['poi']['key'].replace('_', ' ')}: {f(st[0]['max_mw'], 0)} MW of large load can connect on the existing network; "
          f"with {'; '.join(b['upgrades']) or 'no upgrades'} the tested limit is {f(b['max_mw'], 0)} MW.")
    if gi:
        rl = best_round(gi["rounds"])
        w(f"* The {gi['plant']['solar_mw']} MW solar + {gi['plant']['bess_mw']} MW BESS project produces "
          f"{gi['rounds'][0]['n_attributable']} attributable violations on the existing network and "
          f"{rl['n_attributable']} with {'; '.join(rl['upgrades']) or 'no upgrades'}.")
    w("")
    w("## 9. Scope and limitations")
    w("")
    w("* Public synthetic test case; no ERCOT, utility or market data. Ratings: case Rate A, assumed Rate B.")
    w("* Steady state only (no dynamics, transient stability, or EMT); P0/P1 events only (no P2-P7 multi-element events).")
    w("* Dispatch by participation factors, not security-constrained economic dispatch; no unit commitment changes.")
    w("* Upgrade options are tested electrically; costs, routing and outage scheduling are out of scope.")
    w("* Short-circuit values are a Thevenin estimate with assumed machine reactances, not a full IEC 60909 calculation.")
    w("")
    w("## Appendix A. Reproducibility")
    w("")
    w(f"Run `python scripts/run_study.py` then `python scripts/make_report.py`. Study runtime "
      f"{s['runtime_s'] / 60:.1f} min on a laptop. Per-event results: `results/n1_results.csv`; violations: "
      "`results/n1_violations.csv`; large-load search curves: `results/large_load_curve_*.csv`; solar + BESS "
      "tables: `results/gen_round*_table.csv`; all headline values: `results/summary.json`.")
    w("")
    text = "\n".join(L) + "\n"
    (rep / "STUDY_REPORT.md").write_text(text)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", default=str(ROOT / "results"))
    ap.add_argument("--report", default=str(ROOT / "report"))
    a = ap.parse_args()
    rep = Path(a.report)
    rep.mkdir(parents=True, exist_ok=True)
    build(Path(a.results), rep)
    print(f"wrote {rep / 'STUDY_REPORT.md'}")


if __name__ == "__main__":
    main()
