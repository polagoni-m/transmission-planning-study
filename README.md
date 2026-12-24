# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

ERCOT-style steady-state planning study on a public 2000-bus synthetic grid of Texas. It covers AC power flow, N-1 contingency analysis with TPL-001-style P1 events and PTDF/LODF screening, a large-load (data-center) interconnection study with tested upgrades, and a solar + battery storage interconnection impact study with a short-circuit estimate. The report is generated from the scripts' own outputs: [report/STUDY_REPORT.md](report/STUDY_REPORT.md), also as a [PDF](report/STUDY_REPORT.pdf).

## Headline results

| Study | Result |
|---|---|
| Solar + BESS, Odessa 230 kV: non-convergent outages | Adding the 400 MW solar + 200 MW BESS plant makes the loss of the **Odessa 1 8 - Odessa 1 0 transformer** unsolvable in both discharging scenarios. The 25 MW sweep shows this event stops solving from **550 MW** of plant output at peak load and from **525 MW** at light load. Long before that it is unacceptable: Del Rio 1 (115 kV), at 0.941 pu for this outage without the plant (0.929 pu at light load), first drops below the 0.90 pu P1 floor at **225 MW** of plant output at peak and **175 MW** at light load, and is at 0.770 pu (0.766 pu) at the last output that still solves. A parallel Odessa 1 8 - Odessa 1 0 transformer (the second tested upgrade) clears it. |
| Solar + BESS, all violations | Full N-1 before and after the plant in 4 dispatch scenarios: **20 new project-related violations** on the existing network (peak discharging 11, light-load discharging 8, light-load charging 1, peak charging 0). After three tested Odessa transformer additions, **2 violations remain** (peak discharging, low voltage: Odessa 6 at 0.892 pu, San Angelo 1 at 0.888 pu); they are reported, not mitigated. Short-circuit ratio from synchronous sources: **5.1** on the existing network, **7.4** with the transformers. |
| Solver check | Newton-Raphson AC solver written for this study. It reproduces the published ACTIVSg2000 solution to a median \|dV\| of **4.0e-06 pu** (max 6.6e-05 pu), with 164 units at a reactive limit and none on the wrong side of its setpoint. |
| Study case | Published loads x1.05: **70,465 MW** of load, 1,751 MW of losses (2.48%), highest P0 loading 88.6% of Rate A, 0 P0 exceedances. Slack unit Wadsworth 3 at 1,218.6 MW against a Pmax of 1,354.3 MW (an assumed 10% reserve is kept on it); every online unit within Pmin/Pmax. |
| N-1 (P1) | **3,785 events solved in full AC**: 3,206 lines and transformers, 430 generating units (including wind, solar and the slack unit) and 149 shunt devices. 0 events with thermal violations, 75 with voltage violations, 0 non-convergent in the study case (the light-load scenarios have one pre-existing non-convergent event; see the solar + BESS table), 450 island-forming (5 with load loss). Separately, 37 events carry an 8% voltage-stability review flag. Highest loading 108.5% of Rate A; voltages 0.822-1.096 pu. Slack output over all events 1,130.2-1,382.9 MW; 2 events end above its Pmax (largest: Point Comfort 2-Wadsworth, 1,382.9 MW). |
| DC vs AC | PTDF/LODF screening of every event: worst-loading correlation r = 0.967 with AC, mean absolute difference 0.38 pp, branch-flow R^2 1.00000 over 9,165,174 flow points. No AC thermal events to recall at this load level; 132 events DC-flagged at >= 90% of the limit. |
| Large load, strict limit (no new violation anywhere) | Abilene 230 kV **100 MW**, Round Rock 230 kV **300 MW**, Dallas 500 kV **200 MW**, each confirmed with full N-1 (all 3,785 events). Abilene and Round Rock are set by the Wichita Falls 4-1 transformer, already at 108.5% of Rate A (limit 110%) for the loss of Wichita Falls-Olney before any load; the next 100 MW step takes it to 110.06% (Abilene) and 110.34% (Round Rock), so these limits sit on a margin of a fraction of a percent; Dallas by Nacogdoches 115 kV, 0.894 pu before the load, for the loss of Garrison-Henderson. Strict limits fall as background load rises (x1.00 / x1.03 / x1.05): Abilene 200 / 200 / 100, Round Rock 900 / 900 / 300, Dallas 600 / 300 / 200 MW. x1.05 is a load-growth assumption, not a forecast. The 10% slack reserve is also an assumption: with a 0 / 5 / 10 / 20% reserve (same method, screened search plus full N-1 confirmation, `scripts/slack_reserve_sensitivity.py`) the strict limits are Abilene 200 / 200 / 100 / 100, Round Rock 400 / 300 / 300 / 200 and Dallas 100 / 100 / 200 / 200 MW, and the attributable limits do not change. |
| Large load, attributable limit (violations the load materially affects) | Round Rock **900 -> 1,500 MW** with three tested reconductors; Dallas **600 -> 900 MW** with two; Abilene **200 -> 800 MW** with a second Abilene-Albany circuit and two reconductors. Every one of these limits, in every round, passes a full N-1 check (all 3,785+ events). Pass/fail is monotonic in MW in every round. At the Round Rock 1,500 MW limit the largest slack output over the full N-1 check is 1,411.7 MW, above its 1,354.3 MW Pmax; the assumed 10% reserve does not cover that loss change. |

Every value above is printed by `python scripts/print_headlines.py` from `results/`.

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
    D --> H[Large-load study<br/>100 MW steps, strict and<br/>attributable limits, upgrades,<br/>full N-1 check of every limit]
    D --> I[Solar + BESS study<br/>4 dispatch scenarios, full N-1,<br/>+/-0.95 pf, short circuit]
    D --> K[Load-level sensitivity<br/>x1.00 / x1.03]
    K --> J
    G --> J[results/ + report/STUDY_REPORT.md]
    H --> J
    I --> J
```

* **Criteria.** Voltage criteria follow ERCOT Planning Guide 4.1.1.4: 0.95-1.05 pu pre-contingency and 0.90-1.05 pu post-contingency. Under PG 4.1.1.4(1)(c), a post-contingency deviation above 8% at a load-serving bus above 100 kV calls for further voltage-stability analysis; it is not a limit. The study reports it as a **voltage-stability review flag**, counted separately and outside every pass/fail decision. The guide gives no formula, so |V post - V pre| / V pre is an assumption here, and "radial" (a bus with one neighbour) is narrower than the guide's exclusion. Thermal limits are 100% of Rate A for P0 and 110% of Rate A for P1; that emergency rating is assumed, because the case has no Rate B. Every bus and branch at or above 100 kV is monitored.
* **Solver.** Polar Newton-Raphson with a sparse Jacobian. Reactive limits are enforced by PV/PQ switching, and a bus is released back to PV when its limit stops binding. If two buses keep trading states, they are switched one at a time. The case's second units at a bus are modelled as separate generators, each with its fuel from `genfuel`. The solver is cross-checked against pandapower on the IEEE 9/14/30-bus cases (the tests hold voltages to 1e-8 pu).
* **P1 engine.** The engine covers every in-service branch, every generating unit of 1 MW or more (including the slack unit), and every shunt device. The energised network is the largest connected part. Island-forming outages report their load loss, and lost MW are shared among energised dispatchable units; wind and solar are never redispatched. Each event is solved from a warm start, then a DC-angle start, then a flat start. Events are solved in parallel worker processes.
* **Dispatch and slack.** Added or lost MW are shared by dispatchable units in proportion to Pmax, within Pmin/Pmax. The slack unit is scheduled at or below 90% of its Pmax, so it has room for post-contingency loss changes, and the loss change it picks up in each solved study case is moved back to the other units. When generation must fall below the online Pmin (light load, a new plant), gas units are decommitted, smallest first, then coal; every online unit stays within its limits.
* **Project attribution.** The **strict limit** counts any new or worsened thermal or voltage violation, or new non-convergence, anywhere. The **attributable limit** counts the violations the project materially affects. That means overloads where the project's post-outage distribution factor is 3% or more, and voltage violations within five buses of the POI or after the outage of a branch that carries at least 3% of the project. It also counts every new non-convergence, wherever it is. The distribution factor is (flow with the project - flow without) / project MW, from the actual redispatch. Both limits are the highest step below the first failing step. Every set-aside violation, for both projects, is listed in the report.
* **Large-load search.** A 0.98 pf constant-power load steps up in 100 MW increments. Each step solves a screened P1 set in AC (DC-flagged events, the DC top 40, outages within two buses of the POI and every event that violated before the load). **Every reported limit, strict and attributable, at every POI, load level and round, is then confirmed with full N-1** (all 3,785+ events in AC) at its last passing step; if the full check fails, the limit drops one step and is checked again. After each upgrade, the search restarts from 100 MW so every lower load is rechecked. Upgrade options (all assumed):
  * reconductor a whole corridor once (Rate A x1.5);
  * then add a circuit or transformer;
  * a parallel circuit for an outage that does not solve;
  * a switched capacitor or reactor sized from the bus's synchronous fault level.
* **Solar + BESS.** The plant controls voltage with +/-0.95 pf capability. It is studied in four scenarios: peak load and 70% light load, each with the BESS discharging or charging. The light-load case is reached in 5% steps under a stated capacitor-switching rule (77 case capacitors switched out), and the same rule is applied again after the plant is added. The short-circuit estimate counts synchronous machines (x''d 0.20 pu on each machine's MVA base, c = 1.1). Inverter contributions are stated separately: existing IBR at 1.2 x rated current as an upper bound, and the project at 1.2 x rated current.

## Results

| P1 summary (study case) | Value |
|---|---|
| Events solved in AC (branch / unit / shunt) | 3,785 (3,206 / 430 / 149) |
| Thermal / low-voltage / high-voltage violations | 0 / 48 / 113 |
| 8% voltage-stability review flags (not violations) | 92 at 37 events |
| Non-convergent events | 0 |
| Island-forming outages (with load loss) | 450 (5) |
| Highest loading; voltage range | 108.5% of Rate A; 0.822-1.096 pu |
| Slack output over all events (Pmax 1,354.3 MW) | 1,130.2-1,382.9 MW; 2 events above Pmax |

| Large-load POI | Strict limit, existing | Attributable limit, existing -> upgraded | Tested upgrades (attributable) |
|---|---|---|---|
| Abilene 230 kV | 100 MW | 200 -> 800 MW | Second Abilene-Albany circuit; reconductor both Abilene-Albany circuits; reconductor Waco-Riesel |
| Round Rock 230 kV | 300 MW | 900 -> 1,500 MW | Reconductor Pflugerville-Round Rock, Round Rock-Austin 1, Pflugerville-Austin 2 |
| Dallas 500 kV | 200 MW | 600 -> 900 MW | Reconductor Waco-Riesel and Mansfield-Glen Rose |

The strict limits are set by existing near-limit elements, not by the POIs. The Wichita Falls 4-1 transformer sits at 108.5% of Rate A for the loss of Wichita Falls-Olney before any load, against a 110% limit, and the load's distribution factor on it is under 3%. Dallas is set by a pre-existing low voltage at Nacogdoches, which drops from 0.894 pu to 0.883 pu at 300 MW. Because these elements move with the background load, the strict limits depend on the load level. At x1.00 they are 200 MW at Abilene, 900 MW at Round Rock and 600 MW at Dallas. The attributable limits are unchanged at Abilene and Round Rock; Dallas falls from 1,300 MW at x1.00 to 600 MW at x1.05. At x1.00 the screened search passed 1,400 MW, but the full N-1 check found Del Rio 230 kV at 1.055 pu for the loss of Glen Rose 1 3 - Glen Rose 1 0 (project distribution factor 4.45%), an outage the screen had not selected, so the limit is 1,300 MW.

| Solar + BESS (Odessa 230 kV) | Existing network | With 3 transformer additions |
|---|---|---|
| New project-related violations, peak discharging / peak charging / light discharging / light charging | 11 / 0 / 8 / 1 | 2 / 0 / 0 / 0 |
| Non-convergent outages with the project | Odessa 1 8 - Odessa 1 0 in both discharging scenarios (new) | none new; one pre-existing light-load event (Bruni 1 0 - Laredo 2 0) does not solve with or without the plant |
| Highest P1 loading with project, peak / light load (discharging) | 139.9% / 147.2% | 109.5% / 134.7% |
| Synchronous fault level at the POI | 3,068 MVA, 7.70 kA | 4,430 MVA, 11.12 kA |
| Short-circuit ratio (synchronous MVA / 600 MW) | 5.1 | 7.4 |
| Inverter contribution, existing IBR (upper bound) / project | +7.25 / +1.90 kA | +8.60 / +1.90 kA |

The two violations that remain are low voltages in peak discharging: Odessa 6 at 0.892 pu for the loss of Odessa 6-Goldsmith (0.894 pu before the project), and San Angelo 1 at 0.888 pu for the loss of San Angelo 2-San Angelo 1. The light-load 134.7% is Burnet-Buchanan Dam for the loss of Marble Falls-Buchanan Dam, already 122.9% before the project. The project's distribution factor on it is 2.3%, under the 3% screen, so it is set aside and listed in the report (Appendix D).

The light-load scenarios also carry one pre-existing non-convergent event, the loss of Bruni 1 0 - Laredo 2 0. It does not solve without the plant in any round. The light-load capacitor rule has switched out the 24 Mvar Freer capacitor two buses away, and with that capacitor back in the event solves (lowest voltage 0.948 pu), so this is a reactive shortage created by the stated switching rule. It is not new with the project and is not counted against it; the report lists it round by round.

![Large-load limits by upgrade round](report/figures/large_load_curves.png)

![DC vs AC screening](report/figures/dc_vs_ac.png)

![Solar + BESS impact by scenario](report/figures/gen_interconnect.png)

## How to run

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                      # downloads the case once (checksum-verified)
python scripts/run_study.py              # full study (over an hour on a shared 4-worker laptop) -> results/
python scripts/make_report.py            # report/STUDY_REPORT.md + report/figures/
python scripts/print_headlines.py        # numbers quoted in this README
python scripts/slack_reserve_sensitivity.py   # limits with a 0/5/10/20% slack reserve -> results/
python scripts/build_pdf.py              # optional PDF (pip install markdown==3.11.4 xhtml2pdf==0.2.29)
python scripts/run_study.py --quick      # reduced study used in CI -> results_quick/
```

`TPS_WORKERS` sets the number of worker processes (default 4).

CI (GitHub Actions, `ubuntu-24.04`) runs the tests, which include AC N-1 of every event on the published case, plus a reduced study: DC screening of every P1 event, AC on the DC top 300, one large-load POI with coarser steps, one solar + BESS scenario and one sensitivity load level. The full study runs locally, and its outputs are committed in `results/`.

Layout: `tps/` (solver and study library), `scripts/` (entry points), `config/study.json` (study case, POIs, plant, scenarios), `tests/`, `results/` (CSV + JSON outputs), `report/` (generated report and figures).

## Tests

* **Power flow.**
  * Matches pandapower on the IEEE 9/14/30-bus cases and the case9 known solution.
  * Reproduces the published ACTIVSg2000 solution.
  * Enforces reactive limits and releases them when they stop binding.
  * Computes loading as the larger end's MVA over Rate A.
  * Redispatch respects unit limits, skips wind and solar, and skips units outside the energised network.
  * Rate A matches an independent parse of the case file, and no bus is frozen by the cycling guard.
  * The study-case slack output stays within Pmin and 90% of Pmax; in the light-load scenario every online unit is within its limits.
  * Decommitment takes gas units before coal even when the coal unit is smaller, and never the slack unit.
  * Slack-above-Pmax / below-Pmin counts and the units-outside-limits count are checked on synthetic data.
* **Contingency engine.**
  * An outage equals a direct solve without the element.
  * Every branch, unit and shunt is an event.
  * Islanded load is counted as lost.
  * Unit trips are redispatched.
  * Non-convergence is reported with its violation.
  * AC N-1 of every event on the published case finds low, high and deviation violations against the P1 limits.
  * LODF and PTDF match DC power flows exactly.
  * Project distribution factors equal (flow with - flow without) / MW, follow units held at a limit, and are correct after an outage; the 3% threshold holds.
  * The voltage impact rule (five buses or 3% on the outaged branch) holds, and a new non-convergence counts wherever it is.
  * The 8% deviation is a review flag, not a violation; a 10% voltage rise and a 10% voltage drop are both flagged.
  * Events that violated before the project are always re-run in the large-load search.
  * Attribution rules work, and results do not depend on event order or worker count.
* **Studies.**
  * Two-bus short-circuit hand calculation, using a machine on its own MVA base with an inverter unit excluded.
  * Capacitor banks are capacitive, switch in at low voltage and switch out above their upper setting.
  * A parallel transformer is in service and shares flow.
  * Corridor reconductoring happens once, before a new circuit.
  * The case9 large-load search restarts and finds both limits; each load step is slack-balanced.
  * Synthetic pass/fail patterns: a pass above the first failure marks the search non-monotonic, the strict limit never rises past its first failure, and the full N-1 check lowers a limit one step at a time until a step passes.
  * The load-level sensitivity applies each load factor (case30).
  * The plant injects its rated output within its reactive range, and the generation study runs full N-1 before and after the plant on case30.
  * A 40 MW plant on case30 creates overloads that the case without it does not have, so the study compares against the pre-project case; upgrades are replayed on a fresh copy of each scenario; capacitors are re-switched on the grid with the plant.
  * The collapse sweep reports the last solved and first failed output, the lowest voltage at each step and the first step below the voltage floor.
  * The light-load switching rule clears high voltage and switches a capacitor back in solely where its own bus is low, so it cannot cycle.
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
  * The large-load search solves screened P1 sets at each step (the DC screen plus local events and every event that violated before the load); every reported limit is then confirmed with full N-1. The solar + BESS study solves every P1 event before and after the plant.
  * The 8% deviation review flag is reported; the further voltage-stability analysis it calls for is not performed.
* **Physics.**
  * Steady state: no dynamics, transient stability or EMT, so ride-through and inverter control behaviour are not assessed.
  * Case shunts do not switch after a contingency; the new project banks do.
  * Short-circuit values are a Thevenin estimate with an assumed machine reactance, and the inverter contribution is an upper bound.
* **Distribution factors.** The project factors come from the actual redispatch, which also carries the change in losses. In the DC model that remainder is taken at the slack bus (Wadsworth), so factors on branches near it carry an error of that order. Withdrawing the remainder at the load buses instead changes a branch factor by at most 12.92 percentage points over 152 large-load steps and solar + BESS scenarios, and changes the impact decision for none of the counted violations.
* **Dispatch.** Units are redispatched by participation factors, not by security-constrained economic dispatch. Commitment follows a fixed decommitment order, not a unit-commitment optimisation.
* **Tool.** The power flow, contingency engine and screens are written in Python for this study, and pandapower is used to cross-check the solver. This is not PSS/E or PowerWorld, but the workflow follows the same steps: case build, validation, contingency list, monitored elements, criteria and mitigation.

## Credits and licences

* **ACTIVSg2000.** A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, Texas A&M Electric Grid Test Case Repository; distributed with MATPOWER; licensed **CC BY 4.0**.
  * Reference: A.B. Birchfield et al., "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," IEEE Trans. Power Systems 32(4), 3258-3265, 2017, doi:10.1109/TPWRS.2016.2616385.
  * The case file is downloaded at run time from MATPOWER release 8.0 and verified by SHA-256. It is not redistributed here.
* **pandapower** (BSD-3-Clause), used for the IEEE test cases and the solver cross-check.
* NumPy, SciPy, pandas, NetworkX and Matplotlib.
* Code in this repository: MIT licence.
