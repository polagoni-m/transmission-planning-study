# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

Steady-state reliability assessment with TPL-001-style P0/P1 events, a large-load (data-center) interconnection study and a solar + battery storage interconnection impact study.

> Study system: ACTIVSg2000, a public, entirely synthetic 2000-bus test case on the footprint of Texas (Texas A&M Electric Grid Test Case Repository, CC BY 4.0). It does not represent the actual ERCOT grid; no ERCOT or utility data are used. Criteria and ratings are stated assumptions. Power flow: a Newton-Raphson AC solver written for this study, cross-checked against pandapower and the published case solution.

## 1. Executive summary

* **Base case.** Re-solving the published case reproduces its stored voltages to a median of 4.0e-06 pu (maximum 6.6e-05 pu) with 164 units at a reactive limit and none on the wrong side of its setpoint. The study case (published loads x1.05) carries 70,465 MW of load with 1,775 MW of losses (2.52% of load); P0 has 0 thermal and 0 voltage exceedances (highest loading 88.5% of Rate A, voltages 0.964-1.040 pu).
* **N-1 (P1).** 3,785 single-element events solved in full AC (3,206 branch, 430 generating unit, 149 shunt): 1 event with thermal violations, 76 with voltages outside 0.90-1.05 pu, 39 with a voltage deviation above 8%, 0 non-convergent, 450 island-forming. Highest post-contingency loading 116.0% of Rate A; voltages 0.819-1.096 pu.
* **DC screening vs AC.** PTDF/LODF screening of every event took 6.3 seconds versus 48 seconds for full AC on 4 worker processes. Worst-loading correlation r = 0.968, mean absolute difference 0.38 percentage points; the DC flag set (>= 90% of the limit) holds 100% of the AC thermal-violation events.
* **Large load at ABILENE 230** (230 kV): strict limit 100 MW on the existing network (overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.21% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1"); attributable limit 200 MW. With tested upgrades: attributable 800 MW after 3 upgrades; best strict 100 MW (round 0).
* **Large load at ROUND ROCK 230** (230 kV): strict limit < 100 MW on the existing network (overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.06% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1"); attributable limit 900 MW. With tested upgrades: attributable 1,200 MW after 3 upgrades; best strict < 100 MW (round 0).
* **Large load at DALLAS 500** (500 kV): strict limit < 100 MW on the existing network (overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.05% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1"); attributable limit 500 MW. With tested upgrades: attributable 800 MW after 1 upgrade; best strict 100 MW (round 3).
* **Solar + BESS at ODESSA 230** (400 MW solar + 200 MW BESS): 1 new P0 and 32 new P1 project-related violations across 4 dispatch scenarios on the existing network; 1 after 3 tested upgrade(s). Short-circuit ratio from synchronous sources: 5.1 on the existing network, 7.4 with the recommended upgrades.

![Study overview](figures/hero.png)

## 2. Study system and data

| Item | Value |
|---|---|
| Case | ACTIVSg2000 (synthetic, Texas footprint), MATPOWER format |
| Source | `https://raw.githubusercontent.com/MATPOWER/matpower/8.0/data/case_ACTIVSg2000.m` |
| SHA-256 | `8d00618de8fd10bf35a599f59d2deebfecd0d86e28fcff73219ad7c4ebab860b` |
| Buses / branches (lines + transformers) | 2000 / 3206 (2345 + 861) |
| Generating units in service / total | 432 / 544 |
| Units in service by fuel (published dispatch) | coal 22 (8,645 MW), hydro 20 (2,436 MW), ng 288 (43,457 MW), nuclear 4 (4,822 MW), solar 17 (402 MW), wind 81 (8,962 MW) |
| Loads / shunt capacitors / shunt reactors | 1125 / 145 (18,764 Mvar) / 4 |
| Voltage levels (kV) | 13.2, 13.8, 18, 20, 22, 24, 115, 161, 230, 500 |
| Published case load / generation / losses (MW) | 67,109.2 / 68,726.4 / 1,617.2 |

Every unit in the case is modelled as a generator with its fuel from the case's `genfuel` field, including second units that share a bus. Wind and solar output is a scenario input; the other units are redispatched.

Licence and credit: ACTIVSg2000 by A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, CC BY 4.0; reference: Birchfield et al., "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," IEEE Trans. Power Systems 32(4), 2017, doi:10.1109/TPWRS.2016.2616385. pandapower (BSD-3-Clause) is used to load the small IEEE test cases and to cross-check the solver in the tests.

## 3. Study criteria and assumptions

| Criterion | Value |
|---|---|
| P0 thermal limit | 100% of Rate A (normal rating) |
| P1 thermal limit | 100% of the emergency rating, assumed = 1.10 x Rate A (110% of Rate A; the case has no Rate B) |
| Loading measure | larger of the from-end and to-end apparent power (MVA) / rating |
| P0 voltage range | 0.95-1.05 pu |
| P1 voltage range | 0.90-1.05 pu |
| P1 voltage deviation | abs(V post - V pre) / V pre above 8% at a load-serving, non-radial bus >= 100 kV |
| Monitored elements | energised buses and branches >= 100 kV (1551 buses, 2749 branches) |
| P1 events | every in-service branch (line or transformer), every in-service generating unit at or above 1 MW (all fuels, including the slack unit), every in-service shunt device |
| Island-forming outages | energised network = largest connected part; the rest is de-energised, its load reported as consequential load loss, its generation redispatched |
| Loss of the slack unit | the largest remaining synchronous unit becomes the slack; the lost MW are redispatched |
| Non-convergence | warm start, then DC-angle start, then flat start; still failing = reported as non-convergent |
| Unit response | lost or added MW shared by energised dispatchable units (not wind/solar) in proportion to Pmax within Pmin/Pmax; slack absorbs losses |
| Reactive limits | PV/PQ switching per bus with release when a limit stops binding; cycling handled one bus at a time |
| Shunts | case shunts fixed in P0/P1 (no post-contingency switching); light-load scenarios set case capacitors by the switching rule in section 7; new project banks switch automatically (in below 0.97 pu, out above 1.03 pu) |
| Project attribution | new violation, or pre-existing violation worsened by > 2 pp loading / > 0.01 pu / > 1 points of deviation; new voltage violations counted beyond 0.005 pu of the limit; any event that solved before the project and does not with it is a new collapse |
| Strict limit (headline) | largest load step below the first step with any counted violation, anywhere in the monitored system |
| Project-impact screen (attributable limit) | an overload counts if the project's post-outage distribution factor on the branch is >= 3%; a voltage or deviation violation counts if the bus is within 5 buses of the POI; a non-convergent event counts if the outaged element is within 5 buses or carries >= 3% of the project's output |

Voltage criteria follow the text of ERCOT Planning Guide Section 4.1.1.4 (version of 29 October 2026): 0.95-1.05 pu pre-contingency, 0.90-1.05 pu post-contingency, and a post-contingency deviation above 8% at a load-serving bus above 100 kV (radial buses excluded). The guide lets a transmission owner specify other limits; here the guide values apply to every monitored bus. The thermal ratings, the attribution margins and the impact screen are assumptions of this study. Event categories use NERC TPL-001 naming. These are study assumptions, not a compliance assessment.

## 4. Study case and base-case (P0) results

Study case: published ACTIVSg2000 loads scaled by 1.05 (P and Q), standing in for load growth over the planning horizon (assumption). The increase is redispatched across dispatchable units in proportion to Pmax within their limits; wind and solar stay at their case output. The 3,355 MW increase is redispatched (unplaced: 0.0 MW). Remaining upward headroom on committed units: 9,122 MW.

| Quantity | Study case |
|---|---|
| Load (MW / Mvar) | 70,464.7 / 19,965.1 |
| Generation (MW) | 72,239.2 |
| Losses (MW, % of load) | 1,774.5 (2.52%) |
| Power-balance mismatch (MW) | 0.0e+00 |
| Monitored voltage min / mean / max (pu) | 0.9640 / 0.9991 / 1.0400 |
| Highest branch loading | 88.5% of Rate A (BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1) |
| P0 thermal / voltage exceedances | 0 / 0 |
| Units at a reactive limit / on the wrong side of setpoint | 168 / 0 |

Case validation: re-solving the published case gives median / 95th-percentile / maximum |dV| of 4.0e-06 / 1.6e-05 / 6.6e-05 pu against the voltages stored in the case file (largest angle difference 0.046 deg).

![Base case](figures/base_case.png)

## 5. Contingency analysis (P1)

| Result | Value |
|---|---|
| P1 events defined / solved in AC | 3,785 / 3,785 |
| Branch / unit / shunt events | 3,206 / 430 / 149 |
| Converged / non-convergent | 3,785 / 0 |
| Solved from a fallback start | 0 |
| Island-forming outages (with load loss) | 450 (5) |
| Largest consequential load loss (MW) | 45.9 |
| Events where the slack unit moved | 2 |
| Events with thermal / voltage / deviation violations | 1 / 76 / 39 |
| Thermal / low-V / high-V / deviation violations | 2 / 56 / 110 / 96 |
| Distinct overloaded elements / buses with a voltage violation | 2 / 144 |
| Highest post-contingency loading | 116.0% of Rate A |
| Lowest / highest post-contingency voltage | 0.819 / 1.096 pu |
| AC solve time | 48 s (13 ms per event, parallel workers) |

Worst 12 events by post-contingency loading:

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Deviation |
|---|---|---|---|---|---|---|---|
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | 116.0 | BAY CITY 0 - WADSWORTH 1 ckt 1 | 0.873 | 1.040 | 2 | 3 | 3 |
| Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1 | 109.5 | POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 | 0.963 | 1.040 | 0 | 0 | 0 |
| Open GREGORY 0 - CORPUS CHRISTI 1 0 ckt 1 | 108.2 | GREGORY 1 - GREGORY 0 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | 107.3 | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 0.956 | 1.040 | 0 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 107.2 | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 107.2 | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 2 | 106.7 | BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 1 | 106.7 | BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 2 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 ckt 2 | 106.4 | THOMPSONS 2 - THOMPSONS 1 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 ckt 1 | 106.4 | THOMPSONS 2 - THOMPSONS 1 ckt 2 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 0 - SUGAR LAND 2 0 ckt 1 | 106.4 | SUGAR LAND 3 1 - MISSOURI CITY 2 0 ckt 1 | 0.953 | 1.040 | 0 | 0 | 0 |
| Open NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 2 | 105.7 | NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |

Lowest-voltage events (10):

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Deviation |
|---|---|---|---|---|---|---|---|
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 90.3 | SANDIA 0 - GEORGE WEST 0 ckt 1 | 0.819 | 1.040 | 0 | 5 | 5 |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.846 | 1.040 | 0 | 1 | 2 |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.852 | 1.040 | 0 | 3 | 3 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | 116.0 | BAY CITY 0 - WADSWORTH 1 ckt 1 | 0.873 | 1.040 | 2 | 3 | 3 |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.874 | 1.040 | 0 | 18 | 19 |
| Trip Capacitor PHARR 0 (283 Mvar) | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.877 | 1.040 | 0 | 7 | 11 |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.879 | 1.085 | 0 | 4 | 2 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.880 | 1.040 | 0 | 3 | 3 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | 91.9 | JACKSONVILLE 2 0 - RUSK 0 ckt 1 | 0.881 | 1.040 | 0 | 2 | 3 |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | 101.2 | BISHOP 0 - KINGSVILLE 0 ckt 1 | 0.881 | 1.040 | 0 | 1 | 1 |

Highest-voltage events (10):

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Deviation |
|---|---|---|---|---|---|---|---|
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.964 | 1.096 | 0 | 20 | 0 |
| Trip Reactor MIAMI 0 (-185 Mvar) | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.964 | 1.088 | 0 | 19 | 0 |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.879 | 1.085 | 0 | 4 | 2 |
| Open BEEVILLE 0 - GOLIAD 0 ckt 1 | 97.0 | KENEDY 1 - KENEDY 0 ckt 1 | 0.946 | 1.083 | 0 | 1 | 0 |
| Open ANSON 0 - STAMFORD 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.964 | 1.081 | 0 | 1 | 0 |
| Open WILLS POINT 0 - TERRELL 1 1 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.941 | 1.078 | 0 | 1 | 0 |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | 90.3 | CEDAR CREEK 1 2 - CEDAR CREEK 1 1 ckt 1 | 0.964 | 1.078 | 0 | 2 | 0 |
| Open ODESSA 4 0 - MIDLAND 3 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.964 | 1.074 | 0 | 1 | 0 |
| Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | 94.3 | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 0.964 | 1.074 | 0 | 1 | 0 |
| Open MERCEDES 0 - SANTA MARIA 0 ckt 1 | 88.5 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.944 | 1.073 | 0 | 1 | 0 |

The complete P1 violation list is in Appendix B and `results/n1_violations.csv`. Low-voltage and deviation cases are candidates for local reactive support or a second source; high voltages after the loss of a reactor or a heavily loaded line point to reactor or capacitor switching. These pre-existing conditions are the reference against which both projects are measured.

![Worst P1 events](figures/n1_worst.png)

### DC (PTDF/LODF) screening compared with full AC

| Statistic | Value |
|---|---|
| Events compared (converged, non-islanding) | 3,335 |
| AC thermal-violation events / DC over-limit events | 1 / 0 |
| DC-flagged events (>= 90% of limit) | 133 |
| AC thermal events found: DC over limit / DC flagged | 0% / 100% |
| 20 AC-worst events inside the DC top N | top 50: 19 of 20, top 100: 19 of 20, top 200: 20 of 20, top 400: 20 of 20 |
| Worst-loading Pearson r / mean abs. difference | 0.968 / 0.38 pp |
| Branch-flow points compared | 9,165,174 |
| Flow mean abs. error / 95th pct abs. error / R^2 | 0.04 MW / 0.14 MW / 1.00000 |
| Screening time vs AC time | 6.3 seconds vs 48 seconds |

The linear screen is applied to the solved AC base case with each branch's base Mvar held constant, so it follows active-power redistribution; voltage violations and non-convergence are AC effects it does not see, which is why every screened event set is re-solved in full AC.

![DC vs AC](figures/dc_vs_ac.png)

## 6. Large-load (data-center) interconnection study

A constant-power load at 0.98 power factor (lagging) is added at each candidate POI in 100 MW steps up to 3000 MW. Each step is redispatched and solved for P0 and for a screened P1 set (DC-flagged events, DC top-40, every outage within 2 buses of the POI, and every event that violated before the project) in full AC. Two limits are reported: the **strict limit** (no new or worsened violation of any kind, anywhere) and the **attributable limit** (violations the project materially affects, section 3). After each round the governing attributable violation selects one upgrade and the search restarts from the first step, so every lower load is rechecked with the upgrade in place. Upgrade options (assumed): reconductor every circuit of an overloaded corridor once (Rate A x1.5, R x0.7), then one more circuit or transformer; one more circuit for a non-convergent branch outage; a switched shunt capacitor (reactor for high voltage) sized at 3% of the bus's synchronous fault MVA, rounded to 25 Mvar (25-300 Mvar), switching in below 0.97 pu and out above 1.03 pu.

### POI ABILENE 230: ABILENE 2 0 (230 kV, West-central Texas)

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation |
|---|---|---|---|---|---|
| 0 | existing network | 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.21% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 200 MW | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 300 MW |
| 1 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1 | 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.21% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 200 MW | 600 | overload on ABILENE 2 0 - ALBANY 1 1 ckt 1 (new) (121.69% of Rate A) for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 700 MW |
| 2 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5 | 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.21% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 200 MW | 600 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.25% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 700 MW |
| 3 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5; Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 | 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.20% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 200 MW | 800 | overload on ABILENE 2 0 - ALBANY 1 1 ckt 1 (new) (111.83% of Rate A) for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 900 MW |

The strict limit is set by an overload of POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1", which is already at 109.5% of Rate A under that outage before any load is added (limit 110%); at 200 MW it reaches 110.21% of Rate A. The violation fails the impact screen, so it marks a near-limit element of the existing system that added load anywhere nearby pushes over, rather than a constraint of this POI.

Violations set aside by the impact screen during the search: 362 records (unique list in Appendix C; every record in `results/large_load_set_aside_ABILENE_230.csv`).
Largest set-aside voltage effect: PALACIOS 0 (115 kV) at 0.846 pu for "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" at 900 MW (round 3), 0.873 pu before the load.

### POI ROUND ROCK 230: ROUND ROCK 3 1 (230 kV, Central Texas (north of Austin))

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation |
|---|---|---|---|---|---|
| 0 | existing network | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.06% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (115.19% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" at 1,000 MW |
| 1 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5 | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.06% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 1,000 | overload on ROUND ROCK 3 1 - AUSTIN 1 1 ckt 1 (113.03% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 ckt 1" at 1,100 MW |
| 2 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5 | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.05% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 1,100 | overload on PFLUGERVILLE 1 - AUSTIN 2 1 ckt 1 (110.11% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 ckt 1" at 1,200 MW |
| 3 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (1 circuit): Rate A x1.5 | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.03% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 1,200 | non-convergence for "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" at 1,300 MW |

The strict limit is set by an overload of POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1", which is already at 109.5% of Rate A under that outage before any load is added (limit 110%); at 100 MW it reaches 110.06% of Rate A. The violation fails the impact screen, so it marks a near-limit element of the existing system that added load anywhere nearby pushes over, rather than a constraint of this POI.

Violations set aside by the impact screen during the search: 768 records (unique list in Appendix C; every record in `results/large_load_set_aside_ROUND_ROCK_230.csv`).
Largest set-aside voltage effect: PALACIOS 0 (115 kV) at 0.800 pu for "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" at 1200 MW (round 2), 0.873 pu before the load.

### POI DALLAS 500: DALLAS 1 0 (500 kV, North Texas (Dallas))

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation |
|---|---|---|---|---|---|
| 0 | existing network | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.05% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 500 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.90% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 600 MW |
| 1 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.04% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 800 | overload on WACO 1 1 - WACO 3 0 ckt 1 (111.09% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 900 MW |
| 2 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5; Reconductor WACO 3 0 - WACO 1 1 (1 circuit): Rate A x1.5 | < 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.04% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 100 MW | 800 | overload on MANSFIELD 0 - GLEN ROSE 1 0 ckt 1 (110.12% of Rate A) for "Open GRANBURY 1 0 - GLEN ROSE 1 0 ckt 1" at 900 MW |
| 3 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5; Reconductor WACO 3 0 - WACO 1 1 (1 circuit): Rate A x1.5; Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (1 circuit): Rate A x1.5 | 100 | overload on POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 (110.47% of Rate A) for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1" at 200 MW | 800 | low voltage on TEMPLE 1 1 (161 kV) (0.894 pu) for "Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1" at 900 MW |

The strict limit is set by an overload of POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 for "Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1", which is already at 109.5% of Rate A under that outage before any load is added (limit 110%); at 100 MW it reaches 110.05% of Rate A. The violation fails the impact screen, so it marks a near-limit element of the existing system that added load anywhere nearby pushes over, rather than a constraint of this POI.

Violations set aside by the impact screen during the search: 1013 records (unique list in Appendix C; every record in `results/large_load_set_aside_DALLAS_500.csv`).
Largest set-aside voltage effect: PALACIOS 0 (115 kV) at 0.800 pu for "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" at 800 MW (round 1), 0.873 pu before the load.
Set-aside non-convergence: "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" stops solving from 900 MW (round 1); the project's distribution factor on the outaged element is 1.4% and the element is more than 5 buses from the POI.

![Large-load limits by upgrade round](figures/large_load_curves.png)

## 7. Solar + BESS interconnection impact study

Project: 400 MW solar PV + 200 MW battery storage behind one POI at ODESSA 1 10 (230 kV, West Texas (Permian Basin)). The plant regulates the POI voltage to its pre-project value within +/-0.95 power factor at 600 MW (assumed reactive capability). Its output displaces other units by participation-factor redispatch. Each scenario is compared with the same case without the project on the same screened P1 event set (both cases' DC screens, every outage within three buses of the POI, loss of the plant). P0 and P1 are both evaluated in every scenario and reported separately.

Light-load capacitor switching rule (stated assumption): load is lowered from the study case in 5% steps; after each step, while any monitored bus is above 1.05 pu, the in-service case capacitor at the highest-voltage bus is switched out, and while any monitored bus is below 0.95 pu a switched-out capacitor at the lowest-voltage bus is switched back in. Case reactors stay in service.

| Scenario | Dispatch |
|---|---|
| SP_DIS | Study-case peak load, project solar at 100%, BESS discharging at 100% |
| SP_CHG | Study-case peak load, project solar at 100%, BESS charging at 100% |
| LL_DIS | Light load (70% of study-case load, lowered in 5% steps with the capacitor switching rule), existing wind and solar at 100% of Pmax, project solar at 100%, BESS discharging |
| LL_CHG | Light load (70% of study-case load, lowered in 5% steps with the capacitor switching rule), existing wind and solar at 100% of Pmax, project solar at 100%, BESS charging |

**Round 0**: network existing; new project-related violations 33; set aside by the impact screen 16.

| Scenario | Load MW | Wind+solar MW | Caps out | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | New P0 / P1 | P1 events |
|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 600 | 103 | 88.5 / 88.2 | 116.0 / 140.1 | 0.873-1.067 / 0.873-1.054 | 0 / 8 | 241 |
| SP_CHG | 70,465 | 9,364 | 0 | 200 | 20 | 88.5 / 88.4 | 116.0 / 116.2 | 0.873-1.067 / 0.875-1.059 | 0 / 1 | 232 |
| LL_DIS | 49,325 | 9,364 | 62 | 600 | 118 | 91.5 / 96.6 | 124.6 / 151.0 | 0.913-1.084 / 0.855-1.066 | 1 / 17 | 150 |
| LL_CHG | 49,325 | 9,364 | 62 | 200 | 23 | 91.5 / 91.4 | 124.6 / 128.8 | 0.913-1.084 / 0.875-1.074 | 0 / 6 | 142 |

New project-related violations (round 0):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.876 pu | 0.894 pu |  |
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | voltage deviation | NOTREES 0 (115 kV) | 8.5% deviation | new |  |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 112.53% of Rate A | new | 39.0% |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.877 pu | new |  |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 10.0% deviation | new |  |
| SP_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -35.5% |
| SP_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | MONAHANS 1 0 - ODESSA 4 0 ckt 1 | 118.75% of Rate A | new | 12.2% |
| SP_DIS | P1 | Open ODESSA 1 10 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 140.10% of Rate A | new | 53.6% |
| SP_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 8.8% deviation | new |  |
| LL_DIS | P0 | System intact (P0) | low voltage | DEL RIO 1 (115 kV) | 0.934 pu | new |  |
| LL_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | voltage deviation | ODESSA 6 0 (115 kV) | 8.9% deviation | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 122.68% of Rate A | new | 39.0% |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.855 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.883 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 10.4% deviation | new |  |
| LL_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -35.3% |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | MONAHANS 1 0 - ODESSA 4 0 ckt 1 | 116.96% of Rate A | new | 12.2% |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.895 pu | new |  |
| LL_DIS | P1 | Open ODESSA 1 10 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 150.99% of Rate A | new | 53.7% |
| LL_DIS | P1 | Open ODESSA 1 10 - STERLING CITY 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.882 pu | new |  |
| LL_DIS | P1 | Open CHRISTOVAL 0 - DEL RIO 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.885 pu | new |  |
| LL_DIS | P1 | Open SILVER 0 - ROSCOE 5 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 117.39% of Rate A | new | 36.8% |
| LL_DIS | P1 | Open SILVER 0 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 114.98% of Rate A | new | 36.9% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 115.64% of Rate A | new | 37.6% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 8.9% deviation | new |  |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 11.9% deviation | new |  |
| LL_DIS | P1 | Trip Capacitor DEL RIO 0 (65 Mvar) | low voltage | DEL RIO 1 (115 kV) | 0.892 pu | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 0 (230 kV) | 0.893 pu | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.875 pu | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 9.4% deviation | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | SONORA 0 (115 kV) | 8.8% deviation | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 10.7% deviation | new |  |
| LL_CHG | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 8.6% deviation | new |  |

**Round 1**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; new project-related violations 14; set aside by the impact screen 14.

| Scenario | Load MW | Wind+solar MW | Caps out | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | New P0 / P1 | P1 events |
|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 600 | 104 | 88.5 / 88.2 | 116.0 / 116.9 | 0.873-1.062 / 0.876-1.054 | 0 / 3 | 241 |
| SP_CHG | 70,465 | 9,364 | 0 | 200 | 23 | 88.5 / 88.4 | 116.0 / 116.0 | 0.873-1.062 / 0.875-1.056 | 0 / 1 | 233 |
| LL_DIS | 49,325 | 9,364 | 62 | 600 | 117 | 92.2 / 91.3 | 123.2 / 133.4 | 0.913-1.079 / 0.870-1.066 | 1 / 4 | 147 |
| LL_CHG | 49,325 | 9,364 | 62 | 200 | 25 | 92.2 / 91.5 | 123.2 / 126.6 | 0.913-1.079 / 0.872-1.072 | 0 / 5 | 143 |

New project-related violations (round 1):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.890 pu | new |  |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 8.9% deviation | new |  |
| SP_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -40.6% |
| SP_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 9.1% deviation | new |  |
| LL_DIS | P0 | System intact (P0) | low voltage | DEL RIO 1 (115 kV) | 0.940 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.870 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 9.2% deviation | new |  |
| LL_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -40.4% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 11.3% deviation | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 0 (230 kV) | 0.890 pu | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.872 pu | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | SANDERSON 0 (115 kV) | 9.7% deviation | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | SONORA 0 (115 kV) | 9.1% deviation | new |  |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 11.1% deviation | 8.1% deviation |  |

**Round 2**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; new project-related violations 4; set aside by the impact screen 12.

| Scenario | Load MW | Wind+solar MW | Caps out | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | New P0 / P1 | P1 events |
|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 600 | 80 | 88.5 / 88.2 | 115.6 / 115.7 | 0.875-1.068 / 0.882-1.054 | 0 / 1 | 242 |
| SP_CHG | 70,465 | 9,364 | 0 | 200 | 18 | 88.5 / 88.4 | 115.6 / 115.5 | 0.875-1.068 / 0.879-1.064 | 0 / 0 | 234 |
| LL_DIS | 49,325 | 9,364 | 62 | 600 | 90 | 95.3 / 89.0 | 121.2 / 130.7 | 0.913-1.084 / 0.913-1.072 | 0 / 3 | 148 |
| LL_CHG | 49,325 | 9,364 | 62 | 200 | 21 | 95.3 / 89.6 | 121.2 / 124.3 | 0.913-1.084 / 0.913-1.080 | 0 / 0 | 144 |

New project-related violations (round 2):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.888 pu | 0.900 pu |  |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 (new) | 119.94% of Rate A | new | 38.2% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 9.7% deviation | new |  |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 (new) | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 119.94% of Rate A | new | 38.2% |

**Round 3**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10; new project-related violations 1; set aside by the impact screen 10.

| Scenario | Load MW | Wind+solar MW | Caps out | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | New P0 / P1 | P1 events |
|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 600 | 80 | 88.5 / 88.2 | 115.5 / 115.5 | 0.876-1.066 / 0.884-1.054 | 0 / 0 | 242 |
| SP_CHG | 70,465 | 9,364 | 0 | 200 | 19 | 88.5 / 88.4 | 115.5 / 115.3 | 0.876-1.066 / 0.879-1.062 | 0 / 0 | 235 |
| LL_DIS | 49,325 | 9,364 | 62 | 600 | 89 | 96.8 / 89.1 | 120.2 / 128.2 | 0.913-1.082 / 0.913-1.072 | 0 / 1 | 153 |
| LL_CHG | 49,325 | 9,364 | 62 | 200 | 22 | 96.8 / 92.0 | 120.2 / 122.8 | 0.913-1.082 / 0.913-1.079 | 0 / 0 | 150 |

New project-related violations (round 3):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | voltage deviation | DEL RIO 1 (115 kV) | 9.3% deviation | new |  |

Recommended mitigation set (round 3): Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10; 1 new project-related violation(s) remain.

### Short-circuit contribution

Method: Thevenin impedance of the positive-sequence network (series impedances, line charging and loads neglected) with every in-service synchronous unit as x''d = 0.20 pu on its own MVA base (assumed), voltage factor c = 1.10 (IEC 60909 style). Wind, solar and the project are inverter-based: each is a current source of 1.2 x rated current (assumed), stated separately and added as an upper bound. Project rated apparent power: 632 MVA.

| Quantity | Existing network | With recommended upgrades |
|---|---|---|
| Synchronous fault level at the POI (MVA) | 3,068 | 4,430 |
| Fault current from synchronous sources (kA) | 7.70 | 11.12 |
| Existing wind/solar contribution, upper bound (kA) | 7.25 | 8.60 |
| Project contribution (kA) | 1.90 | 1.90 |
| Total with project, upper bound (kA) | 16.86 | 21.62 |
| Short-circuit ratio (synchronous MVA / project MW) | 5.1 | 7.4 |

![Solar + BESS](figures/gen_interconnect.png)

## 8. Conclusions

* The study case meets the P0 criteria (highest loading 88.5% of Rate A, 0 voltage exceedances). P1 analysis of 3,785 events finds 1 thermal-violation event, 76 voltage-range events, 39 deviation events and 0 non-convergent events.
* PTDF/LODF screening tracks the AC worst loading with r = 0.968 (mean difference 0.38 pp) in 6.3 seconds against 48 seconds of AC, which supports DC ranking with AC verification in the repeated project studies; voltage and convergence problems still need AC.
* ABILENE 230: strict limit 100 MW and attributable limit 200 MW on the existing network; with Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5; Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 the attributable limit is 800 MW (strict 100 MW).
* ROUND ROCK 230: strict limit < 100 MW and attributable limit 900 MW on the existing network; with Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (1 circuit): Rate A x1.5 the attributable limit is 1,200 MW (strict < 100 MW).
* DALLAS 500: strict limit < 100 MW and attributable limit 500 MW on the existing network; with Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 the attributable limit is 800 MW (strict < 100 MW).
* The 400 MW solar + 200 MW BESS project produces 33 new project-related violations on the existing network and 1 with Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10.

## 9. Scope and limitations

* Public synthetic test case; no ERCOT, utility or market data. Ratings: case Rate A, assumed emergency rating.
* Steady state: no dynamics, transient stability or EMT studies.
* Event categories: P0 and P1 (loss of one branch, one generating unit or one shunt device). Not studied: P2 (bus section, breaker or opening of a line section without a fault), P3 (unit outage followed by another single element), P4 (stuck breaker), P5 (protection failure), P6 (two overlapping single contingencies) and P7 (common-structure double circuit).
* Shunts do not switch after a contingency (except the new project banks, which switch automatically).
* Dispatch by participation factors, not security-constrained economic dispatch; no unit commitment changes.
* Large-load and solar + BESS P1 sets are screened (DC ranking plus local events), not exhaustive.
* Upgrade options are tested electrically; costs, routing and outage scheduling are out of scope.
* Short-circuit values are a Thevenin estimate with assumed machine reactances, not a full IEC 60909 study.

## Appendix A. Reproducibility

Run `python scripts/run_study.py` then `python scripts/make_report.py`. Total stage runtime 20.1 min on a laptop with four worker processes. Per-event results: `results/n1_results.csv`; violations: `results/n1_violations.csv`; large-load search steps: `results/large_load_curve_*.csv`; solar + BESS tables: `results/gen_round*_table.csv`; all headline values: `results/summary.json`.

## Appendix B. P1 violations (pre-project study case)

All 264 violations:

| Event | Type | Element | Value |
|---|---|---|---|
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | ODONNELL 0 (115 kV) | 0.898 pu |
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | voltage deviation | ODONNELL 0 (115 kV) | 10.6% deviation |
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | voltage deviation | LAMESA 0 (115 kV) | 8.3% deviation |
| Open DEL RIO 1 - SANDERSON 0 ckt 1 | high voltage | SANDERSON 0 (115 kV) | 1.065 pu |
| Open GARDEN CITY 0 - BIG SPRING 4 0 ckt 1 | high voltage | GARDEN CITY 0 (115 kV) | 1.052 pu |
| Open MIDLAND 1 0 - GARDEN CITY 0 ckt 1 | high voltage | GARDEN CITY 0 (115 kV) | 1.053 pu |
| Open ODESSA 4 0 - MIDLAND 3 0 ckt 1 | high voltage | MIDLAND 3 0 (115 kV) | 1.074 pu |
| Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.894 pu |
| Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | voltage deviation | ODESSA 6 0 (115 kV) | 10.3% deviation |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | SHEFFIELD 0 (115 kV) | 1.051 pu |
| Open SHEFFIELD 0 - OZONA 0 ckt 1 | high voltage | OZONA 0 (115 kV) | 1.062 pu |
| Open STANTON 0 - LENORAH 0 ckt 1 | voltage deviation | STANTON 0 (115 kV) | 10.2% deviation |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | ODESSA 1 10 (230 kV) | 1.060 pu |
| Open SAVOY 1 - BELLS 0 ckt 1 | low voltage | BELLS 0 (161 kV) | 0.898 pu |
| Open SAVOY 1 - BELLS 0 ckt 1 | voltage deviation | GORDONVILLE 0 (161 kV) | 8.2% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | voltage deviation | POTTSBORO 0 (161 kV) | 9.0% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | voltage deviation | BELLS 0 (161 kV) | 10.4% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | voltage deviation | DENISON 2 0 (161 kV) | 9.5% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | voltage deviation | DENISON 1 0 (161 kV) | 10.0% deviation |
| Open IOWA PARK 0 - WICHITA FALLS 2 0 ckt 1 | high voltage | IOWA PARK 0 (161 kV) | 1.070 pu |
| Open IOWA PARK 0 - WICHITA FALLS 2 0 ckt 1 | high voltage | ELECTRA 0 (161 kV) | 1.056 pu |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | voltage deviation | MEMPHIS 0 (161 kV) | 10.4% deviation |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | voltage deviation | CHILDRESS 0 (161 kV) | 8.9% deviation |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | voltage deviation | PANHANDLE 6 0 (161 kV) | 11.6% deviation |
| Open HOWE 0 - SHERMAN 3 0 ckt 1 | voltage deviation | SHERMAN 3 0 (161 kV) | 8.4% deviation |
| Open HOWE 0 - PROSPER 0 ckt 1 | high voltage | HOWE 0 (161 kV) | 1.059 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 2 0 (500 kV) | 1.060 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 4 0 (500 kV) | 1.052 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 3 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | WHITE DEER 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 1 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | MIAMI 0 (500 kV) | 1.061 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | MIAMI 1 (161 kV) | 1.052 pu |
| Open SANTA ANNA 0 - COLEMAN 0 ckt 1 | high voltage | SANTA ANNA 0 (115 kV) | 1.063 pu |
| Open ABILENE 4 0 - ABILENE 6 0 ckt 1 | high voltage | ABILENE 4 0 (115 kV) | 1.073 pu |
| Open ANSON 0 - LUEDERS 0 ckt 1 | high voltage | STAMFORD 0 (115 kV) | 1.053 pu |
| Open ANSON 0 - STAMFORD 0 ckt 1 | high voltage | STAMFORD 0 (115 kV) | 1.081 pu |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | voltage deviation | SAN ANGELO 1 0 (115 kV) | 9.8% deviation |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | voltage deviation | BALLINGER 0 (115 kV) | 8.2% deviation |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | voltage deviation | MILES 0 (115 kV) | 9.2% deviation |
| Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.074 pu |
| Open ROSCOE 5 1 - ROSCOE 4 0 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.056 pu |
| Open ROSCOE 3 0 - ROSCOE 5 1 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.051 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | SANDERSON 0 (115 kV) | 1.054 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.067 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | DEL RIO 1 (115 kV) | 1.051 pu |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | low voltage | UVALDE 0 (115 kV) | 0.846 pu |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | voltage deviation | UVALDE 0 (115 kV) | 14.7% deviation |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | voltage deviation | SABINAL 0 (115 kV) | 8.7% deviation |
| Open BRACKETTVILLE 2 0 - LAUGHLIN A F B 0 ckt 1 | high voltage | BRACKETTVILLE 1 0 (115 kV) | 1.054 pu |
| Open BRACKETTVILLE 2 0 - LAUGHLIN A F B 0 ckt 1 | high voltage | LAUGHLIN A F B 0 (115 kV) | 1.054 pu |
| Open KEMPNER 0 - LAMPASAS 0 ckt 1 | high voltage | LOMETA 0 (115 kV) | 1.053 pu |
| Open KEMPNER 0 - LAMPASAS 0 ckt 1 | high voltage | LAMPASAS 0 (115 kV) | 1.067 pu |
| Open ROSCOE 1 0 - ROSCOE 3 0 ckt 1 | high voltage | ROSCOE 3 0 (115 kV) | 1.058 pu |
| Open SABINAL 0 - UVALDE 0 ckt 1 | high voltage | SABINAL 0 (115 kV) | 1.059 pu |
| Open MENARD 0 - JUNCTION 0 ckt 1 | high voltage | JUNCTION 0 (115 kV) | 1.051 pu |
| Open EDINBURG 3 0 - MISSION 4 1 ckt 1 | low voltage | RIO GRANDE CITY 0 (115 kV) | 0.899 pu |
| Open EDINBURG 3 0 - MISSION 4 1 ckt 1 | voltage deviation | RIO GRANDE CITY 0 (115 kV) | 8.0% deviation |
| Open MERCEDES 0 - SANTA MARIA 0 ckt 1 | high voltage | SANTA MARIA 0 (115 kV) | 1.073 pu |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | low voltage | KINGSVILLE 0 (115 kV) | 0.881 pu |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | voltage deviation | KINGSVILLE 0 (115 kV) | 9.4% deviation |
| Open PEARSALL 1 - CRYSTAL CITY 0 ckt 1 | voltage deviation | CRYSTAL CITY 0 (115 kV) | 8.5% deviation |
| Open BEEVILLE 0 - GOLIAD 0 ckt 1 | high voltage | GOLIAD 0 (115 kV) | 1.083 pu |
| Open RIO HONDO 0 - SEBASTIAN 2 0 ckt 1 | high voltage | RIO HONDO 0 (115 kV) | 1.060 pu |
| Open CORPUS CHRISTI 6 0 - CORPUS CHRISTI 5 0 ckt 1 | high voltage | CORPUS CHRISTI 5 0 (115 kV) | 1.059 pu |
| Open LAREDO 2 0 - LAREDO 3 0 ckt 1 | high voltage | LAREDO 2 0 (115 kV) | 1.063 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | GEORGE WEST 0 (115 kV) | 0.887 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | PREMONT 0 (115 kV) | 0.819 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | FREER 0 (115 kV) | 0.834 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | THREE RIVERS 0 (115 kV) | 0.850 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | SAN DIEGO 0 (115 kV) | 0.831 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | voltage deviation | GEORGE WEST 0 (115 kV) | 8.9% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | voltage deviation | PREMONT 0 (115 kV) | 20.1% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | voltage deviation | FREER 0 (115 kV) | 18.4% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | voltage deviation | THREE RIVERS 0 (115 kV) | 13.5% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | voltage deviation | SAN DIEGO 0 (115 kV) | 17.4% deviation |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | high voltage | PREMONT 0 (115 kV) | 1.067 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | high voltage | FREER 0 (115 kV) | 1.085 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | low voltage | THREE RIVERS 0 (115 kV) | 0.898 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | low voltage | SAN DIEGO 0 (115 kV) | 0.879 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | voltage deviation | THREE RIVERS 0 (115 kV) | 8.7% deviation |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | voltage deviation | SAN DIEGO 0 (115 kV) | 12.6% deviation |
| Open THREE RIVERS 0 - SAN DIEGO 0 ckt 1 | high voltage | FREER 0 (115 kV) | 1.051 pu |
| Open FALLS CITY 0 - PLEASANTON 0 ckt 1 | high voltage | FALLS CITY 0 (115 kV) | 1.050 pu |
| Open ATASCOSA 0 - LYTLE 0 ckt 1 | high voltage | LYTLE 0 (115 kV) | 1.054 pu |
| Open OILTON 1 - OILTON 0 ckt 1 | high voltage | OILTON 0 (500 kV) | 1.065 pu |
| Open FORT WORTH 23 0 - FORT WORTH 24 0 ckt 1 | high voltage | FORT WORTH 24 0 (161 kV) | 1.073 pu |
| Open MABANK 2 3 - MABANK 2 2 ckt 1 | high voltage | MABANK 2 2 (115 kV) | 1.058 pu |
| Open TERRELL 1 1 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.059 pu |
| Open TERRELL 2 0 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 0 (161 kV) | 1.059 pu |
| Open TERRELL 2 0 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.059 pu |
| Open WILLS POINT 0 - TERRELL 1 1 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.078 pu |
| Open GORDON 0 - DE LEON 0 ckt 1 | high voltage | DE LEON 0 (161 kV) | 1.056 pu |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | voltage deviation | TROY 0 (161 kV) | 8.1% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | voltage deviation | TEMPLE 2 0 (161 kV) | 9.8% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | voltage deviation | TEMPLE 1 1 (161 kV) | 10.6% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | voltage deviation | TEMPLE 3 0 (161 kV) | 9.5% deviation |
| Open TEMPLE 1 1 - TEMPLE 3 0 ckt 1 | voltage deviation | TEMPLE 3 0 (161 kV) | 8.3% deviation |
| Open BRIDGEPORT 1 - BRIDGEPORT 0 ckt 1 | voltage deviation | BRIDGEPORT 1 (161 kV) | 9.3% deviation |
| Open GRANBURY 2 1 - GRANBURY 2 0 ckt 1 | voltage deviation | GRANBURY 2 1 (161 kV) | 8.2% deviation |
| Open COPPERAS COVE 1 - COPPERAS COVE 0 ckt 1 | voltage deviation | COPPERAS COVE 1 (161 kV) | 10.2% deviation |
| Open CONVERSE 0 - UNIVERSAL CITY 0 ckt 1 | high voltage | CONVERSE 0 (115 kV) | 1.057 pu |
| Open SAN ANTONIO 40 0 - SAN ANTONIO 34 0 ckt 1 | high voltage | SAN ANTONIO 34 0 (115 kV) | 1.056 pu |
| Open AUSTIN 10 0 - AUSTIN 17 0 ckt 1 | high voltage | AUSTIN 10 0 (115 kV) | 1.063 pu |
| Open AUSTIN 37 0 - LEANDER 2 0 ckt 1 | high voltage | LEANDER 2 0 (115 kV) | 1.055 pu |
| Open BRENHAM 2 - BRENHAM 1 ckt 1 | voltage deviation | BRENHAM 2 (115 kV) | 9.1% deviation |
| Open LA GRANGE 2 - FAYETTEVILLE 0 ckt 1 | voltage deviation | FAYETTEVILLE 0 (115 kV) | 8.7% deviation |
| Open GONZALES 0 - NIXON 0 ckt 1 | high voltage | GONZALES 0 (115 kV) | 1.071 pu |
| Open HUTTO 0 - GEORGETOWN 1 0 ckt 1 | high voltage | GEORGETOWN 1 0 (115 kV) | 1.072 pu |
| Open WASHINGTON 0 - CHAPPELL HILL 0 ckt 1 | high voltage | WASHINGTON 0 (115 kV) | 1.055 pu |
| Open NAVASOTA 0 - WASHINGTON 0 ckt 1 | high voltage | WASHINGTON 0 (115 kV) | 1.063 pu |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | high voltage | GONZALES 0 (115 kV) | 1.070 pu |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | high voltage | CUERO 1 0 (115 kV) | 1.078 pu |
| Open LEANDER 2 0 - AUSTIN 33 0 ckt 1 | high voltage | LEANDER 2 0 (115 kV) | 1.060 pu |
| Open KENEDY 1 - KENEDY 0 ckt 1 | low voltage | KENEDY 1 (115 kV) | 0.884 pu |
| Open KENEDY 1 - KENEDY 0 ckt 1 | voltage deviation | KENEDY 1 (115 kV) | 11.5% deviation |
| Open COMFORT 0 - BOERNE 2 1 ckt 1 | voltage deviation | COMFORT 0 (115 kV) | 8.9% deviation |
| Open NURSERY 2 - NURSERY 1 ckt 1 | voltage deviation | NURSERY 2 (115 kV) | 8.9% deviation |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | WHARTON 1 0 - WADSWORTH 0 ckt 1 | 115.79% of Rate A |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | BAY CITY 0 - WADSWORTH 1 ckt 1 | 116.04% of Rate A |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PORT O CONNOR 0 (115 kV) | 0.894 pu |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SEADRIFT 0 (115 kV) | 0.883 pu |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PALACIOS 0 (115 kV) | 0.873 pu |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PORT O CONNOR 0 (115 kV) | 9.3% deviation |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SEADRIFT 0 (115 kV) | 10.3% deviation |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PALACIOS 0 (115 kV) | 11.6% deviation |
| Open CONROE 2 0 - CONROE 4 0 ckt 1 | high voltage | CONROE 2 0 (115 kV) | 1.064 pu |
| Open HOUSTON 30 0 - HOUSTON 54 0 ckt 1 | high voltage | HOUSTON 30 0 (115 kV) | 1.055 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | BAY CITY 1 (115 kV) | 0.861 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | SWEENY 0 (115 kV) | 0.852 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | BRAZORIA 0 (115 kV) | 0.872 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | voltage deviation | BAY CITY 1 (115 kV) | 15.6% deviation |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | voltage deviation | SWEENY 0 (115 kV) | 14.8% deviation |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | voltage deviation | BRAZORIA 0 (115 kV) | 11.3% deviation |
| Open BAY CITY 1 - SWEENY 0 ckt 1 | voltage deviation | SWEENY 0 (115 kV) | 9.2% deviation |
| Open GANADO 0 - EDNA 0 ckt 1 | high voltage | GANADO 0 (115 kV) | 1.060 pu |
| Open FREEPORT 1 2 - FREEPORT 1 1 ckt 1 | voltage deviation | FREEPORT 3 0 (115 kV) | 8.1% deviation |
| Open FREEPORT 1 2 - FREEPORT 3 0 ckt 1 | voltage deviation | FREEPORT 3 0 (115 kV) | 8.2% deviation |
| Open MADISONVILLE 0 - CENTERVILLE 0 ckt 1 | high voltage | CENTERVILLE 0 (115 kV) | 1.069 pu |
| Open ARP 0 - TYLER 2 0 ckt 1 | voltage deviation | ARP 0 (115 kV) | 8.6% deviation |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.898 pu |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | voltage deviation | POLLOK 0 (115 kV) | 8.3% deviation |
| Open PALESTINE 2 0 - TENNESSEE COLONY 0 ckt 1 | low voltage | PALESTINE 2 0 (115 kV) | 0.899 pu |
| Open TYLER 4 1 - TYLER 8 0 ckt 1 | voltage deviation | TYLER 8 0 (115 kV) | 9.1% deviation |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 9.2% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.892 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.891 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.889 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.898 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | GARRISON 0 (115 kV) | 10.5% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ETOILE 0 (115 kV) | 8.9% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 10.2% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 3 0 (115 kV) | 8.9% deviation |
| Open SHIRO 2 - SHIRO 1 ckt 1 | voltage deviation | SHIRO 2 (115 kV) | 8.1% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 1 2 (115 kV) | 0.881 pu |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 2 0 (115 kV) | 0.890 pu |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | voltage deviation | PALESTINE 1 0 (115 kV) | 8.7% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | voltage deviation | JACKSONVILLE 1 2 (115 kV) | 13.1% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | voltage deviation | JACKSONVILLE 2 0 (115 kV) | 10.9% deviation |
| Open CROCKETT 0 - GRAPELAND 0 ckt 1 | high voltage | GRAPELAND 0 (115 kV) | 1.051 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.888 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | OAKWOOD 0 (115 kV) | 0.900 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.880 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | BUFFALO 0 (115 kV) | 9.2% deviation |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | OAKWOOD 0 (115 kV) | 8.5% deviation |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | TEAGUE 0 (115 kV) | 10.1% deviation |
| Trip MCCAMEY 1 1 unit 1 (wind, 208 MW) | high voltage | DEL RIO 0 (230 kV) | 1.053 pu |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | SHEFFIELD 0 (115 kV) | 1.051 pu |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | SHEFFIELD 0 (115 kV) | 1.051 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | RALLS 2 0 (161 kV) | 1.065 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | MEMPHIS 0 (161 kV) | 1.067 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 2 0 (500 kV) | 1.089 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 2 1 (161 kV) | 1.081 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | CHILDRESS 0 (161 kV) | 1.062 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 4 0 (500 kV) | 1.096 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 4 1 (161 kV) | 1.090 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | WHEELER 0 (161 kV) | 1.078 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | SILVERTON 0 (161 kV) | 1.066 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 3 0 (161 kV) | 1.082 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | CROSBYTON 0 (161 kV) | 1.053 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 6 0 (161 kV) | 1.070 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | WHITE DEER 0 (161 kV) | 1.082 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 5 0 (161 kV) | 1.086 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | RALLS 1 0 (500 kV) | 1.078 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | RALLS 1 1 (230 kV) | 1.073 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | RALLS 1 2 (161 kV) | 1.068 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 1 0 (161 kV) | 1.083 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | MIAMI 0 (500 kV) | 1.089 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | MIAMI 1 (161 kV) | 1.081 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | RALLS 2 0 (161 kV) | 1.056 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | MEMPHIS 0 (161 kV) | 1.059 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 2 0 (500 kV) | 1.087 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 2 1 (161 kV) | 1.075 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | CHILDRESS 0 (161 kV) | 1.054 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 4 0 (500 kV) | 1.075 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 4 1 (161 kV) | 1.074 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | WHEELER 0 (161 kV) | 1.075 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | SILVERTON 0 (161 kV) | 1.057 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 3 0 (161 kV) | 1.077 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 6 0 (161 kV) | 1.063 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | WHITE DEER 0 (161 kV) | 1.077 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 5 0 (161 kV) | 1.075 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | RALLS 1 0 (500 kV) | 1.062 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | RALLS 1 1 (230 kV) | 1.058 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | RALLS 1 2 (161 kV) | 1.058 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | PANHANDLE 1 0 (161 kV) | 1.077 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | MIAMI 0 (500 kV) | 1.088 pu |
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | MIAMI 1 (161 kV) | 1.079 pu |
| Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | voltage deviation | SAN ANGELO 1 0 (115 kV) | 9.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 3 0 (115 kV) | 0.874 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 2 0 (115 kV) | 0.877 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 2 0 (115 kV) | 0.884 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 3 0 (115 kV) | 0.888 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | HIDALGO 0 (115 kV) | 0.887 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | SAN JUAN 0 (230 kV) | 0.898 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | SAN JUAN 1 (115 kV) | 0.892 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | LA JOYA 0 (115 kV) | 0.899 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | WESLACO 0 (115 kV) | 0.889 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | ELSA 0 (115 kV) | 0.888 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MISSION 3 0 (115 kV) | 0.885 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | PHARR 0 (115 kV) | 0.897 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 1 0 (115 kV) | 0.884 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | DONNA 0 (115 kV) | 0.886 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 1 0 (115 kV) | 0.884 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | RIO GRANDE CITY 0 (115 kV) | 0.887 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | PENITAS 0 (115 kV) | 0.893 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MISSION 2 0 (115 kV) | 0.881 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | EDINBURG 3 0 (115 kV) | 10.6% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MCALLEN 2 0 (115 kV) | 10.8% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | EDINBURG 2 0 (115 kV) | 10.3% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MCALLEN 3 0 (115 kV) | 10.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | HIDALGO 0 (115 kV) | 9.8% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MISSION 4 1 (115 kV) | 10.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | SAN JUAN 1 (115 kV) | 10.3% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | LA JOYA 0 (115 kV) | 9.0% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | WESLACO 0 (115 kV) | 10.6% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | ELSA 0 (115 kV) | 9.8% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MISSION 3 0 (115 kV) | 11.0% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | PHARR 0 (115 kV) | 10.6% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | EDINBURG 1 0 (115 kV) | 10.3% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | DONNA 0 (115 kV) | 10.5% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MCALLEN 1 0 (115 kV) | 10.8% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | RIO GRANDE CITY 0 (115 kV) | 9.3% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | PENITAS 0 (115 kV) | 9.2% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | SULLIVAN CITY 0 (115 kV) | 8.9% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | voltage deviation | MISSION 2 0 (115 kV) | 11.0% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | MCALLEN 2 0 (115 kV) | 0.883 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | MCALLEN 3 0 (115 kV) | 0.877 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | HIDALGO 0 (115 kV) | 0.899 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | SAN JUAN 1 (115 kV) | 0.890 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | WESLACO 0 (115 kV) | 0.893 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | PHARR 0 (115 kV) | 0.878 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | DONNA 0 (115 kV) | 0.889 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | MCALLEN 2 0 (115 kV) | 10.2% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | EDINBURG 2 0 (115 kV) | 8.7% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | MCALLEN 3 0 (115 kV) | 11.8% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | HIDALGO 0 (115 kV) | 8.6% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | SAN JUAN 1 (115 kV) | 10.4% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | WESLACO 0 (115 kV) | 10.1% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | ELSA 0 (115 kV) | 8.3% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | PHARR 0 (115 kV) | 12.5% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | DONNA 0 (115 kV) | 10.2% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | MCALLEN 1 0 (115 kV) | 8.9% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | voltage deviation | MISSION 2 0 (115 kV) | 8.2% deviation |

## Appendix C. Large-load violations set aside by the impact screen

Each row is one violation that is new or worsened with the load but fails the impact screen (section 3); it lowers the strict limit but not the attributable limit. Listed once, with the first load step and round where it appeared and the largest value seen.

**ABILENE 230**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1 | overload | POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 | 112.74% of Rate A | 1.5% |  | 200 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.877 pu |  |  | 300 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.877 pu |  |  | 300 | 0 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 114.91% of Rate A | -1.5% | 5 | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.861 pu |  |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.860 pu |  |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.859 pu |  |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.870 pu |  |  | 400 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PALACIOS 0 (115 kV) | 0.846 pu |  |  | 500 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PALACIOS 0 (115 kV) | 14.2% deviation |  |  | 500 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | GARRISON 0 (115 kV) | 12.9% deviation |  |  | 500 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 12.4% deviation |  |  | 500 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ALTO 0 (115 kV) | 9.5% deviation |  |  | 500 | 1 |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.060 pu |  |  | 600 | 1 |
| Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 116.24% of Rate A | 2.5% | 2 | 600 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | COLUMBUS 0 - WHARTON 1 1 ckt 1 | 112.22% of Rate A | -1.2% |  | 600 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PORT O CONNOR 0 (115 kV) | 0.875 pu |  |  | 600 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SEADRIFT 0 (115 kV) | 0.862 pu |  |  | 600 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SEADRIFT 0 (115 kV) | 12.2% deviation |  |  | 600 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BAY CITY 1 (115 kV) | 9.5% deviation |  |  | 600 | 1 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 10.8% deviation |  |  | 600 | 1 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | voltage deviation | NACOGDOCHES 3 0 (115 kV) | 9.0% deviation |  |  | 600 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ETOILE 0 (115 kV) | 0.881 pu |  |  | 600 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ETOILE 0 (115 kV) | 10.8% deviation |  |  | 600 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 3 0 (115 kV) | 10.9% deviation |  |  | 600 | 1 |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | DEL RIO 0 (230 kV) | 1.060 pu |  |  | 600 | 1 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | DEL RIO 0 (230 kV) | 1.059 pu |  |  | 600 | 1 |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | MCCAMEY 1 1 (230 kV) | 1.057 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | WHARTON 1 0 - WADSWORTH 0 ckt 1 | 118.87% of Rate A | -0.2% |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PORT O CONNOR 0 (115 kV) | 11.0% deviation |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SWEENY 0 (115 kV) | 9.1% deviation |  |  | 700 | 1 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.888 pu |  |  | 700 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 1 0 (115 kV) | 0.888 pu |  |  | 700 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.874 pu |  |  | 700 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | OAKWOOD 0 (115 kV) | 0.886 pu |  |  | 700 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.866 pu |  |  | 700 | 1 |
| Trip MCCAMEY 1 1 unit 1 (wind, 208 MW) | high voltage | DEL RIO 0 (230 kV) | 1.065 pu |  |  | 700 | 1 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.885 pu |  |  | 800 | 3 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | HUNTINGTON 0 (115 kV) | 0.889 pu |  |  | 800 | 3 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.890 pu |  |  | 800 | 3 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ZAVALLA 0 (115 kV) | 0.888 pu |  |  | 800 | 3 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | SANDERSON 0 (115 kV) | 1.056 pu |  |  | 800 | 3 |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | SANDERSON 0 (115 kV) | 1.055 pu |  |  | 900 | 3 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | BAY CITY 0 - WADSWORTH 1 ckt 1 | 118.23% of Rate A | 0.4% |  | 900 | 3 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 2 (115 kV) | 0.894 pu |  |  | 900 | 3 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BRAZORIA 0 (115 kV) | 8.6% deviation |  |  | 900 | 3 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 1 0 (115 kV) | 8.7% deviation |  |  | 900 | 3 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ZAVALLA 0 (115 kV) | 8.6% deviation |  |  | 900 | 3 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 1 2 (115 kV) | 0.871 pu |  |  | 900 | 3 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | TEAGUE 0 (115 kV) | 11.2% deviation |  |  | 900 | 3 |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | SANDERSON 0 (115 kV) | 1.055 pu |  |  | 900 | 3 |

**ROUND ROCK 230**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1 | overload | POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 | 116.02% of Rate A | 1.9% |  | 100 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PALACIOS 0 (115 kV) | 0.800 pu |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PALACIOS 0 (115 kV) | 18.6% deviation |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | COLUMBUS 0 - WHARTON 1 1 ckt 1 | 117.19% of Rate A | -2.8% |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PORT O CONNOR 0 (115 kV) | 0.847 pu |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SEADRIFT 0 (115 kV) | 0.830 pu |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SEADRIFT 0 (115 kV) | 15.2% deviation |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BAY CITY 1 (115 kV) | 13.2% deviation |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | WHARTON 1 0 - WADSWORTH 0 ckt 1 | 124.17% of Rate A | 0.1% |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PORT O CONNOR 0 (115 kV) | 13.6% deviation |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SWEENY 0 (115 kV) | 12.5% deviation |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | BAY CITY 0 - WADSWORTH 1 ckt 1 | 122.56% of Rate A | 0.5% |  | 600 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.889 pu |  |  | 600 | 0 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 113.47% of Rate A | -0.8% |  | 700 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 0 (500 kV) | 0.852 pu |  |  | 700 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 2 (115 kV) | 0.850 pu |  |  | 700 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BRAZORIA 0 (115 kV) | 11.6% deviation |  |  | 700 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.889 pu |  |  | 700 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 1 (230 kV) | 0.857 pu |  |  | 800 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BRAZORIA 0 (115 kV) | 0.867 pu |  |  | 800 | 0 |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | low voltage | TEMPLE 1 1 (161 kV) | 0.891 pu |  |  | 900 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | EL CAMPO 1 (115 kV) | 10.5% deviation |  |  | 900 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.877 pu |  |  | 900 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.876 pu |  |  | 900 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.874 pu |  |  | 900 | 0 |
| Open PAIGE 0 - BASTROP 2 ckt 1 | overload | PAIGE 0 - BASTROP 2 ckt 2 | 112.38% of Rate A | -2.0% |  | 1000 | 0 |
| Open PAIGE 0 - BASTROP 2 ckt 2 | overload | PAIGE 0 - BASTROP 2 ckt 1 | 112.38% of Rate A | -2.0% |  | 1000 | 0 |
| Open AUSTIN 3 2 - AUSTIN 3 1 ckt 1 | overload | AUSTIN 3 2 - AUSTIN 3 1 ckt 2 | 112.38% of Rate A | -1.7% | 3 | 1000 | 0 |
| Open AUSTIN 3 2 - AUSTIN 3 1 ckt 2 | overload | AUSTIN 3 2 - AUSTIN 3 1 ckt 1 | 112.38% of Rate A | -1.7% | 3 | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BAY CITY 0 (230 kV) | 0.876 pu |  |  | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SWEENY 0 (115 kV) | 0.873 pu |  |  | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 1 0 (500 kV) | 0.876 pu |  |  | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WHARTON 1 2 (115 kV) | 10.2% deviation |  |  | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WHARTON 2 0 (115 kV) | 9.8% deviation |  |  | 1000 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.884 pu |  |  | 1000 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EL CAMPO 1 (115 kV) | 0.887 pu |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BAY CITY 1 (115 kV) | 0.884 pu |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EAGLE LAKE 0 (115 kV) | 0.886 pu |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | HUNGERFORD 0 (115 kV) | 9.1% deviation |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | DAMON 0 (115 kV) | 9.0% deviation |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | EAGLE LAKE 0 (115 kV) | 9.1% deviation |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | NEEDVILLE 0 (115 kV) | 9.3% deviation |  |  | 1100 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | VAN VLECK 0 (115 kV) | 9.0% deviation |  |  | 1100 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ALTO 0 (115 kV) | 8.7% deviation |  |  | 1100 | 1 |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | low voltage | TEMPLE 3 0 (161 kV) | 0.894 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EL CAMPO 0 (230 kV) | 0.892 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | FULSHEAR 0 (115 kV) | 0.893 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 1 2 (115 kV) | 0.893 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EAST BERNARD 0 (115 kV) | 0.892 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 2 0 (115 kV) | 0.890 pu |  |  | 1200 | 2 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WEST COLUMBIA 0 (115 kV) | 8.9% deviation |  |  | 1200 | 2 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | GARRISON 0 (115 kV) | 11.7% deviation |  |  | 1200 | 2 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 11.3% deviation |  |  | 1300 | 3 |

**DALLAS 500**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open POINT COMFORT 1 0 - POINT COMFORT 2 0 ckt 1 | overload | POINT COMFORT 2 1 - POINT COMFORT 1 1 ckt 1 | 114.17% of Rate A | 1.3% |  | 100 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.863 pu |  |  | 200 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.865 pu |  |  | 200 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | WHARTON 1 0 - WADSWORTH 0 ckt 1 | 124.88% of Rate A | 0.0% |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PORT O CONNOR 0 (115 kV) | 0.850 pu |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SEADRIFT 0 (115 kV) | 0.833 pu |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | PALACIOS 0 (115 kV) | 0.800 pu |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SEADRIFT 0 (115 kV) | 15.1% deviation |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PALACIOS 0 (115 kV) | 18.7% deviation |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BAY CITY 1 (115 kV) | 13.5% deviation |  |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.845 pu |  |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.844 pu |  |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.843 pu |  |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.856 pu |  |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ALTO 0 (115 kV) | 10.5% deviation |  |  | 300 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | COLUMBUS 0 - WHARTON 1 1 ckt 1 | 115.19% of Rate A | -1.8% |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | overload | BAY CITY 0 - WADSWORTH 1 ckt 1 | 123.44% of Rate A | 0.3% |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | PORT O CONNOR 0 (115 kV) | 13.4% deviation |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | SWEENY 0 (115 kV) | 12.8% deviation |  |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ETOILE 0 (115 kV) | 0.866 pu |  |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | GARRISON 0 (115 kV) | 14.2% deviation |  |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ETOILE 0 (115 kV) | 11.9% deviation |  |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 13.7% deviation |  |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 3 0 (115 kV) | 12.0% deviation |  |  | 400 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 0 (500 kV) | 0.848 pu |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 1 (230 kV) | 0.853 pu |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WADSWORTH 2 (115 kV) | 0.847 pu |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BRAZORIA 0 (115 kV) | 0.865 pu |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | BRAZORIA 0 (115 kV) | 11.8% deviation |  |  | 500 | 0 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.879 pu |  |  | 500 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.876 pu |  |  | 500 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | voltage deviation | NACOGDOCHES 2 0 (115 kV) | 11.7% deviation |  |  | 500 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | voltage deviation | NACOGDOCHES 3 0 (115 kV) | 9.8% deviation |  |  | 500 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 1 0 (115 kV) | 0.873 pu |  |  | 500 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ZAVALLA 0 (115 kV) | 0.875 pu |  |  | 500 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.865 pu |  |  | 500 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | OAKWOOD 0 (115 kV) | 0.877 pu |  |  | 500 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.856 pu |  |  | 500 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | EL CAMPO 1 (115 kV) | 10.6% deviation |  |  | 600 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | HUNTINGTON 0 (115 kV) | 0.876 pu |  |  | 600 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.877 pu |  |  | 600 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | NACOGDOCHES 1 0 (115 kV) | 9.6% deviation |  |  | 600 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | ZAVALLA 0 (115 kV) | 9.5% deviation |  |  | 600 | 0 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 1 2 (115 kV) | 0.864 pu |  |  | 600 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | TEAGUE 0 (115 kV) | 11.8% deviation |  |  | 600 | 0 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BAY CITY 0 (230 kV) | 0.872 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EAGLE LAKE 0 (115 kV) | 0.885 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | SWEENY 0 (115 kV) | 0.871 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 1 0 (500 kV) | 0.873 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | DIBOLL 0 (115 kV) | 0.886 pu |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WHARTON 1 2 (115 kV) | 10.4% deviation |  |  | 700 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WHARTON 2 0 (115 kV) | 9.9% deviation |  |  | 700 | 1 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 2 0 (115 kV) | 0.874 pu |  |  | 700 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | BUFFALO 0 (115 kV) | 10.8% deviation |  |  | 700 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | voltage deviation | OAKWOOD 0 (115 kV) | 9.9% deviation |  |  | 700 | 1 |
| Open SAVOY 1 - BELLS 0 ckt 1 | low voltage | DENISON 1 0 (161 kV) | 0.894 pu |  |  | 800 | 1 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 110.76% of Rate A | -0.6% |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EL CAMPO 0 (230 kV) | 0.891 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EL CAMPO 1 (115 kV) | 0.885 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | FULSHEAR 0 (115 kV) | 0.892 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | DAMON 0 (115 kV) | 0.895 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | BAY CITY 1 (115 kV) | 0.881 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 1 2 (115 kV) | 0.892 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | EAST BERNARD 0 (115 kV) | 0.891 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | WHARTON 2 0 (115 kV) | 0.889 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | HUNTINGTON 0 (115 kV) | 0.893 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.889 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.889 pu |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | WEST COLUMBIA 0 (115 kV) | 9.0% deviation |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | HUNGERFORD 0 (115 kV) | 9.2% deviation |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | DAMON 0 (115 kV) | 9.1% deviation |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | EAGLE LAKE 0 (115 kV) | 9.2% deviation |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | NEEDVILLE 0 (115 kV) | 9.4% deviation |  |  | 800 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | voltage deviation | VAN VLECK 0 (115 kV) | 8.9% deviation |  |  | 800 | 1 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.890 pu |  |  | 800 | 1 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | voltage deviation | JACKSONVILLE 1 2 (115 kV) | 14.3% deviation |  |  | 800 | 1 |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.056 pu |  |  | 900 | 1 |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | MCCAMEY 1 1 (230 kV) | 1.055 pu |  |  | 900 | 1 |
| Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1 | non-convergence | (no solution) |  | -1.4% |  | 900 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | DIBOLL 0 (115 kV) | 0.894 pu |  |  | 900 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | HUNTINGTON 0 (115 kV) | 8.7% deviation |  |  | 900 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | voltage deviation | POLLOK 0 (115 kV) | 8.7% deviation |  |  | 900 | 1 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | voltage deviation | RUSK 0 (115 kV) | 8.5% deviation |  |  | 900 | 1 |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | DEL RIO 0 (230 kV) | 1.056 pu |  |  | 900 | 1 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | DEL RIO 0 (230 kV) | 1.056 pu |  |  | 900 | 1 |

