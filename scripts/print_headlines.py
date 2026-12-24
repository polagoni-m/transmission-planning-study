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
    k = n1["events_by_kind"]
    print(f"N-1: {n1['events_ac_solved']:,} AC events ({k['branch']:,} branch + {k['gen']} unit + {k['shunt']} shunt) in "
          f"{n1['ac_seconds']:.0f} s on {n1['workers']} workers; events with thermal / voltage / deviation violations "
          f"{n1['events_with_thermal_violation']} / {n1['events_with_voltage_violation']} / "
          f"{n1['events_with_deviation_violation']}; non-convergent {n1['diverged']}; islanding {n1['islanding_events']} "
          f"({n1['islanding_events_with_load_loss']} with load loss); max loading {n1['max_post_ctg_loading_pct']:.1f}%, "
          f"V {n1['min_post_ctg_vm_pu']:.3f}-{n1['max_post_ctg_vm_pu']:.3f} pu; violations thermal/low/high/dev "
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
              f"(round {ba['round']}) with {'; '.join(ba['upgrades']) or 'no upgrades'}; set-aside records {p['n_set_aside']}")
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
            print(f"solar+BESS round {rd['round']}: new {rd['n_new']}, set aside {rd['n_set_aside']}, network "
                  f"{'; '.join(rd['upgrades']) or 'existing'}")
            for r in rd["table"]:
                print(f"   {r['scenario']}: plant {r['plant_mw']:.0f} MW, Q {r['plant_q_mvar']:.0f} Mvar, load {r['load_mw']:,.0f} MW, "
                      f"P0 max {r['p0_max_loading_pre']:.1f}->{r['p0_max_loading_post']:.1f}%, "
                      f"P1 max {r['p1_max_loading_pre']:.1f}->{r['p1_max_loading_post']:.1f}%, new P0/P1 "
                      f"{r['p0_new']}/{r['p1_new']}, caps out {r['caps_switched_out']}")
        scx = g["short_circuit"]
        for key in ("existing", "with_upgrades"):
            x = scx[key]
            print(f"short circuit ({key}): sync {x['sk_mva_sync']:,.0f} MVA, {x['ik_ka_sync']:.2f} kA; existing IBR "
                  f"+{x['ik_ka_ibr_existing']:.2f} kA; project +{x['ik_ka_project']:.2f} kA; total {x['ik_ka_total']:.2f} kA; "
                  f"SCR {x['scr']:.1f}")
    print(f"runtime {s['runtime_s'] / 60:.1f} min")


if __name__ == "__main__":
    main()
