# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

ERCOT-style steady-state planning study on a public 2000-bus synthetic grid of Texas: AC power flow, full TPL-001-style N-1 contingency analysis with PTDF/LODF screening, a large-load (data-center) interconnection study with tested upgrades, and a solar + battery storage interconnection impact study. The study report is generated from the scripts' own outputs ([report/STUDY_REPORT.md](report/STUDY_REPORT.md), also as [PDF](report/STUDY_REPORT.pdf)).

## Headline results

| Study | Result |
|---|---|
| Base case | Published case re-solved to median \|dV\| 0.00037 pu vs its stored solution; summer-peak case 69,122 MW load, 1,696 MW losses (2.45%), highest P0 loading 85.8% of Rate A |
| N-1 (P1) | **3,592 events solved in full AC** (3,206 lines/transformers + 386 generators) in 455 s: 0 thermal-violation events, 8 voltage-violation events, 14 non-convergent events, 448 island-forming outages; worst post-contingency loading 106.7% of Rate A |
| DC vs AC | PTDF/LODF screen of all events in **5.7 s** (about 1/80 of the AC time); worst-loading correlation with AC r = 0.965, MAE 0.39 pp; branch-flow R^2 0.999999 over 8.6 million flow points |
| Large load, Round Rock 230 kV | **900 MW** on the existing network (limit: Pflugerville-Round Rock 230 kV line for loss of the Round Rock transformer) -> **1,600 MW** with three tested reconductors |
| Large load, Dallas 500 kV | **1,200 MW** (limit: Mansfield-Glen Rose line for loss of Granbury-Glen Rose) -> **1,900 MW** with two tested reconductors |
| Large load, Abilene 230 kV | **200 MW** (limit: non-convergence for loss of Abilene-Albany) -> **300 MW** with a 150 Mvar capacitor bank and one reconductor |
| Solar + BESS, Odessa 230 kV | 400 MW solar + 200 MW BESS, 4 dispatch scenarios: **8 attributable violations -> 1** with two parallel transformers at the Odessa substation; a tested capacitor bank was rejected (it raised violations to 68); POI fault level 4,372 MVA, 10.97 -> 12.78 kA, **SCR 7.3** |

Every value above is printed by `python scripts/print_headlines.py` from `results/summary.json`.

![Study overview: network loading and large-load capacity by POI](report/figures/hero.png)

## Method

```mermaid
flowchart LR
    A[ACTIVSg2000 MATPOWER case<br/>pinned URL + SHA-256] --> B[pandapower AC power flow<br/>Q limits enforced]
    B --> C[Validation<br/>balance, published voltages]
    C --> D[Summer-peak case<br/>loads x1.03, redispatch]
    D --> E[DC screen<br/>PTDF / LODF, all P1 events]
    D --> F[Full AC N-1<br/>branches + generators,<br/>islanding, non-convergence]
    E --> G[DC vs AC agreement]
    F --> G
    D --> H[Large-load study<br/>100 MW steps, screened AC P1,<br/>attribution, upgrades]
    D --> I[Solar + BESS study<br/>4 dispatch scenarios,<br/>+/-0.95 pf, short circuit]
    G --> J[results/ + report/STUDY_REPORT.md]
    H --> J
    I --> J
```

* **Criteria (assumed, TPL-001-style categories):** P0 at 100% of Rate A and 0.95-1.05 pu; P1 at 100% of Rate B (= 1.10 x Rate A, assumed) and 0.90-1.10 pu; buses and branches at or above 100 kV monitored.
* **P1 engine:** every in-service line, transformer and generator outage; warm-started Newton-Raphson with DC and flat-start fall-backs; island-forming outages detected from graph bridges (consequential load loss reported, island generation redispatched); generator outages picked up by participation factors.
* **Project attribution:** a violation counts against a project if it is new or a pre-existing violation worsens by more than 2 pp / 0.01 pu, and the project materially affects it (distribution factor >= 3% for overloads, within five buses for voltage).
* **Large-load search:** constant-power load (0.98 pf) stepped in 100 MW increments at each POI; P0 plus a screened AC P1 set (DC-flagged, DC top 40, all outages within two buses, every pre-existing violating event); the governing violation drives the next upgrade (reconductor, second circuit / transformer, capacitor bank).
* **Solar + BESS:** voltage-controlling plant at the POI with +/-0.95 pf capability; summer peak with BESS discharging or charging, and 60% light load with existing renewables at maximum; with/without-project comparison on the same event set; fault level from the network Thevenin impedance (c = 1.1) plus a 1.2 x rated-current inverter contribution.

## Results

| P1 summary (summer peak) | Value |
|---|---|
| Events defined / solved in AC | 3,592 / 3,592 |
| Thermal / low-voltage / high-voltage violations | 0 / 12 / 67 |
| Non-convergent events | 14 |
| Island-forming outages (with load loss) | 448 (5) |
| Lowest post-contingency voltage | 0.845 pu |

| Large-load POI | Existing network | With tested upgrades | Upgrades |
|---|---|---|---|
| Round Rock 230 kV | 900 MW | 1,600 MW | Reconductor Pflugerville-Round Rock, Round Rock-Austin 1, Pflugerville-Austin 2 |
| Dallas 500 kV | 1,200 MW | 1,900 MW | Reconductor Mansfield-Glen Rose, Jewett-Franklin |
| Abilene 230 kV | 200 MW | 300 MW | 150 Mvar capacitor at Abilene 2; reconductor Abilene 3-Abilene 1 |

![Large-load capacity by upgrade round](report/figures/large_load_curves.png)

![DC vs AC screening](report/figures/dc_vs_ac.png)

![Solar + BESS impact by scenario](report/figures/gen_interconnect.png)

The full report covers assumptions, the complete P1 violation table, each upgrade round with its limiting element and event, the solar + BESS violation tables and the short-circuit calculation.

## How to run

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                      # 21 tests; downloads the case once (checksum-verified)
python scripts/run_study.py              # full study, about an hour on a laptop -> results/
python scripts/make_report.py            # report/STUDY_REPORT.md + report/figures/
python scripts/print_headlines.py        # numbers quoted in this README
python scripts/build_pdf.py              # optional PDF (pip install markdown==3.11.4 xhtml2pdf==0.2.29)
python scripts/run_study.py --quick      # reduced study used in CI -> results_quick/
```

CI (GitHub Actions, `ubuntu-24.04`) runs the tests and the reduced study: DC screening of every P1 event, full AC on the DC top 300, one large-load POI with 300 MW steps and one solar + BESS scenario. The full N-1 and all project studies run locally; their outputs are committed in `results/`.

Layout: `tps/` (study library), `scripts/` (entry points), `config/study.json` (POIs, plant, scenarios), `tests/`, `results/` (CSV + JSON outputs), `report/` (generated report and figures).

## Tests

* Power flow: case9 power balance and published solution (slack 71.95 MW, losses 4.95 MW); ACTIVSg2000 loads (67,109.21 MW), power balance and published voltages reproduced; Rate A mapping from the case file; loading definition; redispatch limits.
* Contingency engine: an outage equals a direct power flow with the element removed; islanding detection on case9; generator-branch outages redispatch the lost unit; LODF and PTDF predictions match DC power flows to 1e-6 MW on 9/14/30-bus cases; LODF close to AC on an ACTIVSg2000 sample; attribution rules; results independent of event order.
* Studies: two-bus short-circuit hand calculation; large-load search on case9 finds a limit and a tested upgrade raises it; repeated runs give identical tables; committed results agree with the committed summary.

## Scope and limitations

* **Test system:** ACTIVSg2000 is an entirely synthetic public test case on the Texas footprint. It does not represent the actual ERCOT grid. No ERCOT, utility or market data are used, and this is independent study work, not a utility or ISO study.
* **Criteria and ratings:** the criteria are assumptions modelled on typical planning criteria and TPL-001 event categories; Rate B is assumed (1.10 x Rate A) because the case has none; upgrade parameters (reconductor x1.5 rating, 150 Mvar banks) are assumed.
* **Events:** P0 and P1 events; P2-P7 multi-element events are not studied.
* **Physics:** steady state; no dynamics, transient stability or EMT, so ride-through and inverter control behaviour are not assessed. Short-circuit values are a Thevenin estimate with assumed machine reactances.
* **Dispatch:** participation-factor redispatch, not security-constrained economic dispatch; light-load scenarios scale all units and switch shunt capacitors off.
* **Tool:** pandapower (Python), not PSS/E or PowerWorld; the workflow follows the same steps (case build, validation, contingency list, monitored elements, criteria, mitigation).

## Credits and licences

* **ACTIVSg2000** - A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye, T.J. Overbye, Texas A&M Electric Grid Test Case Repository (electricgrids.engr.tamu.edu), distributed with MATPOWER; licensed **CC BY 4.0**. Reference: A.B. Birchfield et al., "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," IEEE Trans. Power Systems, 32(4), 3258-3265, 2017. The case file is downloaded at run time from MATPOWER release 8.0 and verified by SHA-256; it is not redistributed here.
* **pandapower** (BSD-3-Clause), **MATPOWER** case format, **matpowercaseframes**, NumPy, SciPy, pandas, NetworkX, Matplotlib.
* Code in this repository: MIT licence.
