# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

ERCOT-style steady-state planning study on a public 2000-bus synthetic grid of Texas. It covers AC power flow, N-1 contingency analysis with TPL-001-style P1 events and PTDF/LODF screening, a large-load (data-center) interconnection study with tested upgrades, and a solar + battery storage interconnection impact study with a short-circuit estimate. The report is generated from the scripts' own outputs: [report/STUDY_REPORT.md](report/STUDY_REPORT.md), also as a [PDF](report/STUDY_REPORT.pdf).

## Headline results

| Study | Result |
|---|---|
| Solver check | Newton-Raphson AC solver written for this study. It reproduces the published ACTIVSg2000 solution to a median \|dV\| of **4.0e-06 pu** (max 6.6e-05 pu), with 164 units at a reactive limit and none on the wrong side of its setpoint. |
| Study case | Published loads x1.05: **70,465 MW** of load, 1,775 MW of losses (2.52%), highest P0 loading 88.5% of Rate A, 0 P0 exceedances. |
| N-1 (P1) | **3,785 events solved in full AC** in 48 s on 4 workers: 3,206 lines and transformers, 430 generating units (including wind, solar and the slack unit) and 149 shunt devices. Results: 0 non-convergent; 450 island-forming (5 with load loss); events with thermal / voltage / deviation violations 1 / 76 / 39. Highest loading 116.0% of Rate A; voltages 0.819-1.096 pu. |
| DC vs AC | PTDF/LODF screening of every event in **6.3 s**, against 48 s for AC. Worst-loading correlation r = 0.968, mean absolute difference 0.38 pp, branch-flow R^2 1.00000 over 9,165,174 flow points. The one AC thermal event sits inside the DC flag set (>= 90% of the limit), but DC puts it below 110%. |
| Large load, strict limit (no new violation anywhere) | Abilene 230 kV **100 MW**; Round Rock 230 kV and Dallas 500 kV **below the first 100 MW step**. All three are set by one existing near-limit element: the Point Comfort 2 transformer, already at 109.5% of Rate A (limit 110%) for the loss of its parallel unit before any load is added. |
| Large load, attributable limit (violations the load materially affects) | Round Rock **900 -> 1,200 MW** with three tested reconductors; Dallas **500 -> 800 MW** with one; Abilene **200 -> 800 MW** with a second Abilene-Albany circuit and two reconductors. |
| Solar + BESS, Odessa 230 kV | 400 MW solar + 200 MW BESS in 4 dispatch scenarios: **33 new project-related violations -> 1** after three tested transformer additions at Odessa. Short-circuit ratio from synchronous sources: **5.1** on the existing network, **7.4** with those upgrades. |

Every value above is printed by `python scripts/print_headlines.py` from `results/summary.json`.

![Study overview: study-case loading and large-load limits by POI](report/figures/hero.png)

## Method

```mermaid
flowchart LR
    A[ACTIVSg2000 MATPOWER case<br/>pinned URL + SHA-256] --> B[Newton-Raphson AC solver<br/>PV/PQ switching with release]
    B --> C[Validation<br/>published solution, balance]
    C --> D[Study case<br/>loads x1.05, redispatch]
    D --> E[DC screen<br/>PTDF / LODF, every P1 event]
    D --> F[AC N-1<br/>branches, units, shunts,<br/>islanding, non-convergence]
    E --> G[DC vs AC agreement]
    F --> G
    D --> H[Large-load study<br/>100 MW steps, strict and<br/>attributable limits, upgrades]
    D --> I[Solar + BESS study<br/>4 dispatch scenarios,<br/>+/-0.95 pf, short circuit]
    G --> J[results/ + report/STUDY_REPORT.md]
    H --> J
    I --> J
```

* **Criteria.** Voltage criteria follow ERCOT Planning Guide 4.1.1.4: 0.95-1.05 pu pre-contingency, 0.90-1.05 pu post-contingency, and a post-contingency deviation limit of 8% at load-serving buses above 100 kV. Thermal limits are 100% of Rate A for P0 and 110% of Rate A for P1; that emergency rating is assumed, because the case has no Rate B. Every bus and branch at or above 100 kV is monitored.
* **Solver.** Polar Newton-Raphson with a sparse Jacobian. Reactive limits are enforced by PV/PQ switching, and a bus is released back to PV when its limit stops binding. If two buses keep trading states, they are switched one at a time. The case's second units at a bus are modelled as separate generators, each with its fuel from `genfuel`. The solver is cross-checked against pandapower on the IEEE 9/14/30-bus cases (the tests hold voltages to 1e-8 pu).
* **P1 engine.** The engine covers every in-service branch, every generating unit of 1 MW or more (including the slack unit), and every shunt device. The energised network is the largest connected part. Island-forming outages report their load loss, and lost MW are shared among energised dispatchable units; wind and solar are never redispatched. Each event is solved from a warm start, then a DC-angle start, then a flat start. Events are solved in parallel worker processes.
* **Project attribution.** The **strict limit** counts any new or worsened violation anywhere. The **attributable limit** counts the violations the project materially affects: overloads with a post-outage distribution factor of 3% or more, voltage violations within five buses of the POI, and non-convergence of an outage near the POI or one that carries at least 3% of the project's output. Every set-aside violation is listed in the report.
* **Large-load search.** A 0.98 pf constant-power load steps up in 100 MW increments. After each upgrade, the search restarts from 100 MW so every lower load is rechecked. Upgrade options (all assumed):
  * reconductor a whole corridor once (Rate A x1.5);
  * then add a circuit or transformer;
  * a parallel circuit for an outage that does not solve;
  * a switched capacitor or reactor sized from the bus's synchronous fault level.
* **Solar + BESS.** The plant controls voltage with +/-0.95 pf capability. It is studied in four scenarios: peak load and 70% light load, each with the BESS discharging or charging. The light-load case is reached in 5% steps under a stated capacitor-switching rule (62 case capacitors switched out). The short-circuit estimate counts synchronous machines (x''d 0.20 pu on each machine's MVA base, c = 1.1). Inverter contributions are stated separately: existing IBR at 1.2 x rated current as an upper bound, and the project at 1.2 x rated current.

## Results

| P1 summary (study case) | Value |
|---|---|
| Events solved in AC (branch / unit / shunt) | 3,785 (3,206 / 430 / 149) |
| Thermal / low-voltage / high-voltage / deviation violations | 2 / 56 / 110 / 96 |
| Non-convergent events | 0 |
| Island-forming outages (with load loss) | 450 (5) |
| Highest loading; voltage range | 116.0% of Rate A; 0.819-1.096 pu |

| Large-load POI | Strict limit, existing | Attributable limit, existing -> upgraded | Tested upgrades (attributable) |
|---|---|---|---|
| Abilene 230 kV | 100 MW | 200 -> 800 MW | Second Abilene-Albany circuit; reconductor both Abilene-Albany circuits; reconductor Waco-Riesel |
| Round Rock 230 kV | below 100 MW | 900 -> 1,200 MW | Reconductor Pflugerville-Round Rock, Round Rock-Austin 1, Pflugerville-Austin 2 |
| Dallas 500 kV | below 100 MW | 500 -> 800 MW | Reconductor Waco-Riesel |

The strict limit at all three POIs is set by the same Point Comfort transformer. Before any project is added, that element is at 109.5% of Rate A against a 110% limit, and the load's distribution factor on it is under 3%. The strict limit therefore flags an existing near-limit element that needs attention whatever is connected, not a constraint of any one POI. The study's other weak spot is the loss of Point Comfort-Wadsworth, which leaves 116.0% loading and 0.873 pu at Palacios before any project. Every large load worsens that event, and at Dallas 900 MW it no longer solves. The report lists that event and every other set-aside violation.

| Solar + BESS (Odessa 230 kV) | Existing network | With 3 transformer additions |
|---|---|---|
| New project-related violations (P0 + P1, 4 scenarios) | 33 | 1 |
| Highest P1 loading with project, peak / light load (discharging) | 140.1% / 151.0% | 115.5% / 128.2% |
| Synchronous fault level at the POI | 3,068 MVA, 7.70 kA | 4,430 MVA, 11.12 kA |
| Short-circuit ratio (synchronous MVA / 600 MW) | 5.1 | 7.4 |
| Inverter contribution, existing IBR (upper bound) / project | +7.25 / +1.90 kA | +8.60 / +1.90 kA |

![Large-load limits by upgrade round](report/figures/large_load_curves.png)

![DC vs AC screening](report/figures/dc_vs_ac.png)

![Solar + BESS impact by scenario](report/figures/gen_interconnect.png)

## How to run

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                      # downloads the case once (checksum-verified)
python scripts/run_study.py              # full study, about 20 minutes on a 4-core laptop -> results/
python scripts/make_report.py            # report/STUDY_REPORT.md + report/figures/
python scripts/print_headlines.py        # numbers quoted in this README
python scripts/build_pdf.py              # optional PDF (pip install markdown==3.11.4 xhtml2pdf==0.2.29)
python scripts/run_study.py --quick      # reduced study used in CI -> results_quick/
```

`TPS_WORKERS` sets the number of worker processes (default 4).

CI (GitHub Actions, `ubuntu-24.04`) runs the tests, which include AC N-1 of every event on the published case, plus a reduced study: DC screening of every P1 event, AC on the DC top 300, one large-load POI with coarser steps and one solar + BESS scenario. The full study runs locally, and its outputs are committed in `results/`.

Layout: `tps/` (solver and study library), `scripts/` (entry points), `config/study.json` (study case, POIs, plant, scenarios), `tests/`, `results/` (CSV + JSON outputs), `report/` (generated report and figures).

## Tests

* **Power flow.**
  * Matches pandapower on the IEEE 9/14/30-bus cases and the case9 known solution.
  * Reproduces the published ACTIVSg2000 solution.
  * Enforces reactive limits and releases them when they stop binding.
  * Computes loading as the larger end's MVA over Rate A.
  * Redispatch respects unit limits, skips wind and solar, and skips units outside the energised network.
* **Contingency engine.**
  * An outage equals a direct solve without the element.
  * Every branch, unit and shunt is an event.
  * Islanded load is counted as lost.
  * Unit trips are redispatched.
  * Non-convergence is reported with its violation.
  * AC N-1 of every event on the published case finds low, high and deviation violations against the P1 limits.
  * LODF and PTDF match DC power flows exactly.
  * Post-outage project distribution factors are correct, and the 3% impact threshold holds.
  * Attribution rules work, and results do not depend on event order or worker count.
* **Studies.**
  * Two-bus short-circuit hand calculation, using a machine on its own MVA base with an inverter unit excluded.
  * Capacitor banks are capacitive and switch.
  * A parallel transformer is in service and shares flow.
  * Corridor reconductoring happens once, before a new circuit.
  * The case9 large-load search restarts and finds both limits.
  * The plant injects its rated output within its reactive range, and the generation study runs on case30.
  * The light-load switching rule clears high voltage.
  * Runs are deterministic, and the committed results agree with the committed summary.

## Scope and limitations

* **Test system.** ACTIVSg2000 is an entirely synthetic public test case on the Texas footprint. It does not represent the actual ERCOT grid, and no ERCOT, utility or market data are used. This is independent study work, not a utility or ISO study.
* **Criteria and ratings.**
  * Voltage criteria follow the text of ERCOT Planning Guide 4.1.1.4.
  * The emergency rating (1.10 x Rate A), the attribution margins and the impact screen are assumptions.
  * Upgrade parameters (reconductor x1.5 rating, bank sizing) are assumptions.
  * Event categories use TPL-001 naming; this is not a compliance assessment.
* **Events.**
  * Studied: P0 and P1 (one branch, one generating unit or one shunt device).
  * Not studied: P2 (bus section, breaker, or opening a line section), P3 (unit outage followed by another single element), P4 (stuck breaker), P5 (protection failure), P6 (two overlapping single contingencies) and P7 (common-structure double circuit).
  * The large-load and solar + BESS studies use screened P1 sets: the DC screen plus local events and every event that violated before the project.
* **Physics.**
  * Steady state: no dynamics, transient stability or EMT, so ride-through and inverter control behaviour are not assessed.
  * Case shunts do not switch after a contingency; the new project banks do.
  * Short-circuit values are a Thevenin estimate with an assumed machine reactance, and the inverter contribution is an upper bound.
* **Dispatch.** Units are redispatched by participation factors, not by security-constrained economic dispatch, and unit commitment is held fixed.
* **Tool.** The power flow, contingency engine and screens are written in Python for this study, and pandapower is used to cross-check the solver. This is not PSS/E or PowerWorld, but the workflow follows the same steps: case build, validation, contingency list, monitored elements, criteria and mitigation.

## Credits and licences

* **ACTIVSg2000.** A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, Texas A&M Electric Grid Test Case Repository; distributed with MATPOWER; licensed **CC BY 4.0**.
  * Reference: A.B. Birchfield et al., "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," IEEE Trans. Power Systems 32(4), 3258-3265, 2017, doi:10.1109/TPWRS.2016.2616385.
  * The case file is downloaded at run time from MATPOWER release 8.0 and verified by SHA-256. It is not redistributed here.
* **pandapower** (BSD-3-Clause), used for the IEEE test cases and the solver cross-check.
* NumPy, SciPy, pandas, NetworkX and Matplotlib.
* Code in this repository: MIT licence.
