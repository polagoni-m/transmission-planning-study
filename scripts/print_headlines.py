"""Print the headline numbers quoted in README.md from results/summary.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tps.large_load import best_stage  # noqa: E402


def main() -> None:
    res = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results"
    s = json.loads((res / "summary.json").read_text())
    v, sp, n1 = s["validation"], s["summer_peak"], s["n1"]
    ag = n1["dc_agreement"]
    print(f"case: {s['case']['name']}  buses={v['buses']} lines={v['lines']} transformers={v['transformers']}")
    print(f"published-solution check: median |dV| = {v['vm_abs_err_vs_published_median']:.5f} pu, "
          f"p95 = {v['vm_abs_err_vs_published_p95']:.4f} pu")
    print(f"summer peak: load x{sp['load_factor']:.2f} = {sp['sp_load_mw']:,.0f} MW, losses {sp['sp_losses_mw']:,.0f} MW "
          f"({sp['loss_pct_of_load']:.2f}%), P0 max loading {sp['p0_max_loading_pct']:.1f}%, "
          f"P0 thermal/voltage exceedances {sp['p0_thermal_violations']}/{sp['p0_voltage_violations']}, "
          f"V {sp['vmin_pu']:.3f}-{sp['vmax_pu']:.3f} pu")
    print(f"N-1: {n1['events_ac_solved']:,} AC events ({n1['branch_events']:,} branch + {n1['gen_events']} gen) in "
          f"{n1['ac_seconds']:.0f} s ({n1['ac_ms_per_event']:.0f} ms/event); thermal-violation events "
          f"{n1['events_with_thermal_violation']}, voltage-violation events {n1['events_with_voltage_violation']}, "
          f"non-convergent {n1['diverged']}, islanding {n1['islanding_events']}; max loading "
          f"{n1['max_post_ctg_loading_pct']:.1f}%, min V {n1['min_post_ctg_vm_pu']:.3f} pu")
    print(f"DC screen: {n1['dc_seconds']:.1f} s for all events; worst-loading r = {ag['max_loading_pearson_r']:.3f}, "
          f"MAE {ag['max_loading_mae_pp']:.2f} pp; AC thermal events {ag['ac_thermal_events']}, DC over-limit "
          f"{ag['dc_over_limit_events']}, DC flagged {ag['dc_flagged_events']}"
          + (f", recall flagged {100 * ag['recall_dc_flagged']:.0f}%" if ag["ac_thermal_events"] else "")
          + f", flow points {ag.get('flow_points', 0):,}; flow R^2 {ag.get('flow_r2', float('nan')):.6f}, flow p95 err {ag.get('flow_p95_abs_err_mw', float('nan')):.2f} MW")
    for p in s.get("large_load", {}).get("pois", []):
        st = p["stages"]
        b = best_stage(st)
        print(f"large load {p['poi']['key']}: existing {st[0]['max_mw']:.0f} MW (limit: {st[0].get('limit_type')} "
              f"{st[0].get('limit_element')} / {st[0].get('limit_event')}) -> {b['max_mw']:.0f} MW with "
              f"{'; '.join(b['upgrades']) or 'no upgrades'}; stages tested {len(st)}")
    g = s.get("gen_interconnect")
    if g:
        for rd in g["rounds"]:
            print(f"solar+BESS round {rd['round']}: attributable {rd['n_attributable']} with "
                  f"{'; '.join(rd['upgrades']) or 'existing network'}")
            for r in rd["table"]:
                print(f"   {r['scenario']}: plant {r['plant_mw']:.0f} MW, Q {r['plant_q_mvar']:.0f} Mvar, "
                      f"P0 max {r['p0_max_loading_pre']:.1f}->{r['p0_max_loading_post']:.1f}%, "
                      f"P1 max {r['p1_max_loading_pre']}->{r['p1_max_loading_post']}, attributable {r['n_attributable']}")
        b = min(g["rounds"], key=lambda r: (r["n_attributable"], r["round"]))
        print(f"solar+BESS best round {b['round']}: {b['n_attributable']} attributable with {'; '.join(b['upgrades']) or 'existing network'}")
        t = g["rounds"][0]["table"][0]
        print(f"short circuit at POI: {t['sk_mva_pre']:.0f} MVA, {t['ik_ka_pre']:.2f} kA -> {t['ik_ka_post']:.2f} kA "
              f"(+{t['ik_ka_ibr']:.2f} kA IBR), SCR {t['scr']:.1f}")
    print(f"runtime {s['runtime_s'] / 60:.1f} min")


if __name__ == "__main__":
    main()
