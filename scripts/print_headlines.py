"""Print the headline numbers quoted in README.md from results/summary.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tps.large_load import best_stage  # noqa: E402


def main() -> None:
    res = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results"
    s = json.loads((res / "summary.json").read_text())
    v, sp, n1 = s["validation"], s["study_case"], s["n1"]
    ag = n1["dc_agreement"]
    print(f"case: {s['case']['name']}  buses={v['buses']} branches={v['branches']} (lines {v['lines']}, "
          f"transformers {v['transformers']}), units in service {v['generators_in_service']}/{v['generators_total']}")
    print(f"published-solution check: median |dV| = {v['vm_abs_err_vs_published_median']:.1e} pu, "
          f"max = {v['vm_abs_err_vs_published_max']:.1e} pu; units at a Q limit {v['pinned_buses']}, "
          f"on the wrong side {v['wrong_side_buses']}")
    print(f"study case: load x{sp['load_factor']:.2f} = {sp['sp_load_mw']:,.0f} MW, losses {sp['sp_losses_mw']:,.0f} MW "
          f"({sp['loss_pct_of_load']:.2f}%), P0 max loading {sp['p0_max_loading_pct']:.1f}%, "
          f"P0 thermal/voltage exceedances {sp['p0_thermal_violations']}/{sp['p0_voltage_violations']}, "
          f"V {sp['vmin_pu']:.3f}-{sp['vmax_pu']:.3f} pu")
    print(f"slack: {sp.get('slack_unit')} P0 {sp.get('slack_pg_mw', float('nan')):,.1f} MW, Pmin "
          f"{sp.get('slack_pmin_mw', float('nan')):,.1f} / Pmax {sp.get('slack_pmax_mw', float('nan')):,.1f} MW; "
          f"units outside Pmin/Pmax {sp.get('units_outside_limits')}")
    if "max_event_slack_pg_mw" in n1:
        print(f"slack over all N-1 events (same slack unit): {n1['min_event_slack_pg_mw']:,.1f}-"
              f"{n1['max_event_slack_pg_mw']:,.1f} MW vs Pmin {n1['slack_pmin_mw']:,.1f} / Pmax "
              f"{n1['slack_pmax_mw']:,.1f} MW; events above Pmax {n1['events_slack_above_pmax']}, below Pmin "
              f"{n1['events_slack_below_pmin']}; slack moved {n1.get('slack_moved_events')}"
              + (f" (largest excess of a moved slack {n1['moved_slack_max_over_pmax_mw']:.1f} MW)"
                 if "moved_slack_max_over_pmax_mw" in n1 else ""))
        for e in n1.get("slack_above_pmax_events", [])[:5]:
            print(f"   slack above Pmax: {e['label']}: {e['slack_pg_mw']:.1f} MW vs {e['slack_pmax_mw']:.1f} MW")
    k = n1["events_by_kind"]
    print(f"N-1: {n1['events_ac_solved']:,} AC events ({k['branch']:,} branch + {k['gen']} unit + {k['shunt']} shunt) in "
          f"{n1['ac_seconds']:.0f} s on {n1['workers']} workers; events with thermal / voltage violations "
          f"{n1['events_with_thermal_violation']} / {n1['events_with_voltage_violation']}; events with an 8% "
          f"voltage-stability review flag {n1['events_with_deviation_violation']}; non-convergent {n1['diverged']}; islanding {n1['islanding_events']} "
          f"({n1['islanding_events_with_load_loss']} with load loss); max loading {n1['max_post_ctg_loading_pct']:.1f}%, "
          f"V {n1['min_post_ctg_vm_pu']:.3f}-{n1['max_post_ctg_vm_pu']:.3f} pu; violations thermal/low/high, review flags "
          f"{n1['thermal_violations']}/{n1['low_voltage_violations']}/{n1['high_voltage_violations']}/"
          f"{n1['deviation_violations']}")
    print(f"DC screen: {n1['dc_seconds']:.1f} s for all events vs {n1['ac_seconds']:.0f} s AC; worst-loading "
          f"r = {ag['max_loading_pearson_r']:.3f}, MAE {ag['max_loading_mae_pp']:.2f} pp; AC thermal events "
          f"{ag['ac_thermal_events']}, DC over-limit {ag['dc_over_limit_events']}, DC flagged {ag['dc_flagged_events']}"
          + (f", recall flagged {100 * ag['recall_dc_flagged']:.0f}%" if ag["ac_thermal_events"] else "")
          + f"; flow points {ag.get('flow_points', 0):,}, flow R^2 {ag.get('flow_r2', float('nan')):.5f}")
    n1r = pd.read_csv(res / "n1_results.csv")
    b2 = n1["worst_events"][0]
    print(f"worst P1 event: {b2['label']}: {b2['max_loading_pct']:.1f}% on {b2['worst_branch']}, Vmin {b2['vmin']:.3f} pu")
    for p in s.get("large_load", {}).get("pois", []):
        st = p["stages"]
        a = st[0]
        bs = best_stage(st, "strict_mw")
        ba = best_stage(st, "attributable_mw")
        print(f"large load {p['poi']['key']}: existing strict {a['strict_mw']:.0f} MW "
              f"({a.get('strict_type')} {a.get('strict_element')} / {a.get('strict_event')}, value {a.get('strict_value')}, "
              f"before {a.get('strict_ref_value')}, project-related {a.get('strict_project_related')}); "
              f"attributable {a['attributable_mw']:.0f} MW ({a.get('attr_type')} {a.get('attr_element')} / "
              f"{a.get('attr_event')}, {a.get('attr_value')})")
        print(f"   best strict {bs['strict_mw']:.0f} MW (round {bs['round']}); best attributable {ba['attributable_mw']:.0f} MW "
              f"(round {ba['round']}) with {'; '.join(ba['upgrades']) or 'no upgrades'}; set-aside records {p['n_set_aside']}; "
              f"pass/fail monotonic in MW: {', '.join(str(x.get('monotonic')) for x in st)}")
        print(f"   round 0 attributable limit under the earlier impact rule: "
              f"{a.get('attributable_mw_old_rule', float('nan')):.0f} MW"
              + ("" if a.get("old_rule_failed_in_run", True) else " or more (no failure in the steps run)"))
        for x in st:
            print(f"   round {x['round']}: strict {x['strict_mw']:.0f} MW (screened {x.get('strict_mw_screened', float('nan')):.0f}; "
                  f"{x.get('strict_type')} {x.get('strict_element')} / {x.get('strict_event')}, {x.get('strict_value')} at "
                  f"{x.get('strict_limit_step_mw')} MW), attributable {x['attributable_mw']:.0f} MW (screened "
                  f"{x.get('attributable_mw_screened', float('nan')):.0f})")
            print(f"   round {x['round']}: strict {x['strict_mw']:.0f} MW ({x.get('strict_type')} {x.get('strict_element')}), "
                  f"attributable {x['attributable_mw']:.0f} MW ({x.get('attr_type')} {x.get('attr_element')} / "
                  f"{x.get('attr_event')}), upgrades: {'; '.join(x['upgrades']) or 'none'}")
        for x in st:
            for c in x.get("confirmations", []):
                print(f"   full N-1 check round {c['round']} {c['limit']}: {c['mw']:.0f} MW (screened {c['screened_mw']:.0f}), "
                      f"{c['events_run']} events, {'pass' if c['ok'] else 'FAIL'}"
                      + ("" if c["ok"] else f" ({c.get('vtype')} {c.get('element')} / {c.get('event')}: {c.get('value')}, "
                                            f"before {c.get('ref_value')}, DFAX {c.get('dfax')})")
                      + f"; max event slack {c.get('max_event_slack_pg_mw', float('nan')):,.1f} MW")
        cv = pd.read_csv(res / f"large_load_curve_{p['poi']['key']}.csv")
        print(f"   slack over all steps: P0 max {cv.slack_pg_mw.max():,.1f} MW, post-contingency max "
              f"{cv.max_event_slack_pg_mw.max():,.1f} MW vs Pmax {cv.slack_pmax_mw.max():,.1f} MW; flag cap bound at "
              f"{int(cv.flag_cap_bound.sum())} steps")
        m = n1r[(n1r.label == a.get("strict_event")) & (n1r.worst_branch == a.get("strict_element"))]
        if len(m):
            print(f"   strict-limiting element before any load: {m.max_loading_pct.iloc[0]:.1f}% of Rate A for that event "
                  f"(limit {s['criteria']['n1_limit_pct_of_rate_a']:.0f}%)")
        path = res / f"large_load_set_aside_{p['poi']['key']}.csv"
        d = pd.read_csv(path) if path.exists() and path.stat().st_size > 2 else pd.DataFrame()
        if len(d):
            lv = d[d.vtype == "low_v"].sort_values("value")
            if len(lv):
                r = lv.iloc[0]
                print(f"   lowest set-aside voltage: {r.element} {r.value:.3f} pu (before {r.ref_value:.3f}) for "
                      f"{r.label} at {r.mw:.0f} MW")
            for r in d[d.basis == "new_collapse"].sort_values("mw").head(1).itertuples():
                print(f"   set-aside non-convergence: {r.label} from {r.mw:.0f} MW (round {r.round}), "
                      f"|DFAX| {100 * abs(r.dfax):.1f}%")
    g = s.get("gen_interconnect")
    if g:
        for rd in g["rounds"]:
            print(f"solar+BESS round {rd['round']}: new {rd['n_new']}, set aside {rd['n_set_aside']}, review flags "
                  f"{rd.get('n_review_flags')}, network "
                  f"{'; '.join(rd['upgrades']) or 'existing'}")
            for r in rd["table"]:
                print(f"   {r['scenario']}: plant {r['plant_mw']:.0f} MW, Q {r['plant_q_mvar']:.0f} Mvar, load {r['load_mw']:,.0f} MW, "
                      f"P0 max {r['p0_max_loading_pre']:.1f}->{r['p0_max_loading_post']:.1f}%, "
                      f"P1 max {r['p1_max_loading_pre']:.1f}->{r['p1_max_loading_post']:.1f}%, new P0/P1 "
                      f"{r['p0_new']}/{r['p1_new']} (thermal/voltage/non-convergent {r.get('n_new_thermal')}/"
                      f"{r.get('n_new_voltage')}/{r.get('n_new_diverged')}), review flags {r.get('n_review_flags')}, "
                      f"set aside {r.get('n_set_aside')}, N-1 events pre/post {r.get('events_run_pre')}/{r.get('events_run')}, "
                      f"caps out {r['caps_switched_out']}, re-switched after plant {r.get('caps_reswitched_post')}, "
                      f"units decommitted {r.get('units_decommitted')}+{r.get('units_decommitted_post')}, outside limits "
                      f"{r.get('units_outside_limits')}, slack {r.get('slack_pg_post', float('nan')):.0f} MW "
                      f"(event max {r.get('max_event_slack_pg_post', float('nan')):.0f}) vs Pmin/Pmax "
                      f"{r.get('slack_pmin_mw', float('nan')):.0f}/{r.get('slack_pmax_mw', float('nan')):.0f}")
            for v in rd.get("violations", []):
                print(f"      {v.get('scenario')} {v.get('category')} {v['vtype']}: {v['element']} / {v['label']}: "
                      f"{v['value']} (before {v.get('ref_value')})")
        for rd in g["rounds"]:
            for r in rd["table"]:
                if r.get("p1_diverged_pre") or r.get("p1_diverged_post"):
                    print(f"non-convergent P1 events, round {rd['round']} {r['scenario']}: pre {r.get('p1_diverged_pre')} "
                          f"({r.get('p1_diverged_pre_events')}), post {r.get('p1_diverged_post')} "
                          f"({r.get('p1_diverged_post_events')})")
        for d in g.get("pre_project_divergence", []):
            print(f"pre-project non-convergence {d['scenario']}: {d['label']}; converged as studied "
                  f"{d.get('converged_as_studied')}; case capacitors out within 6 buses {d.get('caps_out_nearby')}")
            for t in d["tries"]:
                print(f"   restore {t['capacitor']} {t['mvar']:.0f} Mvar ({t['buses_away']} buses away): "
                      f"{'solves, Vmin %.3f pu at %s' % (t['vmin'], t['vmin_bus']) if t['converged'] else 'does not solve'}")
        for c in g.get("collapse", []):
            print(f"collapse: {c['label']} ({c.get('scenario')}): solves up to {c['last_solved_mw']} MW of plant output "
                  f"(Vmin {c.get('vmin_at_last_solved_pu')} pu at {c.get('vmin_bus_at_last_solved')}), "
                  f"fails from {c['first_failed_mw']} MW; without the plant Vmin {c.get('vmin_without_plant_pu')} pu at "
                  f"{c.get('vmin_bus_without_plant')}; first below {c.get('v_floor_pu')} pu at "
                  f"{c.get('first_mw_below_floor')} MW")
        scx = g["short_circuit"]
        for key in ("existing", "with_upgrades"):
            x = scx[key]
            print(f"short circuit ({key}): sync {x['sk_mva_sync']:,.0f} MVA, {x['ik_ka_sync']:.2f} kA; existing IBR "
                  f"+{x['ik_ka_ibr_existing']:.2f} kA; project +{x['ik_ka_project']:.2f} kA; total {x['ik_ka_total']:.2f} kA; "
                  f"SCR {x['scr']:.1f}")
    for r in s.get("sensitivity", {}).get("rows", []):
        print(f"load x{r['load_factor']:.2f} {r['poi']}: screened strict / attributable "
              f"{r.get('strict_mw_screened')} / {r.get('attributable_mw_screened')} MW")
        print(f"load x{r['load_factor']:.2f} {r['poi']}: strict {r['strict_mw']:.0f} MW ({r.get('strict_type')} "
              f"{r.get('strict_element')} / {r.get('strict_event')}), attributable {r['attributable_mw']:.0f} MW "
              f"({r.get('attr_type')} {r.get('attr_element')} / {r.get('attr_event')}), monotonic {r.get('monotonic')}")
    sc_path = res / "sensitivity_confirmations.csv"
    if sc_path.exists():
        for c in pd.read_csv(sc_path).itertuples():
            print(f"full N-1 check x{c.load_factor:.2f} {c.poi} {c.limit}: {c.mw:.0f} MW (screened {c.screened_mw:.0f}), "
                  f"{c.events_run} events, {'pass' if c.ok else 'FAIL'}"
                  + ("" if c.ok else f" ({c.vtype} {c.element} / {c.event}: {c.value}, DFAX {c.dfax})"))
    rs_path = res / "slack_reserve_sensitivity.csv"
    if rs_path.exists():
        for r in pd.read_csv(rs_path).itertuples():
            print(f"slack reserve {100 * r.slack_reserve:.0f}% {r.poi}: study-case slack {r.slack_pg_mw:,.1f} MW; strict "
                  f"{r.strict_mw:.0f} MW (screened {r.strict_mw_screened:.0f}; {r.strict_type} {r.strict_element}, "
                  f"{r.strict_value}), attributable {r.attributable_mw:.0f} MW (screened {r.attributable_mw_screened:.0f})")
    shares, diffs, flips = [], [], 0
    for p in s.get("large_load", {}).get("pois", []):
        cv = pd.read_csv(res / f"large_load_curve_{p['poi']['key']}.csv")
        if "loss_share" in cv:
            shares += cv.loss_share.abs().dropna().tolist()
            diffs += cv.max_dfax_loss_diff.dropna().tolist()
            flips += int(cv.n_loss_alt_flips.sum())
    for rd in (g or {}).get("rounds", []):
        for r in rd["table"]:
            if r.get("loss_share") is not None:
                shares.append(abs(r["loss_share"]))
                diffs.append(r["max_dfax_loss_diff"])
                flips += int(r["n_loss_alt_flips"])
    if shares:
        print(f"DFAX loss remainder at the slack bus: {100 * min(shares):.1f}-{100 * max(shares):.1f}% of project MW "
              f"over {len(shares)} steps/scenarios; largest branch-factor change if withdrawn at loads "
              f"{100 * max(diffs):.2f} pp; impact decisions changed {flips}")
    print(f"runtime {s['runtime_s'] / 60:.1f} min")


if __name__ == "__main__":
    main()
