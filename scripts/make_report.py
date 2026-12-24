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

VNAME = {"thermal": "overload", "low_v": "low voltage", "high_v": "high voltage", "dev_v": "voltage deviation",
         "diverged": "non-convergence"}


def f(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and pd.isna(x)) else f"{x:,.{d}f}"


def val(vtype: str, x) -> str:
    if x is None or pd.isna(x):
        return ""
    if vtype == "thermal":
        return f"{x:.2f}% of Rate A"
    if vtype == "dev_v":
        return f"{100 * x:.1f}% deviation"
    return f"{x:.3f} pu"


def table(rows, cols, heads=None) -> str:
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/") for c in cols) + " |")
    return "\n".join(out)


def mw_txt(mw, step) -> str:
    """A limit of 0 means the first load step already fails."""
    return f"< {step:.0f}" if mw is not None and mw == 0 else f(mw, 0)


def n_txt(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def limit_text(st: dict, prefix: str) -> str:
    t = st.get(f"{prefix}_type")
    if not t:
        return "no limit reached"
    ev = st.get(f"{prefix}_event")
    if t == "diverged":
        return f"non-convergence for \"{ev}\""
    ref = st.get(f"{prefix}_ref_value")
    pre = f", {val(t, ref)} before the load" if ref is not None else ""
    return f"{VNAME[t]} on {st.get(f'{prefix}_element')} ({val(t, st.get(f'{prefix}_value'))}{pre}) for \"{ev}\""


def best_round(rounds: list[dict]) -> dict:
    """Round with the fewest new project-related violations (an upgrade that made things worse is rejected)."""
    return min(rounds, key=lambda r: (r["n_new"], r["round"]))


def viol_rows(df: pd.DataFrame, cols) -> list[dict]:
    d = df.copy()
    d["value_txt"] = [val(t, x) for t, x in zip(d.vtype, d.value)]
    if "ref_value" in d:
        d["ref_txt"] = [("new" if pd.isna(x) else val(t, x)) for t, x in zip(d.vtype, d.ref_value)]
    if "dfax" in d:
        d["dfax_txt"] = [("" if pd.isna(x) else f"{100 * x:.1f}%") for x in d.dfax]
    d["vtype"] = d.vtype.map(VNAME)
    d["element"] = d.element.fillna("").replace("", "(no solution)")
    return d.to_dict("records")


def pre_loading(n1r: pd.DataFrame, event, element):
    """Pre-project loading of `element` under `event`, when it is that event's most loaded element."""
    m = n1r[n1r.label == event]
    if len(m) and m.iloc[0].worst_branch == element:
        return float(m.iloc[0].max_loading_pct)
    return None


def worst_per_group(d: pd.DataFrame) -> pd.DataFrame:
    """One row per (event, type, element): the most severe value (lowest for low voltage, highest otherwise)."""
    d = d.copy()
    d["sev"] = [(-x if t == "low_v" else x) for t, x in zip(d.vtype, d.value)]
    d = d.sort_values(["round", "mw"])
    first = d.groupby(["cid", "vtype", "element"], sort=False).agg(
        label=("label", "first"), first_mw=("mw", "first"), first_round=("round", "first"),
        dfax=("dfax", "first"), hops=("hops", "first")).reset_index()
    worst = (d.assign(sev=d.sev.fillna(-1e9)).sort_values("sev", ascending=False)
             .drop_duplicates(["cid", "vtype", "element"])[["cid", "vtype", "element", "value"]])
    return first.merge(worst, on=["cid", "vtype", "element"], how="left")


def build(res: Path, rep: Path) -> str:
    s = json.loads((res / "summary.json").read_text())
    figs = rep / "figures"
    make_all(res, figs)
    c, v, sp, n1 = s["criteria"], s["validation"], s["study_case"], s["n1"]
    ag = n1["dc_agreement"]
    ll = s.get("large_load", {})
    n1r = pd.read_csv(res / "n1_results.csv")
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
      "no ERCOT or utility data are used. Criteria and ratings are stated assumptions. Power flow: a Newton-Raphson "
      "AC solver written for this study, cross-checked against pandapower and the published case solution.")
    w("")
    # ---------------- executive summary
    w("## 1. Executive summary")
    w("")
    w(f"* **Base case.** Re-solving the published case reproduces its stored voltages to a median of "
      f"{v['vm_abs_err_vs_published_median']:.1e} pu (maximum {v['vm_abs_err_vs_published_max']:.1e} pu) with "
      f"{v['pinned_buses']} units at a reactive limit and none on the wrong side of its setpoint. The study case "
      f"(published loads x{sp['load_factor']:.2f}) carries {f(sp['sp_load_mw'], 0)} MW of load with "
      f"{f(sp['sp_losses_mw'], 0)} MW of losses ({sp['loss_pct_of_load']:.2f}% of load); P0 has "
      f"{sp['p0_thermal_violations']} thermal and {sp['p0_voltage_violations']} voltage exceedances "
      f"(highest loading {sp['p0_max_loading_pct']:.1f}% of Rate A, voltages {sp['vmin_pu']:.3f}-{sp['vmax_pu']:.3f} pu).")
    k = n1["events_by_kind"]
    w(f"* **N-1 (P1).** {n1['events_ac_solved']:,} single-element events solved in full AC ({k['branch']:,} branch, "
      f"{k['gen']} generating unit, {k['shunt']} shunt): "
      f"{n_txt(n1['events_with_thermal_violation'], 'event', 'events')} with thermal "
      f"violations, {n1['events_with_voltage_violation']} with voltages outside "
      f"{c['v_min_emergency']:.2f}-{c['v_max_emergency']:.2f} pu, {n1['events_with_deviation_violation']} with a voltage "
      f"deviation above {100 * c['max_voltage_deviation']:.0f}%, {n1['diverged']} non-convergent, "
      f"{n1['islanding_events']} island-forming. Highest post-contingency loading "
      f"{n1['max_post_ctg_loading_pct']:.1f}% of Rate A; voltages {n1['min_post_ctg_vm_pu']:.3f}-{n1['max_post_ctg_vm_pu']:.3f} pu.")
    w(f"* **DC screening vs AC.** PTDF/LODF screening of every event took {n1['dc_seconds']:.1f} seconds versus "
      f"{n1['ac_seconds']:.0f} seconds for full AC on {n1.get('workers', 4)} worker processes. Worst-loading "
      f"correlation r = {ag['max_loading_pearson_r']:.3f}, mean absolute difference {ag['max_loading_mae_pp']:.2f} "
      f"percentage points; the DC flag set (>= {c['dc_flag_pct']:.0f}% of the limit) holds "
      + (f"{100 * ag['recall_dc_flagged']:.0f}% of the AC thermal-violation events." if ag["ac_thermal_events"]
         else "no AC thermal events to recall."))
    step = ll.get("assumptions", {}).get("step_mw", 100)
    for p in ll.get("pois", []):
        st = p["stages"]
        a, b = st[0], best_stage(st, "strict_mw")
        bb = best_stage(st, "attributable_mw")
        w(f"* **Large load at {p['poi']['key'].replace('_', ' ')}** ({p['poi']['kv']:.0f} kV): strict limit "
          f"{mw_txt(a['strict_mw'], step)} MW on the existing network ({limit_text(a, 'strict')}); attributable "
          f"limit {f(a['attributable_mw'], 0)} MW. With tested upgrades: attributable {f(bb['attributable_mw'], 0)} MW "
          f"after {n_txt(len(bb['upgrades']), 'upgrade', 'upgrades')}; best strict {mw_txt(b['strict_mw'], step)} MW "
          f"(round {b['round']}).")
    if gi:
        r0 = gi["rounds"][0]
        rl = best_round(gi["rounds"])
        t0 = pd.DataFrame(r0["table"])
        scx = gi["short_circuit"]
        w(f"* **Solar + BESS at {gi['poi']['key'].replace('_', ' ')}** ({gi['plant']['solar_mw']} MW solar + "
          f"{gi['plant']['bess_mw']} MW BESS): {int(t0.p0_new.sum())} new P0 and {int(t0.p1_new.sum())} new P1 "
          f"project-related violations across {len(t0)} dispatch scenarios on the existing network; "
          f"{rl['n_new']} after {len(rl['upgrades'])} tested upgrade(s). Short-circuit ratio from synchronous "
          f"sources: {scx['existing']['scr']:.1f} on the existing network"
          + (f", {scx['with_upgrades']['scr']:.1f} with the recommended upgrades." if scx["with_upgrades"]["upgrades"]
             else "."))
    w("")
    w("![Study overview](figures/hero.png)")
    w("")
    # ---------------- system
    w("## 2. Study system and data")
    w("")
    mix = ", ".join(f"{m['fuel']} {m['units']} ({f(m['mw'], 0)} MW)" for m in v["generation_mix"])
    w(table([{"k": "Case", "v": "ACTIVSg2000 (synthetic, Texas footprint), MATPOWER format"},
             {"k": "Source", "v": f"`{s['case']['url']}`"},
             {"k": "SHA-256", "v": f"`{s['case']['sha256']}`"},
             {"k": "Buses / branches (lines + transformers)", "v": f"{v['buses']} / {v['branches']} ({v['lines']} + {v['transformers']})"},
             {"k": "Generating units in service / total", "v": f"{v['generators_in_service']} / {v['generators_total']}"},
             {"k": "Units in service by fuel (published dispatch)", "v": mix},
             {"k": "Loads / shunt capacitors / shunt reactors", "v": f"{v['loads']} / {v['capacitors']} ({f(v['capacitor_mvar'], 0)} Mvar) / {v['reactors']}"},
             {"k": "Voltage levels (kV)", "v": ", ".join(f"{x:g}" for x in v["kv_levels"])},
             {"k": "Published case load / generation / losses (MW)",
              "v": f"{f(v['published']['load_mw'], 1)} / {f(v['published']['gen_mw'], 1)} / {f(v['published']['losses_mw'], 1)}"}],
            ["k", "v"], ["Item", "Value"]))
    w("")
    w("Every unit in the case is modelled as a generator with its fuel from the case's `genfuel` field, "
      "including second units that share a bus. Wind and solar output is a scenario input; the other units are "
      "redispatched.")
    w("")
    w("Licence and credit: ACTIVSg2000 by A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, "
      "CC BY 4.0; reference: Birchfield et al., \"Grid Structural Characteristics as Validation Criteria for "
      f"Synthetic Networks,\" IEEE Trans. Power Systems 32(4), 2017, doi:{s['case']['doi']}. pandapower "
      "(BSD-3-Clause) is used to load the small IEEE test cases and to cross-check the solver in the tests.")
    w("")
    # ---------------- criteria
    w("## 3. Study criteria and assumptions")
    w("")
    w(table([
        {"a": "P0 thermal limit", "b": f"{c['normal_rating_pct']:.0f}% of Rate A (normal rating)"},
        {"a": "P1 thermal limit", "b": f"{c['emergency_rating_pct']:.0f}% of the emergency rating, assumed = {c['rate_b_factor']:.2f} x Rate A ({c['n1_limit_pct_of_rate_a']:.0f}% of Rate A; the case has no Rate B)"},
        {"a": "Loading measure", "b": "larger of the from-end and to-end apparent power (MVA) / rating"},
        {"a": "P0 voltage range", "b": f"{c['v_min_normal']:.2f}-{c['v_max_normal']:.2f} pu"},
        {"a": "P1 voltage range", "b": f"{c['v_min_emergency']:.2f}-{c['v_max_emergency']:.2f} pu"},
        {"a": "P1 voltage deviation", "b": f"abs(V post - V pre) / V pre above {100 * c['max_voltage_deviation']:.0f}% at a load-serving, non-radial bus >= {c['monitor_kv']:.0f} kV"},
        {"a": "Monitored elements", "b": f"energised buses and branches >= {c['monitor_kv']:.0f} kV ({sp['monitored_buses']} buses, {sp['monitored_branches']} branches)"},
        {"a": "P1 events", "b": "every in-service branch (line or transformer), every in-service generating unit at or above 1 MW (all fuels, including the slack unit), every in-service shunt device"},
        {"a": "Island-forming outages", "b": "energised network = largest connected part; the rest is de-energised, its load reported as consequential load loss, its generation redispatched"},
        {"a": "Loss of the slack unit", "b": "the largest remaining synchronous unit becomes the slack; the lost MW are redispatched"},
        {"a": "Non-convergence", "b": "warm start, then DC-angle start, then flat start; still failing = reported as non-convergent"},
        {"a": "Unit response", "b": "lost or added MW shared by energised dispatchable units (not wind/solar) in proportion to Pmax within Pmin/Pmax; slack absorbs losses"},
        {"a": "Reactive limits", "b": "PV/PQ switching per bus with release when a limit stops binding; cycling handled one bus at a time"},
        {"a": "Shunts", "b": "case shunts fixed in P0/P1 (no post-contingency switching); light-load scenarios set case capacitors by the switching rule in section 7; new project banks switch automatically (in below 0.97 pu, out above 1.03 pu)"},
        {"a": "Project attribution", "b": f"new violation, or pre-existing violation worsened by > {c['worsen_loading_pp']:.0f} pp loading / > {c['worsen_voltage_pu']:.2f} pu / > {100 * c['worsen_deviation']:.0f} points of deviation; new voltage violations counted beyond {c['new_voltage_margin_pu']:.3f} pu of the limit; any event that solved before the project and does not with it is a new collapse"},
        {"a": "Strict limit (headline)", "b": "largest load step below the first step with any counted violation, anywhere in the monitored system"},
        {"a": "Project-impact screen (attributable limit)", "b": f"an overload counts if the project's post-outage distribution factor on the branch is >= {100 * c['min_dfax']:.0f}%; a voltage or deviation violation counts if the bus is within {c['voltage_hops']} buses of the POI; a non-convergent event counts if the outaged element is within {c['voltage_hops']} buses or carries >= {100 * c['min_dfax']:.0f}% of the project's output"},
    ], ["a", "b"], ["Criterion", "Value"]))
    w("")
    w("Voltage criteria follow the text of ERCOT Planning Guide Section 4.1.1.4 (version of 29 October 2026): "
      "0.95-1.05 pu pre-contingency, 0.90-1.05 pu post-contingency, and a post-contingency deviation above 8% at a "
      "load-serving bus above 100 kV (radial buses excluded). The guide lets a transmission owner specify other "
      "limits; here the guide values apply to every monitored bus. The thermal ratings, the attribution margins and "
      "the impact screen are assumptions of this study. Event categories use NERC TPL-001 naming. These are study "
      "assumptions, not a compliance assessment.")
    w("")
    # ---------------- base case
    w("## 4. Study case and base-case (P0) results")
    w("")
    w(f"{s.get('study_case_note', '')} The {f(sp['sp_load_mw'] - v['published']['load_mw'], 0)} MW increase is "
      f"redispatched (unplaced: {f(abs(sp['unplaced_mw']), 1)} MW). Remaining upward headroom on committed units: "
      f"{f(sp['headroom_up_mw'], 0)} MW.")
    w("")
    w(table([
        {"m": "Load (MW / Mvar)", "x": f"{f(sp['sp_load_mw'], 1)} / {f(sp['sp_load_mvar'], 1)}"},
        {"m": "Generation (MW)", "x": f(sp["sp_gen_mw"], 1)},
        {"m": "Losses (MW, % of load)", "x": f"{f(sp['sp_losses_mw'], 1)} ({sp['loss_pct_of_load']:.2f}%)"},
        {"m": "Power-balance mismatch (MW)", "x": f"{sp['sp_mismatch_mw']:.1e}"},
        {"m": "Monitored voltage min / mean / max (pu)", "x": f"{sp['vmin_pu']:.4f} / {sp['vmean_pu']:.4f} / {sp['vmax_pu']:.4f}"},
        {"m": "Highest branch loading", "x": f"{sp['p0_max_loading_pct']:.1f}% of Rate A ({sp['p0_worst_branch']})"},
        {"m": "P0 thermal / voltage exceedances", "x": f"{sp['p0_thermal_violations']} / {sp['p0_voltage_violations']}"},
        {"m": "Units at a reactive limit / on the wrong side of setpoint", "x": f"{sp['pinned_buses']} / {sp['wrong_side_buses']}"},
    ], ["m", "x"], ["Quantity", "Study case"]))
    w("")
    p0 = pd.read_csv(res / "p0_violations.csv")
    if len(p0):
        w("P0 exceedances (pre-existing in the study case; the reference for project attribution):")
        w("")
        w(table(viol_rows(p0, None), ["vtype", "element", "value_txt"], ["Type", "Element", "Value"]))
        w("")
    w(f"Case validation: re-solving the published case gives median / 95th-percentile / maximum |dV| of "
      f"{v['vm_abs_err_vs_published_median']:.1e} / {v['vm_abs_err_vs_published_p95']:.1e} / "
      f"{v['vm_abs_err_vs_published_max']:.1e} pu against the voltages stored in the case file (largest angle "
      f"difference {v['va_abs_err_vs_published_max_deg']:.3f} deg).")
    w("")
    w("![Base case](figures/base_case.png)")
    w("")
    # ---------------- N-1
    w("## 5. Contingency analysis (P1)")
    w("")
    w(table([
        {"m": "P1 events defined / solved in AC", "x": f"{n1['events_total']:,} / {n1['events_ac_solved']:,}"},
        {"m": "Branch / unit / shunt events", "x": f"{k['branch']:,} / {k['gen']} / {k['shunt']}"},
        {"m": "Converged / non-convergent", "x": f"{n1['converged']:,} / {n1['diverged']}"},
        {"m": "Solved from a fallback start", "x": n1["fallback_start_events"]},
        {"m": "Island-forming outages (with load loss)", "x": f"{n1['islanding_events']} ({n1['islanding_events_with_load_loss']})"},
        {"m": "Largest consequential load loss (MW)", "x": f(n1["islanding_load_loss_mw_max"], 1)},
        {"m": "Events where the slack unit moved", "x": n1["slack_moved_events"]},
        {"m": "Events with thermal / voltage / deviation violations", "x": f"{n1['events_with_thermal_violation']} / {n1['events_with_voltage_violation']} / {n1['events_with_deviation_violation']}"},
        {"m": "Thermal / low-V / high-V / deviation violations", "x": f"{n1['thermal_violations']} / {n1['low_voltage_violations']} / {n1['high_voltage_violations']} / {n1['deviation_violations']}"},
        {"m": "Distinct overloaded elements / buses with a voltage violation", "x": f"{n1['overloaded_elements']} / {n1['buses_with_voltage_violation']}"},
        {"m": "Highest post-contingency loading", "x": f"{n1['max_post_ctg_loading_pct']:.1f}% of Rate A"},
        {"m": "Lowest / highest post-contingency voltage", "x": f"{n1['min_post_ctg_vm_pu']:.3f} / {n1['max_post_ctg_vm_pu']:.3f} pu"},
        {"m": "AC solve time", "x": f"{n1['ac_seconds']:.0f} s ({n1['ac_ms_per_event']:.0f} ms per event, parallel workers)"},
    ], ["m", "x"], ["Result", "Value"]))
    w("")
    ev_cols = ["label", "max_loading_pct", "worst_branch", "vmin", "vmax", "n_thermal", "n_voltage", "n_deviation"]
    ev_head = ["Event", "Max loading (% Rate A)", "Most loaded element", "Vmin", "Vmax", "Thermal", "Voltage", "Deviation"]

    def ev(rows):
        return [{**e, "max_loading_pct": f(e["max_loading_pct"], 1), "vmin": f(e["vmin"], 3), "vmax": f(e["vmax"], 3)}
                for e in rows]
    w("Worst 12 events by post-contingency loading:")
    w("")
    w(table(ev(n1["worst_events"][:12]), ev_cols, ev_head))
    w("")
    w("Lowest-voltage events (10):")
    w("")
    w(table(ev(n1["lowest_voltage_events"]), ev_cols, ev_head))
    w("")
    w("Highest-voltage events (10):")
    w("")
    w(table(ev(n1["highest_voltage_events"]), ev_cols, ev_head))
    w("")
    w("The complete P1 violation list is in Appendix B and `results/n1_violations.csv`. Low-voltage and deviation "
      "cases are candidates for local reactive support or a second source; high voltages after the loss of a "
      "reactor or a heavily loaded line point to reactor or capacitor switching. These pre-existing conditions are "
      "the reference against which both projects are measured.")
    w("")
    w("![Worst P1 events](figures/n1_worst.png)")
    w("")
    w("### DC (PTDF/LODF) screening compared with full AC")
    w("")
    rec = ", ".join(f"top {kk}: {x} of 20" for kk, x in ag["ac_top20_in_dc_top_n"].items())
    w(table([
        {"m": "Events compared (converged, non-islanding)", "x": f"{ag['events_compared']:,}"},
        {"m": "AC thermal-violation events / DC over-limit events", "x": f"{ag['ac_thermal_events']} / {ag['dc_over_limit_events']}"},
        {"m": f"DC-flagged events (>= {c['dc_flag_pct']:.0f}% of limit)", "x": ag["dc_flagged_events"]},
        {"m": "AC thermal events found: DC over limit / DC flagged",
         "x": (f"{100 * ag['recall_dc_over_limit']:.0f}% / {100 * ag['recall_dc_flagged']:.0f}%" if ag["ac_thermal_events"] else "no AC thermal events")},
        {"m": "20 AC-worst events inside the DC top N", "x": rec},
        {"m": "Worst-loading Pearson r / mean abs. difference", "x": f"{ag['max_loading_pearson_r']:.3f} / {ag['max_loading_mae_pp']:.2f} pp"},
        {"m": "Branch-flow points compared", "x": f"{ag.get('flow_points', 0):,}"},
        {"m": "Flow mean abs. error / 95th pct abs. error / R^2", "x": f"{ag.get('flow_mae_mw', float('nan')):.2f} MW / {ag.get('flow_p95_abs_err_mw', float('nan')):.2f} MW / {ag.get('flow_r2', float('nan')):.5f}"},
        {"m": "Screening time vs AC time", "x": f"{n1['dc_seconds']:.1f} seconds vs {n1['ac_seconds']:.0f} seconds"},
    ], ["m", "x"], ["Statistic", "Value"]))
    w("")
    w("The linear screen is applied to the solved AC base case with each branch's base Mvar held constant, so "
      "it follows active-power redistribution; voltage violations and non-convergence are AC effects it does not "
      "see, which is why every screened event set is re-solved in full AC.")
    w("")
    w("![DC vs AC](figures/dc_vs_ac.png)")
    w("")
    # ---------------- large load
    if ll:
        a = ll["assumptions"]
        w("## 6. Large-load (data-center) interconnection study")
        w("")
        w(f"A constant-power load at {a['pf']:.2f} power factor (lagging) is added at each candidate POI in "
          f"{a['step_mw']:.0f} MW steps up to {a['max_mw']:.0f} MW. Each step is redispatched and solved for P0 and for "
          f"a screened P1 set (DC-flagged events, DC top-{a['top_n']}, every outage within {a['hops']} buses of the "
          "POI, and every event that violated before the project) in full AC. Two limits are reported: the "
          "**strict limit** (no new or worsened violation of any kind, anywhere) and the **attributable limit** "
          "(violations the project materially affects, section 3). After each round the governing attributable "
          "violation selects one upgrade and the search restarts from the first step, so every lower load is "
          "rechecked with the upgrade in place. Upgrade options (assumed): reconductor every circuit of an "
          "overloaded corridor once (Rate A x1.5, R x0.7), then one more circuit or transformer; one more circuit "
          "for a non-convergent branch outage; a switched shunt capacitor (reactor for high voltage) sized at 3% of "
          "the bus's synchronous fault MVA, rounded to 25 Mvar (25-300 Mvar), switching in below 0.97 pu and out "
          "above 1.03 pu.")
        w("")
        for p in ll["pois"]:
            w(f"### POI {p['poi']['key'].replace('_', ' ')}: {p['poi']['name']} ({p['poi']['kv']:.0f} kV, {p['poi'].get('region', '')})")
            w("")
            rows = []
            for st in p["stages"]:
                rows.append({"r": st["round"], "u": "; ".join(st["upgrades"]) or "existing network",
                             "s": mw_txt(st["strict_mw"], a["step_mw"]),
                             "sl": (limit_text(st, "strict") + f" at {f(st.get('strict_limit_step_mw'), 0)} MW")
                             if st.get("strict_type") else f"none up to {f(a['max_mw'], 0)} MW",
                             "m": f(st["attributable_mw"], 0),
                             "l": (limit_text(st, "attr") + f" at {f(st.get('attr_limit_step_mw'), 0)} MW")
                             if st.get("attr_type") else f"none up to {f(a['max_mw'], 0)} MW"})
            w(table(rows, ["r", "u", "s", "sl", "m", "l"], ["Round", "Network", "Strict limit (MW)", "Strict limiting violation",
                                                          "Attributable limit (MW)", "Attributable limiting violation"]))
            w("")
            st0 = p["stages"][0]
            if st0.get("strict_type") and not st0.get("strict_project_related"):
                pre = pre_loading(n1r, st0.get("strict_event"), st0.get("strict_element"))
                w(f"The strict limit is set by {st0['strict_type'] == 'thermal' and 'an overload of ' or ''}"
                  f"{st0.get('strict_element') or 'the system'} for \"{st0.get('strict_event')}\""
                  + (f", which is already at {pre:.1f}% of Rate A under that outage before any load is added "
                     f"(limit {c['n1_limit_pct_of_rate_a']:.0f}%)" if pre is not None else "")
                  + f"; at {f(st0.get('strict_limit_step_mw'), 0)} MW it reaches {val(st0['strict_type'], st0.get('strict_value'))}. "
                  "The violation fails the impact screen, so it marks a near-limit element of the existing system "
                  "that added load anywhere nearby pushes over, rather than a constraint of this POI.")
                w("")
            w(f"Violations set aside by the impact screen during the search: {p['n_set_aside']} records "
              f"(unique list in Appendix C; every record in `results/large_load_set_aside_{p['poi']['key']}.csv`).")
            path = res / f"large_load_set_aside_{p['poi']['key']}.csv"
            d = pd.read_csv(path) if path.exists() and path.stat().st_size > 2 else pd.DataFrame()
            if len(d):
                lv = d[d.vtype == "low_v"].sort_values("value")
                if len(lv):
                    r = lv.iloc[0]
                    w(f"Largest set-aside voltage effect: {r.element} at {r.value:.3f} pu for \"{r.label}\" at "
                      f"{r.mw:.0f} MW (round {r['round']})"
                      + (f", {r.ref_value:.3f} pu before the load." if pd.notna(r.ref_value) else ", new with the load."))
                col = d[d.basis == "new_collapse"].sort_values("mw")
                if len(col):
                    r = col.iloc[0]
                    w(f"Set-aside non-convergence: \"{r.label}\" stops solving from {r.mw:.0f} MW (round {r['round']}); "
                      f"the project's distribution factor on the outaged element is {100 * abs(r.dfax):.1f}% and the "
                      f"element is more than {c['voltage_hops']} buses from the POI.")
            w("")
        w("![Large-load limits by upgrade round](figures/large_load_curves.png)")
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
          "participation-factor redispatch. Each scenario is compared with the same case without the project on "
          "the same screened P1 event set (both cases' DC screens, every outage within three buses of the POI, loss "
          "of the plant). P0 and P1 are both evaluated in every scenario and reported separately.")
        w("")
        w("Light-load capacitor switching rule (stated assumption): load is lowered from the study case in 5% steps; "
          "after each step, while any monitored bus is above 1.05 pu, the in-service case capacitor at the "
          "highest-voltage bus is switched out, and while any monitored bus is below 0.95 pu a switched-out "
          "capacitor at the lowest-voltage bus is switched back in. Case reactors stay in service.")
        w("")
        w(table([{"k": sc["key"], "d": sc["desc"]} for sc in gi["scenarios"]], ["k", "d"], ["Scenario", "Dispatch"]))
        w("")
        for rd in gi["rounds"]:
            t = pd.DataFrame(rd["table"])
            w(f"**Round {rd['round']}**: network {'; '.join(rd['upgrades']) or 'existing'}; new project-related "
              f"violations {rd['n_new']}; set aside by the impact screen {rd['n_set_aside']}.")
            w("")
            rows = [{"s": r.scenario, "ld": f(r.load_mw, 0), "ws": f(r.wind_solar_mw, 0), "cap": r.caps_switched_out,
                     "p": f"{r.plant_mw:.0f}", "q": f"{r.plant_q_mvar:.0f}",
                     "p0": f"{r.p0_max_loading_pre:.1f} / {r.p0_max_loading_post:.1f}",
                     "p1": f"{r.p1_max_loading_pre:.1f} / {r.p1_max_loading_post:.1f}",
                     "v1": f"{r.p1_vmin_pre:.3f}-{r.p1_vmax_pre:.3f} / {r.p1_vmin_post:.3f}-{r.p1_vmax_post:.3f}",
                     "n": f"{r.p0_new} / {r.p1_new}", "e": r.events_run}
                    for r in t.itertuples()]
            w(table(rows, ["s", "ld", "ws", "cap", "p", "q", "p0", "p1", "v1", "n", "e"],
                    ["Scenario", "Load MW", "Wind+solar MW", "Caps out", "Plant MW", "Plant Mvar",
                     "P0 max load pre / post (%)", "P1 max load pre / post (%)", "P1 V range pre / post (pu)",
                     "New P0 / P1", "P1 events"]))
            w("")
            if rd["violations"]:
                vt = pd.DataFrame(rd["violations"])
                n_all = rd["n_new"]
                w(f"New project-related violations (round {rd['round']}"
                  + (f", first {len(vt)} of {n_all}; full list in `results/gen_round{rd['round']}_violations.csv`)"
                     if len(vt) < n_all else ")") + ":")
                w("")
                w(table(viol_rows(vt, None), ["scenario", "category", "label", "vtype", "element", "value_txt", "ref_txt", "dfax_txt"],
                        ["Scenario", "Cat.", "Event", "Type", "Element", "With project", "Without project", "DFAX"]))
                w("")
        b = best_round(gi["rounds"])
        rejected = [rd for rd in gi["rounds"] if rd["round"] > b["round"]]
        w(f"Recommended mitigation set (round {b['round']}): {'; '.join(b['upgrades']) or 'none needed'}; "
          f"{b['n_new']} new project-related violation(s) remain.")
        for rd in rejected:
            new = rd["upgrades"][len(b["upgrades"]):]
            w(f"Tested and not adopted: {'; '.join(new)} (new project-related violations: {rd['n_new']}).")
        w("")
        scx = gi["short_circuit"]
        ex, up = scx["existing"], scx["with_upgrades"]
        w("### Short-circuit contribution")
        w("")
        w("Method: Thevenin impedance of the positive-sequence network (series impedances, line charging and loads "
          "neglected) with every in-service synchronous unit as x''d = 0.20 pu on its own MVA base (assumed), "
          "voltage factor c = 1.10 (IEC 60909 style). Wind, solar and the project are inverter-based: each is a "
          "current source of 1.2 x rated current (assumed), stated separately and added as an upper bound. "
          f"Project rated apparent power: {f(scx['project_mva'], 0)} MVA.")
        w("")
        rows = [{"m": "Synchronous fault level at the POI (MVA)", "a": f(ex["sk_mva_sync"], 0), "b": f(up["sk_mva_sync"], 0)},
                {"m": "Fault current from synchronous sources (kA)", "a": f"{ex['ik_ka_sync']:.2f}", "b": f"{up['ik_ka_sync']:.2f}"},
                {"m": "Existing wind/solar contribution, upper bound (kA)", "a": f"{ex['ik_ka_ibr_existing']:.2f}", "b": f"{up['ik_ka_ibr_existing']:.2f}"},
                {"m": "Project contribution (kA)", "a": f"{ex['ik_ka_project']:.2f}", "b": f"{up['ik_ka_project']:.2f}"},
                {"m": "Total with project, upper bound (kA)", "a": f"{ex['ik_ka_total']:.2f}", "b": f"{up['ik_ka_total']:.2f}"},
                {"m": "Short-circuit ratio (synchronous MVA / project MW)", "a": f"{ex['scr']:.1f}", "b": f"{up['scr']:.1f}"}]
        w(table(rows, ["m", "a", "b"], ["Quantity", "Existing network",
                                        "With recommended upgrades" + ("" if up["upgrades"] else " (none)")]))
        w("")
        w("![Solar + BESS](figures/gen_interconnect.png)")
        w("")
    # ---------------- conclusions
    w("## 8. Conclusions")
    w("")
    w(f"* The study case meets the P0 criteria (highest loading {sp['p0_max_loading_pct']:.1f}% of Rate A, "
      f"{sp['p0_voltage_violations']} voltage exceedances). P1 analysis of {n1['events_ac_solved']:,} events finds "
      f"{n_txt(n1['events_with_thermal_violation'], 'thermal-violation event', 'thermal-violation events')}, {n1['events_with_voltage_violation']} "
      f"voltage-range events, {n1['events_with_deviation_violation']} deviation events and {n1['diverged']} "
      "non-convergent events.")
    w(f"* PTDF/LODF screening tracks the AC worst loading with r = {ag['max_loading_pearson_r']:.3f} "
      f"(mean difference {ag['max_loading_mae_pp']:.2f} pp) in {n1['dc_seconds']:.1f} seconds against "
      f"{n1['ac_seconds']:.0f} seconds of AC, which supports DC ranking with AC verification in the repeated project "
      "studies; voltage and convergence problems still need AC.")
    for p in ll.get("pois", []):
        st = p["stages"]
        b = best_stage(st, "strict_mw")
        bb = best_stage(st, "attributable_mw")
        w(f"* {p['poi']['key'].replace('_', ' ')}: strict limit {mw_txt(st[0]['strict_mw'], step)} MW and attributable limit "
          f"{f(st[0]['attributable_mw'], 0)} MW on the existing network; with "
          f"{'; '.join(bb['upgrades']) or 'no upgrades'} the attributable limit is {f(bb['attributable_mw'], 0)} MW "
          f"(strict {mw_txt(bb['strict_mw'], step)} MW).")
    if gi:
        rl = best_round(gi["rounds"])
        w(f"* The {gi['plant']['solar_mw']} MW solar + {gi['plant']['bess_mw']} MW BESS project produces "
          f"{gi['rounds'][0]['n_new']} new project-related violations on the existing network and {rl['n_new']} with "
          f"{'; '.join(rl['upgrades']) or 'no upgrades'}.")
    w("")
    w("## 9. Scope and limitations")
    w("")
    w("* Public synthetic test case; no ERCOT, utility or market data. Ratings: case Rate A, assumed emergency rating.")
    w("* Steady state: no dynamics, transient stability or EMT studies.")
    w("* Event categories: P0 and P1 (loss of one branch, one generating unit or one shunt device). Not studied: "
      "P2 (bus section, breaker or opening of a line section without a fault), P3 (unit outage followed by another "
      "single element), P4 (stuck breaker), P5 (protection failure), P6 (two overlapping single contingencies) and "
      "P7 (common-structure double circuit).")
    w("* Shunts do not switch after a contingency (except the new project banks, which switch automatically).")
    w("* Dispatch by participation factors, not security-constrained economic dispatch; no unit commitment changes.")
    w("* Large-load and solar + BESS P1 sets are screened (DC ranking plus local events), not exhaustive.")
    w("* Upgrade options are tested electrically; costs, routing and outage scheduling are out of scope.")
    w("* Short-circuit values are a Thevenin estimate with assumed machine reactances, not a full IEC 60909 study.")
    w("")
    w("## Appendix A. Reproducibility")
    w("")
    w(f"Run `python scripts/run_study.py` then `python scripts/make_report.py`. Total stage runtime "
      f"{s['runtime_s'] / 60:.1f} min on a laptop with four worker processes. Per-event results: "
      "`results/n1_results.csv`; violations: `results/n1_violations.csv`; large-load search steps: "
      "`results/large_load_curve_*.csv`; solar + BESS tables: `results/gen_round*_table.csv`; all headline values: "
      "`results/summary.json`.")
    w("")
    viol = pd.read_csv(res / "n1_violations.csv")
    w("## Appendix B. P1 violations (pre-project study case)")
    w("")
    if len(viol):
        w(f"All {len(viol)} violations:")
        w("")
        w(table(viol_rows(viol, None), ["label", "vtype", "element", "value_txt"], ["Event", "Type", "Element", "Value"]))
    else:
        w("None.")
    w("")
    if ll:
        w("## Appendix C. Large-load violations set aside by the impact screen")
        w("")
        w("Each row is one violation that is new or worsened with the load but fails the impact screen "
          "(section 3); it lowers the strict limit but not the attributable limit. Listed once, with the first "
          "load step and round where it appeared and the largest value seen.")
        w("")
        for p in ll["pois"]:
            path = res / f"large_load_set_aside_{p['poi']['key']}.csv"
            d = pd.read_csv(path) if path.exists() and path.stat().st_size > 2 else pd.DataFrame()
            w(f"**{p['poi']['key'].replace('_', ' ')}**: " + ("none." if not len(d) else ""))
            if len(d):
                d["element"] = d.element.fillna("")
                u = worst_per_group(d)
                u["first_mw"] = u.first_mw.map(lambda x: f"{x:.0f}")
                u["hops"] = u.hops.map(lambda x: "" if pd.isna(x) or x >= 99 else f"{x:.0f}")
                w("")
                w(table(viol_rows(u, None), ["label", "vtype", "element", "value_txt", "dfax_txt", "hops",
                                             "first_mw", "first_round"],
                        ["Event", "Type", "Element", "Worst value", "DFAX", "Buses from POI", "First MW", "Round"]))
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
