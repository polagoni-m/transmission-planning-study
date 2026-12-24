# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

Steady-state reliability assessment with TPL-001-style P0/P1 events, a large-load (data-center) interconnection study and a solar + battery storage interconnection impact study.

> Study system: ACTIVSg2000, a public, entirely synthetic 2000-bus test case on the footprint of Texas (Texas A&M Electric Grid Test Case Repository, CC BY 4.0). It does not represent the actual ERCOT grid; no ERCOT or utility data are used. Criteria and ratings are stated assumptions. Power flow: a Newton-Raphson AC solver written for this study, cross-checked against pandapower and the published case solution.

## 1. Executive summary

* **Base case.** Re-solving the published case reproduces its stored voltages to a median of 4.0e-06 pu (maximum 6.6e-05 pu) with 164 units at a reactive limit and none on the wrong side of its setpoint. The study case (published loads x1.05) carries 70,465 MW of load with 1,751 MW of losses (2.48% of load); P0 has 0 thermal and 0 voltage exceedances (highest loading 88.6% of Rate A, voltages 0.965-1.040 pu). The slack unit (WADSWORTH 3 unit 1) solves at 1,218.6 MW against Pmin 406.3 / Pmax 1,354.3 MW; 0 online units are outside Pmin/Pmax.
* **N-1 (P1).** 3,785 single-element events solved in full AC (3,206 branch, 430 generating unit, 149 shunt): 0 events with thermal violations, 75 with voltages outside 0.90-1.05 pu, 0 non-convergent in the study case (LL_DIS: 1 pre-existing non-convergent event, LL_CHG: 1 pre-existing non-convergent event; section 7), 450 island-forming. Highest post-contingency loading 108.5% of Rate A; voltages 0.822-1.096 pu. Separately, 37 events carry a voltage-stability review flag (deviation above 8%; not a violation). The slack output stays between 1,130.2 and 1,382.9 MW over every converged event (Pmin 406.3 / Pmax 1,354.3 MW; 2 events above Pmax).
* **DC screening vs AC.** PTDF/LODF screening of every event took 2.4 seconds versus 43 seconds for full AC on 4 worker processes. Worst-loading correlation r = 0.967, mean absolute difference 0.38 percentage points (times measured on a shared laptop, indicative); the DC flag set (>= 90% of the limit) contains nothing to recall: AC finds no thermal-violation events in the study case.
* **Large load at ABILENE 230** (230 kV): strict limit 100 MW on the existing network (overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1"); attributable limit 200 MW. With tested upgrades: attributable 800 MW after 3 upgrades; best strict 100 MW (round 0). Pass/fail monotonic in MW: yes. Every limit is confirmed with full N-1.
* **Large load at ROUND ROCK 230** (230 kV): strict limit 300 MW on the existing network (overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1"); attributable limit 900 MW. With tested upgrades: attributable 1,500 MW after 3 upgrades; best strict 300 MW (round 0). Pass/fail monotonic in MW: yes. Every limit is confirmed with full N-1.
* **Large load at DALLAS 500** (500 kV): strict limit 200 MW on the existing network (low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu, 0.894 pu before the load) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1"); attributable limit 600 MW. With tested upgrades: attributable 900 MW after 2 upgrades; best strict 200 MW (round 0). Pass/fail monotonic in MW: yes. Every limit is confirmed with full N-1.
* **Load-level sensitivity** (strict limit on the existing network at load x1.00 / x1.03 / x1.05): ABILENE 230 200 / 200 / 100 MW; DALLAS 500 600 / 300 / 200 MW; ROUND ROCK 230 900 / 900 / 300 MW. The strict limits depend on the load level; the attributable limits are in section 6.
* **Solar + BESS: non-convergent outages.** With the project on the existing network, "Open ODESSA 1 8 - ODESSA 1 0 ckt 1" in LL_DIS no longer solves from 525 MW of plant output; at 500 MW it still solves but with DEL RIO 1 (115 kV) at 0.766 pu, and the event first falls below 0.90 pu at 175 MW (full output 600 MW); "Open ODESSA 1 8 - ODESSA 1 0 ckt 1" in SP_DIS no longer solves from 550 MW of plant output; at 525 MW it still solves but with DEL RIO 1 (115 kV) at 0.770 pu, and the event first falls below 0.90 pu at 225 MW (full output 600 MW).
* **Solar + BESS at ODESSA 230** (400 MW solar + 200 MW BESS), full N-1 before and after the plant in every scenario: 0 new P0 and 20 new P1 project-related violations across 4 dispatch scenarios on the existing network (SP_DIS 11, SP_CHG 0, LL_DIS 8, LL_CHG 1); 2 after 3 tested upgrade(s) (SP_DIS 2, SP_CHG 0, LL_DIS 0, LL_CHG 0). Short-circuit ratio from synchronous sources: 5.1 on the existing network, 7.4 with the recommended upgrades.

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
| Voltage-stability review flag (not a limit) | abs(V post - V pre) / V pre above 8% at a load-serving bus >= 100 kV with more than one neighbouring bus; counted and listed separately, never part of pass/fail |
| Monitored elements | energised buses and branches >= 100 kV (1551 buses, 2749 branches) |
| P1 events | every in-service branch (line or transformer), every in-service generating unit at or above 1 MW (all fuels, including the slack unit), every in-service shunt device |
| Island-forming outages | energised network = largest connected part; the rest is de-energised, its load reported as consequential load loss, its generation redispatched |
| Loss of the slack unit | the largest remaining synchronous unit becomes the slack; the lost MW are redispatched |
| Non-convergence | warm start, then DC-angle start, then flat start; still failing = reported as non-convergent |
| Unit response | lost or added MW shared by energised dispatchable units (not wind/solar) in proportion to Pmax within Pmin/Pmax; the slack unit is scheduled at or below 90% of its Pmax so it can absorb post-contingency loss changes, and the loss change it picks up in each solved study case is moved back to the other units |
| Commitment | when generation must fall below the sum of online Pmin (light load, a new plant), gas units are decommitted, smallest first, then coal units; the slack unit stays online. Every online unit is within Pmin/Pmax in every study case and scenario |
| Reactive limits | PV/PQ switching per bus with release when a limit stops binding; cycling handled one bus at a time |
| Shunts | case shunts fixed in P1 (no post-contingency switching); light-load scenarios set case capacitors by the switching rule in section 7, and the same rule is applied again after the solar + BESS plant is added; new project banks switch automatically (in below 0.97 pu, out above 1.03 pu) |
| Project attribution | new violation, or pre-existing violation worsened by > 2 pp loading / > 0.01 pu (review flags: > 1 points); new voltage violations counted beyond 0.005 pu of the limit; any event that solved before the project and does not with it is a new collapse |
| Strict limit (headline) | highest load step below the first step with any counted violation (thermal, voltage, non-convergence), anywhere in the monitored system |
| Limit confirmation | the search solves a screened P1 set at each step; every reported limit (strict and attributable, every POI, load level and round) is then checked with full N-1 (every P1 event in AC) at its last passing step, and lowered one step at a time until a step passes the full check |
| Project distribution factor (DFAX) | (DC flow with the project - DC flow without it) / project MW, from the actual redispatch (units at a limit take no share); after an outage: DFAX + LODF x DFAX of the outaged branch |
| Project-impact screen (attributable limit) | an overload counts if the project's post-outage DFAX on the branch is >= 3%; a voltage violation or review flag counts if the bus is within 5 buses of the POI or the outaged branch carries a DFAX >= 3%; every non-convergence that is new with the project counts, wherever it is |

Voltage criteria follow the text of ERCOT Planning Guide Section 4.1.1.4 (version of 29 October 2026): 0.95-1.05 pu pre-contingency and 0.90-1.05 pu post-contingency. Under PG 4.1.1.4(1)(c), a post-contingency deviation above 8% at a load-serving bus above 100 kV (excluding buses on a radial system serving only Resource Entities and/or Load) calls for further voltage-stability analysis; it is not a limit. This study reports it as a voltage-stability review flag, counted separately and outside every pass/fail decision. The guide gives no formula: abs(V post - V pre) / V pre is an assumption of this study, and the study treats a bus as radial when it has a single neighbouring bus, which is narrower than the guide's exclusion. The guide lets a transmission owner specify other limits; here the guide values apply to every monitored bus. The thermal ratings, the attribution margins and the impact screen are assumptions of this study. Event categories use NERC TPL-001 naming. These are study assumptions, not a compliance assessment.

## 4. Study case and base-case (P0) results

Study case: published ACTIVSg2000 loads scaled by 1.05 (P and Q), standing in for load growth over the planning horizon (assumption). The increase is redispatched across dispatchable units in proportion to Pmax within their limits; wind and solar stay at their case output. The 3,355 MW increase is redispatched (unplaced: 0.0 MW). Remaining upward headroom on committed units: 8,987 MW.

| Quantity | Study case |
|---|---|
| Load (MW / Mvar) | 70,464.7 / 19,965.1 |
| Generation (MW) | 72,215.2 |
| Losses (MW, % of load) | 1,750.5 (2.48%) |
| Power-balance mismatch (MW) | 0.0e+00 |
| Monitored voltage min / mean / max (pu) | 0.9648 / 0.9997 / 1.0400 |
| Highest branch loading | 88.6% of Rate A (BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1) |
| P0 thermal / voltage exceedances | 0 / 0 |
| Units at a reactive limit / on the wrong side of setpoint | 167 / 0 |
| Slack unit output / Pmin / Pmax (MW) | WADSWORTH 3 unit 1: 1,218.6 / 406.3 / 1,354.3 |
| Online units outside Pmin/Pmax | 0 |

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
| Events with thermal / voltage violations | 0 / 75 |
| Thermal / low-V / high-V violations | 0 / 48 / 113 |
| Voltage-stability review flags (events / buses flagged), not violations | 37 / 92 |
| Slack output over converged events, same slack unit (MW) | 1,130.2-1,382.9 (Pmin 406.3, Pmax 1,354.3) |
| Events with the slack above Pmax / below Pmin | 2 / 0 |
| Distinct overloaded elements / buses with a voltage violation | 0 / 141 |
| Highest post-contingency loading | 108.5% of Rate A |
| Lowest / highest post-contingency voltage | 0.822 / 1.096 pu |
| AC solve time (shared laptop, indicative) | 43 s (11 ms per event, parallel workers) |

Worst 12 events by post-contingency loading:

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Review flags |
|---|---|---|---|---|---|---|---|
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | 108.5 | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 0.955 | 1.040 | 0 | 0 | 0 |
| Open GREGORY 0 - CORPUS CHRISTI 1 0 ckt 1 | 108.0 | GREGORY 1 - GREGORY 0 ckt 1 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 107.2 | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 107.2 | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 2 | 106.8 | BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 1 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 1 | 106.8 | BROWNSVILLE 2 1 - BROWNSVILLE 2 0 ckt 2 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 0 - SUGAR LAND 2 0 ckt 1 | 106.3 | SUGAR LAND 3 1 - MISSOURI CITY 2 0 ckt 1 | 0.956 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 ckt 2 | 106.3 | THOMPSONS 2 - THOMPSONS 1 ckt 1 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 ckt 1 | 106.3 | THOMPSONS 2 - THOMPSONS 1 ckt 2 | 0.964 | 1.040 | 0 | 0 | 0 |
| Open MONT BELVIEU 1 - MONT BELVIEU 0 ckt 1 | 105.7 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 2 | 105.6 | NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 1 | 0.965 | 1.040 | 0 | 0 | 0 |
| Open NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 1 | 105.6 | NEW BRAUNFELS 2 2 - NEW BRAUNFELS 2 1 ckt 2 | 0.965 | 1.040 | 0 | 0 | 0 |

Lowest-voltage events (10):

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Review flags |
|---|---|---|---|---|---|---|---|
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 90.2 | SANDIA 0 - GEORGE WEST 0 ckt 1 | 0.822 | 1.040 | 0 | 5 | 5 |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.847 | 1.040 | 0 | 1 | 2 |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.858 | 1.040 | 0 | 3 | 3 |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.875 | 1.040 | 0 | 17 | 19 |
| Trip Capacitor PHARR 0 (283 Mvar) | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.878 | 1.040 | 0 | 7 | 11 |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.880 | 1.085 | 0 | 4 | 2 |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | 101.2 | BISHOP 0 - KINGSVILLE 0 ckt 1 | 0.882 | 1.040 | 0 | 1 | 1 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | 92.0 | JACKSONVILLE 2 0 - RUSK 0 ckt 1 | 0.883 | 1.040 | 0 | 2 | 3 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.883 | 1.040 | 0 | 2 | 3 |
| Open KENEDY 1 - KENEDY 0 ckt 1 | 95.1 | BEEVILLE 0 - GOLIAD 0 ckt 1 | 0.888 | 1.040 | 0 | 1 | 1 |

Highest-voltage events (10):

| Event | Max loading (% Rate A) | Most loaded element | Vmin | Vmax | Thermal | Voltage | Review flags |
|---|---|---|---|---|---|---|---|
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.965 | 1.096 | 0 | 20 | 0 |
| Trip Reactor MIAMI 0 (-185 Mvar) | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.965 | 1.088 | 0 | 19 | 0 |
| Open BEEVILLE 0 - GOLIAD 0 ckt 1 | 95.9 | KENEDY 1 - KENEDY 0 ckt 1 | 0.948 | 1.086 | 0 | 1 | 0 |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.880 | 1.085 | 0 | 4 | 2 |
| Open ANSON 0 - STAMFORD 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.965 | 1.081 | 0 | 1 | 0 |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | 91.0 | CEDAR CREEK 1 2 - CEDAR CREEK 1 1 ckt 1 | 0.965 | 1.079 | 0 | 2 | 0 |
| Open WILLS POINT 0 - TERRELL 1 1 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.941 | 1.079 | 0 | 1 | 0 |
| Open ODESSA 4 0 - MIDLAND 3 0 ckt 1 | 88.6 | BAYTOWN 2 2 - BAYTOWN 2 1 ckt 1 | 0.965 | 1.074 | 0 | 1 | 0 |
| Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | 94.2 | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 0.965 | 1.074 | 0 | 1 | 0 |
| Open GONZALES 0 - NIXON 0 ckt 1 | 90.9 | CEDAR CREEK 1 2 - CEDAR CREEK 1 1 ckt 1 | 0.965 | 1.074 | 0 | 1 | 0 |

The 10% slack reserve is an assumption of this study. Events in which the slack unit ends above its Pmax (the change in losses after the outage exceeds that reserve): "Open POINT COMFORT 2 0 - WADSWORTH 0 ckt 1" 1382.9 MW; "Open MIAMI 0 - DENTON 1 0 ckt 1" 1355.4 MW.

The complete P1 violation list is in Appendix B and `results/n1_violations.csv`. Low-voltage and review-flag cases are candidates for local reactive support or a second source; high voltages after the loss of a reactor or a heavily loaded line point to reactor or capacitor switching. These pre-existing conditions are the reference against which both projects are measured.

![Worst P1 events](figures/n1_worst.png)

### DC (PTDF/LODF) screening compared with full AC

| Statistic | Value |
|---|---|
| Events compared (converged, non-islanding) | 3,335 |
| AC thermal-violation events / DC over-limit events | 0 / 0 |
| DC-flagged events (>= 90% of limit) | 132 |
| AC thermal events found: DC over limit / DC flagged | no AC thermal events |
| 20 AC-worst events inside the DC top N | top 50: 19 of 20, top 100: 20 of 20, top 200: 20 of 20, top 400: 20 of 20 |
| Worst-loading Pearson r / mean abs. difference | 0.967 / 0.38 pp |
| Branch-flow points compared | 9,165,174 |
| Flow mean abs. error / 95th pct abs. error / R^2 | 0.04 MW / 0.14 MW / 1.00000 |
| Screening time vs AC time | 2.4 seconds vs 43 seconds |

The linear screen is applied to the solved AC base case with each branch's base Mvar held constant, so it follows active-power redistribution; voltage violations and non-convergence are AC effects it does not see, which is why every screened event set is re-solved in full AC.

![DC vs AC](figures/dc_vs_ac.png)

## 6. Large-load (data-center) interconnection study

A constant-power load at 0.98 power factor (lagging) is added at each candidate POI in 100 MW steps up to 3000 MW. Each step is redispatched and solved for P0 and for a screened P1 set (DC-flagged events, DC top-40, every outage within 2 buses of the POI, and every event that violated before the project) in full AC. Two limits are reported: the **strict limit** (no new or worsened thermal or voltage violation and no new non-convergence, anywhere) and the **attributable limit** (violations the project materially affects, section 3); both are the highest step below the first failing step. Each limit found by the screened search is then confirmed with full N-1 at that step; if the full check fails, the limit is lowered one step and checked again, and the reported limiting violation is the one the full check found. Voltage-stability review flags are counted but never set a limit. The search continues two steps past the first attributable failure to check whether pass/fail is monotonic in MW. After each round the governing attributable violation selects one upgrade and the search restarts from the first step, so every lower load is rechecked with the upgrade in place. Upgrade options (assumed): reconductor every circuit of an overloaded corridor once (Rate A x1.5, R x0.7), then one more circuit or transformer; one more circuit for a non-convergent branch outage; a switched shunt capacitor (reactor for high voltage) sized at 3% of the bus's synchronous fault MVA, rounded to 25 Mvar (25-300 Mvar), switching in below 0.97 pu and out above 1.03 pu.

### POI ABILENE 230: ABILENE 2 0 (230 kV, West-central Texas)

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation | Monotonic |
|---|---|---|---|---|---|---|
| 0 | existing network | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 200 MW | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 300 MW | yes |
| 1 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 200 MW | 600 | overload on ABILENE 2 0 - ALBANY 1 1 ckt 1 (new) (121.73% of Rate A) for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 700 MW | yes |
| 2 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 200 MW | 700 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.03% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 800 MW | yes |
| 3 | Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5; Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 200 MW | 800 | overload on ABILENE 2 0 - ALBANY 1 1 ckt 1 (new) (111.85% of Rate A) for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" at 900 MW | yes |

Full N-1 confirmation (3,786 events per check):

| Round | Limit | Screened (MW) | Checked at (MW) | Events | Result | Largest slack output over the events (MW) |
|---|---|---|---|---|---|---|
| 0 | strict | 100 | 100 | 3,785 | pass | 1,384.9 |
| 0 | attributable | 200 | 200 | 3,785 | pass | 1,387.4 |
| 1 | strict | 100 | 100 | 3,786 | pass | 1,384.8 |
| 1 | attributable | 600 | 600 | 3,786 | pass | 1,393.4 |
| 2 | strict | 100 | 100 | 3,786 | pass | 1,384.8 |
| 2 | attributable | 700 | 700 | 3,786 | pass | 1,394.9 |
| 3 | strict | 100 | 100 | 3,786 | pass | 1,385.2 |
| 3 | attributable | 800 | 800 | 3,786 | pass | 1,396.4 |

Margin at the strict limit: the governing overload reaches 110.06% of Rate A at 200 MW against the 110% P1 limit, 0.06 percentage points over.

The strict limit is set by an overload of WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1", which is already at 108.5% of Rate A under that outage before any load is added (limit 110%); at 200 MW it reaches 110.06% of Rate A. The project's distribution factor on it is below the impact-screen threshold, so it marks a near-limit element of the existing system that the load's redispatch pushes over, rather than a constraint specific to this POI.

Slack unit over every load step: P0 output at most 1,219.1 MW; largest post-contingency output 1,355.1 MW against a Pmax of 1,354.3 MW (the excess, where there is one, is the post-outage loss change beyond the assumed 10% reserve). Steps where the 150-event DC flag cap bound: 0.

Violations set aside by the impact screen during the search: 179 records (unique list in Appendix C; every record in `results/large_load_set_aside_ABILENE_230.csv`).
Largest set-aside voltage effect: NACOGDOCHES 3 0 (115 kV) at 0.868 pu for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 900 MW (round 3), 0.894 pu before the load.

### POI ROUND ROCK 230: ROUND ROCK 3 1 (230 kV, Central Texas (north of Austin))

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation | Monotonic |
|---|---|---|---|---|---|---|
| 0 | existing network | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 400 MW | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (115.29% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" at 1,000 MW | yes |
| 1 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 400 MW | 1,000 | overload on ROUND ROCK 3 1 - AUSTIN 1 1 ckt 1 (113.12% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 ckt 1" at 1,100 MW | yes |
| 2 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 400 MW | 1,100 | overload on PFLUGERVILLE 1 - AUSTIN 2 1 ckt 1 (110.13% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 ckt 1" at 1,200 MW | yes |
| 3 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (1 circuit): Rate A x1.5 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.33% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" at 400 MW | 1,500 | overload on WINCHESTER 2 - WINCHESTER 1 ckt 1 (110.77% of Rate A) for "Open WINCHESTER 1 - BASTROP 1 ckt 1" at 1,600 MW | yes |

Full N-1 confirmation (3,785 events per check):

| Round | Limit | Screened (MW) | Checked at (MW) | Events | Result | Largest slack output over the events (MW) |
|---|---|---|---|---|---|---|
| 0 | strict | 300 | 300 | 3,785 | pass | 1,389.9 |
| 0 | attributable | 900 | 900 | 3,785 | pass | 1,400.1 |
| 1 | strict | 300 | 300 | 3,785 | pass | 1,389.9 |
| 1 | attributable | 1,000 | 1,000 | 3,785 | pass | 1,401.9 |
| 2 | strict | 300 | 300 | 3,785 | pass | 1,389.9 |
| 2 | attributable | 1,100 | 1,100 | 3,785 | pass | 1,404.0 |
| 3 | strict | 300 | 300 | 3,785 | pass | 1,390.0 |
| 3 | attributable | 1,500 | 1,500 | 3,785 | pass | 1,411.7 |

Margin at the strict limit: the governing overload reaches 110.34% of Rate A at 400 MW against the 110% P1 limit, 0.34 percentage points over.

The strict limit is set by an overload of WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1", which is already at 108.5% of Rate A under that outage before any load is added (limit 110%); at 400 MW it reaches 110.34% of Rate A. The project's distribution factor on it is below the impact-screen threshold, so it marks a near-limit element of the existing system that the load's redispatch pushes over, rather than a constraint specific to this POI.

Slack unit over every load step: P0 output at most 1,219.3 MW; largest post-contingency output 1,418.2 MW against a Pmax of 1,354.3 MW (the excess, where there is one, is the post-outage loss change beyond the assumed 10% reserve). Steps where the 150-event DC flag cap bound: 7.

Violations set aside by the impact screen during the search: 148 records (unique list in Appendix C; every record in `results/large_load_set_aside_ROUND_ROCK_230.csv`).
Largest set-aside voltage effect: NACOGDOCHES 3 0 (115 kV) at 0.879 pu for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 1600 MW (round 3), 0.894 pu before the load.

### POI DALLAS 500: DALLAS 1 0 (500 kV, North Texas (Dallas))

| Round | Network | Strict limit (MW) | Strict limiting violation | Attributable limit (MW) | Attributable limiting violation | Monotonic |
|---|---|---|---|---|---|---|
| 0 | existing network | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu, 0.894 pu before the load) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 300 MW | 600 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.72% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 700 MW | yes |
| 1 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu, 0.894 pu before the load) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 300 MW | 800 | overload on MANSFIELD 0 - GLEN ROSE 1 0 ckt 1 (110.11% of Rate A) for "Open GRANBURY 1 0 - GLEN ROSE 1 0 ckt 1" at 900 MW | yes |
| 2 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5; Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (1 circuit): Rate A x1.5 | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu, 0.894 pu before the load) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 300 MW | 900 | overload on WACO 1 1 - WACO 3 0 ckt 1 (110.81% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" at 1,000 MW | yes |
| 3 | Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5; Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (1 circuit): Rate A x1.5; Reconductor WACO 3 0 - WACO 1 1 (1 circuit): Rate A x1.5 | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu, 0.894 pu before the load) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 300 MW | 900 | low voltage on TEMPLE 1 1 (161 kV) (0.895 pu) for "Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1" at 1,000 MW | yes |

Full N-1 confirmation (3,785 events per check):

| Round | Limit | Screened (MW) | Checked at (MW) | Events | Result | Largest slack output over the events (MW) |
|---|---|---|---|---|---|---|
| 0 | strict | 200 | 200 | 3,785 | pass | 1,387.4 |
| 0 | attributable | 600 | 600 | 3,785 | pass | 1,394.2 |
| 1 | strict | 200 | 200 | 3,785 | pass | 1,387.4 |
| 1 | attributable | 800 | 800 | 3,785 | pass | 1,396.9 |
| 2 | strict | 200 | 200 | 3,785 | pass | 1,387.4 |
| 2 | attributable | 900 | 900 | 3,785 | pass | 1,398.7 |
| 3 | strict | 200 | 200 | 3,785 | pass | 1,387.4 |
| 3 | attributable | 900 | 900 | 3,785 | pass | 1,398.7 |

The strict limit is set by NACOGDOCHES 3 0 (115 kV) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1"; at 300 MW it reaches 0.883 pu. The project's distribution factor on it is below the impact-screen threshold, so it marks a near-limit element of the existing system that the load's redispatch pushes over, rather than a constraint specific to this POI.

Slack unit over every load step: P0 output at most 1,219.2 MW; largest post-contingency output 1,366.6 MW against a Pmax of 1,354.3 MW (the excess, where there is one, is the post-outage loss change beyond the assumed 10% reserve). Steps where the 150-event DC flag cap bound: 0.

Violations set aside by the impact screen during the search: 385 records (unique list in Appendix C; every record in `results/large_load_set_aside_DALLAS_500.csv`).
Largest set-aside voltage effect: NACOGDOCHES 3 0 (115 kV) at 0.850 pu for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" at 1000 MW (round 3), 0.894 pu before the load.

![Large-load limits by upgrade round](figures/large_load_curves.png)

### Load-level sensitivity

Round 0 (existing network) limits with the whole system load scaled from the published case. For each level the pre-project N-1 is re-run as the attribution reference.

| POI | Load level | Strict (MW) | Strict limiting violation | Attributable (MW) | Attributable limiting violation | Monotonic |
|---|---|---|---|---|---|---|
| ABILENE 230 | x1.00 | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | yes |
| ABILENE 230 | x1.03 | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | yes |
| ABILENE 230 | x1.05 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | yes |
| DALLAS 500 | x1.00 | 600 | high voltage on QUEMADO 0 (115 kV) (1.055 pu) for "Open BRACKETTVILLE 2 0 - LAUGHLIN A F B 0 ckt 1" | 1,300 (screened search 1,400) | high voltage on DEL RIO 0 (230 kV) (1.055 pu) for "Open GLEN ROSE 1 3 - GLEN ROSE 1 0 ckt 1" | yes |
| DALLAS 500 | x1.03 | 300 | low voltage on TEAGUE 0 (115 kV) (0.895 pu) for "Open TEAGUE 0 - STREETMAN 0 ckt 1" | 900 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.62% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" | yes |
| DALLAS 500 | x1.05 | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" | 600 | overload on WACO 3 0 - RIESEL 1 1 ckt 1 (110.72% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 ckt 1" | yes |
| ROUND ROCK 230 | x1.00 | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (114.68% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (114.68% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" | yes |
| ROUND ROCK 230 | x1.03 | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (115.07% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (115.07% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" | yes |
| ROUND ROCK 230 | x1.05 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 ckt 1 (115.29% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 ckt 1" | yes |

The strict limits depend on the load level: they are set by near-limit elements of the existing system whose loading moves with the background load. Every limit in this table is confirmed with full N-1 (`results/sensitivity_confirmations.csv`).

### Slack-reserve sensitivity

The slack unit is scheduled at or below (1 - reserve) x Pmax; the study uses a 10% reserve (an assumption). `scripts/slack_reserve_sensitivity.py` rebuilds the study case for each reserve, re-runs its pre-project N-1, and finds the round-0 limits with the same method as above (screened search, then full N-1 confirmation of each limit).

| POI | Slack reserve | Slack output, study case (MW) | Strict (MW) | Strict limiting violation | Attributable (MW) |
|---|---|---|---|---|---|
| ABILENE 230 | 0% | 1,353.9 | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | 200 |
| ABILENE 230 | 5% | 1,286.3 | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 ckt 1" | 200 |
| ABILENE 230 | 10% | 1,218.6 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.06% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 200 |
| ABILENE 230 | 20% | 1,083.2 | 100 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.61% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 200 |
| DALLAS 500 | 0% | 1,353.9 | 100 | low voltage on ALTO 0 (115 kV) (0.894 pu) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" | 600 |
| DALLAS 500 | 5% | 1,286.3 | 100 | low voltage on ALTO 0 (115 kV) (0.895 pu) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" | 600 |
| DALLAS 500 | 10% | 1,218.6 | 200 | low voltage on NACOGDOCHES 3 0 (115 kV) (0.883 pu) for "Open GARRISON 0 - HENDERSON 1 0 ckt 1" | 600 |
| DALLAS 500 | 20% | 1,083.2 | 200 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.26% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 600 |
| ROUND ROCK 230 | 0% | 1,353.9 | 400 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.26% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 900 |
| ROUND ROCK 230 | 5% | 1,286.3 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.04% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 900 |
| ROUND ROCK 230 | 10% | 1,218.6 | 300 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.34% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 900 |
| ROUND ROCK 230 | 20% | 1,083.2 | 200 | overload on WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 (110.43% of Rate A) for "Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1" | 900 |

## 7. Solar + BESS interconnection impact study

Project: 400 MW solar PV + 200 MW battery storage behind one POI at ODESSA 1 10 (230 kV, West Texas (Permian Basin)). The plant regulates the POI voltage to its pre-project value within +/-0.95 power factor at 600 MW (assumed reactive capability). Its output displaces other units by participation-factor redispatch (with the commitment rule of section 3), and the case capacitors are re-switched by the light-load rule after the plant is added, as an operator would. Each scenario is compared with the same case without the project, with full N-1 (every P1 event) solved in AC before and after the plant, in every upgrade round. P0 and P1 are both evaluated and reported separately.

Light-load capacitor switching rule (stated assumption): load is lowered from the study case in 5% steps; after each step, while any monitored bus is above 1.05 pu, the in-service case capacitor at the highest-voltage bus is switched out, and while any monitored bus is below 0.95 pu a switched-out capacitor at the lowest-voltage bus is switched back in. Case reactors stay in service.

| Scenario | Dispatch |
|---|---|
| SP_DIS | Study-case peak load, project solar at 100%, BESS discharging at 100% |
| SP_CHG | Study-case peak load, project solar at 100%, BESS charging at 100% |
| LL_DIS | Light load (70% of study-case load, lowered in 5% steps with the capacitor switching rule), existing wind and solar at 100% of Pmax, project solar at 100%, BESS discharging |
| LL_CHG | Light load (70% of study-case load, lowered in 5% steps with the capacitor switching rule), existing wind and solar at 100% of Pmax, project solar at 100%, BESS charging |

**Non-convergent outages with the project (existing network).** These events solve without the project and do not solve with it. The plant output (solar and BESS scaled together) was stepped in 25 MW increments to find where each event stops solving:

| Event | Scenario | Lowest voltage for the event without the plant (pu) | First output with the event below 0.90 pu (MW) | Solves up to (MW) | Lowest voltage at that output (pu) | First failing output (MW) | Full plant output (MW) |
|---|---|---|---|---|---|---|---|
| Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | LL_DIS | 0.929 (DEL RIO 1 (115 kV)) | 175 | 500 | 0.766 (DEL RIO 1 (115 kV)) | 525 | 600 |
| Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | SP_DIS | 0.941 (DEL RIO 1 (115 kV)) | 225 | 525 | 0.770 (DEL RIO 1 (115 kV)) | 550 | 600 |

A solved case is not an acceptable one: the event's voltages fall below the P1 floor at a lower plant output than the one where it stops solving.
Each sweep step is in `results/gen_collapse_sweep_*.csv`.

**Non-convergent event without the project (light load): "Open BRUNI 1 0 - LAREDO 2 0 ckt 1".** In LL_DIS it does not solve without the plant in round(s) 0, 1, 2, 3; with the plant it still does not solve in round(s) 2, 3 and solves in round(s) 0, 1; in LL_CHG it does not solve without the plant in round(s) 0, 1, 2, 3; with the plant it still does not solve in round(s) 0, 1, 2, 3. It is not new with the project and is not counted against it (column 'P1 non-convergent pre / post' in the round tables). The light-load switching rule has 4 case capacitors out within six buses of the outaged element; restoring them one at a time, nearest first (LL_DIS): FREER 0 (115 kV) 24 Mvar (2 buses away): the event solves, lowest voltage 0.948 pu at THREE RIVERS 0 (115 kV); OILTON 2 (115 kV) 4 Mvar (2 buses away): still does not solve; LAREDO 4 1 (115 kV) 100 Mvar (3 buses away): still does not solve; SARITA 1 1 (115 kV) 86 Mvar (5 buses away): still does not solve. Restoring a capacitor the light-load switching rule had taken out makes the event solve, so the non-convergence is a reactive shortage created by that rule, which does not look ahead to contingencies.

**Round 0**: network existing; new project-related violations 20; set aside by the impact screen 22 (Appendix D); voltage-stability review flags 11.

| Scenario | Load MW | Wind+solar MW | Caps out | Caps re-switched with plant | Units decommitted (scenario + plant) | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | P1 non-convergent pre / post | New P0 / P1 | P1 events pre / post | Slack MW P0 (max over events) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 600 | 104 | 88.6 / 88.3 | 108.5 / 139.9 | 0.822-1.096 / 0.822-1.088 | 0 / 1 | 0 / 11 | 3785 / 3786 | 1,209 (1,358) |
| SP_CHG | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 200 | 20 | 88.6 / 88.5 | 108.5 / 108.7 | 0.822-1.096 / 0.822-1.093 | 0 / 0 | 0 / 0 | 3785 / 3786 | 1,215 (1,374) |
| LL_DIS | 49,325 | 9,364 | 77 | 2 | 0 + 0 | 600 | 86 | 94.3 / 97.1 | 126.2 / 147.2 | 0.824-1.112 / 0.823-1.116 | 1 / 1 | 0 / 8 | 3708 / 3711 | 777 (919) |
| LL_CHG | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 200 | 23 | 94.3 / 94.1 | 126.2 / 130.8 | 0.824-1.112 / 0.823-1.108 | 1 / 1 | 0 / 1 | 3708 / 3709 | 785 (918) |

Slack unit limits: Pmin 406.3 MW, Pmax 1,354.3 MW. Online units outside Pmin/Pmax with the plant: 0.

New project-related violations (round 0, all 20):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.876 pu | 0.894 pu | -1.3% |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 112.48% of Rate A | new | 38.9% |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.874 pu | new | 14.0% |
| SP_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -35.5% |
| SP_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | MONAHANS 1 0 - ODESSA 4 0 ckt 1 | 118.65% of Rate A | new | 12.2% |
| SP_DIS | P1 | Open ODESSA 1 10 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 139.93% of Rate A | new | 53.6% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | SAN ANGELO 1 0 (115 kV) | 0.863 pu | new | 2.2% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.878 pu | new | 1.1% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | low voltage | EAGLE PASS 0 (230 kV) | 0.894 pu | new | 1.1% |
| SP_DIS | P1 | Open OILTON 0 - ELMENDORF 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.894 pu | new | 1.1% |
| SP_DIS | P1 | Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | low voltage | SAN ANGELO 1 0 (115 kV) | 0.880 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 122.55% of Rate A | new | 39.0% |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.874 pu | new | 14.0% |
| LL_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -35.3% |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | MONAHANS 1 0 - ODESSA 4 0 ckt 1 | 116.58% of Rate A | new | 12.2% |
| LL_DIS | P1 | Open ODESSA 1 10 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 147.18% of Rate A | new | 53.6% |
| LL_DIS | P1 | Open SILVER 0 - ROSCOE 5 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 116.82% of Rate A | new | 36.8% |
| LL_DIS | P1 | Open SILVER 0 - STERLING CITY 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 114.68% of Rate A | new | 36.9% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 116.14% of Rate A | new | 37.5% |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.889 pu | new | -35.3% |

**Round 1**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; new project-related violations 9; set aside by the impact screen 17 (Appendix D); voltage-stability review flags 9.

| Scenario | Load MW | Wind+solar MW | Caps out | Caps re-switched with plant | Units decommitted (scenario + plant) | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | P1 non-convergent pre / post | New P0 / P1 | P1 events pre / post | Slack MW P0 (max over events) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 600 | 105 | 88.6 / 88.3 | 108.5 / 109.2 | 0.822-1.096 / 0.822-1.088 | 0 / 1 | 0 / 6 | 3786 / 3787 | 1,209 (1,358) |
| SP_CHG | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 200 | 23 | 88.6 / 88.5 | 108.5 / 108.5 | 0.822-1.096 / 0.822-1.093 | 0 / 0 | 0 / 0 | 3786 / 3787 | 1,215 (1,374) |
| LL_DIS | 49,325 | 9,364 | 77 | 2 | 0 + 0 | 600 | 82 | 94.3 / 94.1 | 125.8 / 138.5 | 0.824-1.110 / 0.823-1.116 | 1 / 1 | 0 / 2 | 3709 / 3712 | 777 (918) |
| LL_CHG | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 200 | 24 | 94.3 / 94.3 | 125.8 / 130.3 | 0.824-1.110 / 0.823-1.106 | 1 / 1 | 0 / 1 | 3709 / 3710 | 785 (917) |

Slack unit limits: Pmin 406.3 MW, Pmax 1,354.3 MW. Online units outside Pmin/Pmax with the plant: 0.

New project-related violations (round 1, all 9):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.883 pu | 0.896 pu | -0.9% |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.888 pu | new | 12.5% |
| SP_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -40.6% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | SAN ANGELO 1 0 (115 kV) | 0.866 pu | new | 2.0% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.886 pu | new | 0.7% |
| SP_DIS | P1 | Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | low voltage | SAN ANGELO 1 0 (115 kV) | 0.882 pu | new |  |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | low voltage | SANDERSON 0 (115 kV) | 0.890 pu | new | 12.4% |
| LL_DIS | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | non-convergence | (no solution) |  | new | -40.5% |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | low voltage | DEL RIO 1 (115 kV) | 0.887 pu | new | -40.5% |

**Round 2**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; new project-related violations 4; set aside by the impact screen 14 (Appendix D); voltage-stability review flags 3.

| Scenario | Load MW | Wind+solar MW | Caps out | Caps re-switched with plant | Units decommitted (scenario + plant) | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | P1 non-convergent pre / post | New P0 / P1 | P1 events pre / post | Slack MW P0 (max over events) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 600 | 81 | 88.6 / 88.3 | 108.0 / 111.0 | 0.821-1.098 / 0.822-1.090 | 0 / 0 | 0 / 2 | 3787 / 3788 | 1,209 (1,357) |
| SP_CHG | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 200 | 18 | 88.6 / 88.5 | 108.0 / 108.9 | 0.821-1.098 / 0.822-1.095 | 0 / 0 | 0 / 0 | 3787 / 3788 | 1,215 (1,374) |
| LL_DIS | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 600 | 87 | 93.5 / 91.9 | 123.2 / 135.3 | 0.824-1.115 / 0.823-1.106 | 1 / 1 | 0 / 2 | 3710 / 3711 | 777 (913) |
| LL_CHG | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 200 | 20 | 93.5 / 92.4 | 123.2 / 127.3 | 0.824-1.115 / 0.824-1.111 | 1 / 1 | 0 / 0 | 3710 / 3711 | 785 (915) |

Slack unit limits: Pmin 406.3 MW, Pmax 1,354.3 MW. Online units outside Pmin/Pmax with the plant: 0.

New project-related violations (round 2, all 4):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.888 pu | 0.900 pu | -0.9% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | SAN ANGELO 1 0 (115 kV) | 0.886 pu | new | 1.8% |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 (new) | 120.47% of Rate A | new | 38.2% |
| LL_DIS | P1 | Open ODESSA 1 10 - ODESSA 1 0 ckt 1 (new) | overload | ODESSA 1 10 - ODESSA 1 0 ckt 1 | 120.47% of Rate A | new | 38.2% |

**Round 3**: network Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10; new project-related violations 2; set aside by the impact screen 10 (Appendix D); voltage-stability review flags 3.

| Scenario | Load MW | Wind+solar MW | Caps out | Caps re-switched with plant | Units decommitted (scenario + plant) | Plant MW | Plant Mvar | P0 max load pre / post (%) | P1 max load pre / post (%) | P1 V range pre / post (pu) | P1 non-convergent pre / post | New P0 / P1 | P1 events pre / post | Slack MW P0 (max over events) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SP_DIS | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 600 | 81 | 88.6 / 88.3 | 108.1 / 109.5 | 0.821-1.098 / 0.822-1.090 | 0 / 0 | 0 / 2 | 3788 / 3789 | 1,209 (1,357) |
| SP_CHG | 70,465 | 9,364 | 0 | 0 | 0 + 0 | 200 | 19 | 88.6 / 88.5 | 108.1 / 108.0 | 0.821-1.098 / 0.822-1.095 | 0 / 0 | 0 / 0 | 3788 / 3789 | 1,215 (1,374) |
| LL_DIS | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 600 | 85 | 95.4 / 92.0 | 122.9 / 134.7 | 0.824-1.113 / 0.823-1.106 | 1 / 1 | 0 / 0 | 3711 / 3712 | 777 (913) |
| LL_CHG | 49,325 | 9,364 | 77 | 0 | 0 + 0 | 200 | 21 | 95.4 / 92.4 | 122.9 / 126.9 | 0.824-1.113 / 0.824-1.110 | 1 / 1 | 0 / 0 | 3711 / 3712 | 784 (915) |

Slack unit limits: Pmin 406.3 MW, Pmax 1,354.3 MW. Online units outside Pmin/Pmax with the plant: 0.

New project-related violations (round 3, all 2):

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.892 pu | new | -0.7% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | SAN ANGELO 1 0 (115 kV) | 0.888 pu | new | 1.6% |

Recommended mitigation set (round 3): Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10; 2 new project-related violation(s) remain and are reported as remaining: the study's upgrade rounds are used up, and the next option to test would be reactive support at the affected buses.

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

* The study case meets the P0 criteria (highest loading 88.6% of Rate A, 0 voltage exceedances). P1 analysis of 3,785 events finds 0 thermal-violation events, 75 voltage-range events and 0 non-convergent events, plus 37 events with a voltage-stability review flag.
* PTDF/LODF screening tracks the AC worst loading with r = 0.967 (mean difference 0.38 pp) in 2.4 seconds against 43 seconds of AC, which supports DC ranking with AC verification in the repeated project studies; voltage and convergence problems still need AC.
* ABILENE 230: strict limit 100 MW and attributable limit 200 MW on the existing network; with Add circuit 2 between ABILENE 2 0 - ALBANY 1 1; Reconductor ABILENE 2 0 - ALBANY 1 1 (2 circuits): Rate A x1.5; Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5 the attributable limit is 800 MW (strict 100 MW).
* ROUND ROCK 230: strict limit 300 MW and attributable limit 900 MW on the existing network; with Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (1 circuit): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (1 circuit): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (1 circuit): Rate A x1.5 the attributable limit is 1,500 MW (strict 300 MW).
* DALLAS 500: strict limit 200 MW and attributable limit 600 MW on the existing network; with Reconductor WACO 3 0 - RIESEL 1 1 (1 circuit): Rate A x1.5; Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (1 circuit): Rate A x1.5 the attributable limit is 900 MW (strict 200 MW).
* With the solar + BESS project, "Open ODESSA 1 8 - ODESSA 1 0 ckt 1" (LL_DIS) stops solving from 525 MW of plant output.
* With the solar + BESS project, "Open ODESSA 1 8 - ODESSA 1 0 ckt 1" (SP_DIS) stops solving from 550 MW of plant output.
* The 400 MW solar + 200 MW BESS project produces 20 new project-related violations on the existing network and 2 with Add transformer 2 between ODESSA 1 0 - ODESSA 1 10; Add transformer 2 between ODESSA 1 0 - ODESSA 1 8; Add transformer 3 between ODESSA 1 0 - ODESSA 1 10.

## 9. Scope and limitations

* Public synthetic test case; no ERCOT, utility or market data. Ratings: case Rate A, assumed emergency rating.
* Steady state: no dynamics, transient stability or EMT studies.
* Event categories: P0 and P1 (loss of one branch, one generating unit or one shunt device). Not studied: P2 (bus section, breaker or opening of a line section without a fault), P3 (unit outage followed by another single element), P4 (stuck breaker), P5 (protection failure), P6 (two overlapping single contingencies) and P7 (common-structure double circuit).
* Shunts do not switch after a contingency (except the new project banks, which switch automatically).
* Dispatch by participation factors, not security-constrained economic dispatch; commitment by a fixed decommitment order, not a unit-commitment optimisation.
* The large-load search solves a screened P1 set at each step (DC ranking, local events and every event that violated before the load); every reported limit is then confirmed with full N-1. The solar + BESS study solves every P1 event.
* The study load level (published loads x1.05) is a load-growth assumption, not a forecast; section 6 shows how the limits move with it.
* The project distribution factors come from the actual redispatch, which also carries the change in losses; in the DC model that remainder (0.0-12.9% of the project MW over 152 large-load steps and solar + BESS scenarios) is taken at the slack bus (WADSWORTH 3 unit 1), so factors on paths to it carry an error of that order. Withdrawing the remainder at the load buses instead changes a branch factor by at most 12.92 percentage points, and changes the impact decision for 0 counted violation records.
* The 8% voltage-deviation review flag is reported, but the further voltage-stability analysis it calls for is not performed.
* Upgrade options are tested electrically; costs, routing and outage scheduling are out of scope.
* Short-circuit values are a Thevenin estimate with assumed machine reactances, not a full IEC 60909 study.

## Appendix A. Reproducibility

Run `python scripts/run_study.py` then `python scripts/make_report.py`. Total stage runtime 72.3 min on a laptop with four worker processes, measured while other work shared the machine, so times are indicative. Per-event results: `results/n1_results.csv`; violations: `results/n1_violations.csv`; large-load search steps: `results/large_load_curve_*.csv`; full N-1 limit checks: `results/large_load_confirmations.csv` and `results/sensitivity_confirmations.csv`; solar + BESS tables: `results/gen_round*_table.csv`; all headline values: `results/summary.json`. The slack-reserve sensitivity is run separately with `python scripts/slack_reserve_sensitivity.py`.

## Appendix B. P1 violations (pre-project study case)

All 161 violations (0 thermal, 48 low voltage, 113 high voltage) and 92 voltage-stability review flags (8% deviation, not violations):

| Event | Type | Element | Value |
|---|---|---|---|
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | ODONNELL 0 (115 kV) | 0.898 pu |
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | 8% review flag | ODONNELL 0 (115 kV) | 10.6% deviation |
| Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | 8% review flag | LAMESA 0 (115 kV) | 8.3% deviation |
| Open DEL RIO 1 - SANDERSON 0 ckt 1 | high voltage | SANDERSON 0 (115 kV) | 1.065 pu |
| Open GARDEN CITY 0 - BIG SPRING 4 0 ckt 1 | high voltage | GARDEN CITY 0 (115 kV) | 1.052 pu |
| Open MIDLAND 1 0 - GARDEN CITY 0 ckt 1 | high voltage | GARDEN CITY 0 (115 kV) | 1.053 pu |
| Open ODESSA 4 0 - MIDLAND 3 0 ckt 1 | high voltage | MIDLAND 3 0 (115 kV) | 1.074 pu |
| Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | low voltage | ODESSA 6 0 (115 kV) | 0.894 pu |
| Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | 8% review flag | ODESSA 6 0 (115 kV) | 10.3% deviation |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | SHEFFIELD 0 (115 kV) | 1.050 pu |
| Open SHEFFIELD 0 - OZONA 0 ckt 1 | high voltage | OZONA 0 (115 kV) | 1.062 pu |
| Open STANTON 0 - LENORAH 0 ckt 1 | 8% review flag | STANTON 0 (115 kV) | 10.2% deviation |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | ODESSA 1 10 (230 kV) | 1.059 pu |
| Open SAVOY 1 - BELLS 0 ckt 1 | low voltage | BELLS 0 (161 kV) | 0.899 pu |
| Open SAVOY 1 - BELLS 0 ckt 1 | 8% review flag | GORDONVILLE 0 (161 kV) | 8.2% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | 8% review flag | POTTSBORO 0 (161 kV) | 9.0% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | 8% review flag | BELLS 0 (161 kV) | 10.4% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | 8% review flag | DENISON 2 0 (161 kV) | 9.5% deviation |
| Open SAVOY 1 - BELLS 0 ckt 1 | 8% review flag | DENISON 1 0 (161 kV) | 10.0% deviation |
| Open IOWA PARK 0 - WICHITA FALLS 2 0 ckt 1 | high voltage | IOWA PARK 0 (161 kV) | 1.070 pu |
| Open IOWA PARK 0 - WICHITA FALLS 2 0 ckt 1 | high voltage | ELECTRA 0 (161 kV) | 1.056 pu |
| Open IOWA PARK 0 - WICHITA FALLS 2 0 ckt 1 | high voltage | VERNON 1 0 (161 kV) | 1.050 pu |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | 8% review flag | MEMPHIS 0 (161 kV) | 10.4% deviation |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | 8% review flag | CHILDRESS 0 (161 kV) | 8.9% deviation |
| Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | 8% review flag | PANHANDLE 6 0 (161 kV) | 11.6% deviation |
| Open HOWE 0 - SHERMAN 3 0 ckt 1 | 8% review flag | SHERMAN 3 0 (161 kV) | 8.4% deviation |
| Open HOWE 0 - PROSPER 0 ckt 1 | high voltage | HOWE 0 (161 kV) | 1.059 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 2 0 (500 kV) | 1.060 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 4 0 (500 kV) | 1.052 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 3 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | WHITE DEER 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | PANHANDLE 1 0 (161 kV) | 1.051 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | MIAMI 0 (500 kV) | 1.061 pu |
| Open MIAMI 0 - DENTON 1 0 ckt 1 | high voltage | MIAMI 1 (161 kV) | 1.052 pu |
| Open SANTA ANNA 0 - COLEMAN 0 ckt 1 | high voltage | SANTA ANNA 0 (115 kV) | 1.062 pu |
| Open ABILENE 4 0 - ABILENE 6 0 ckt 1 | high voltage | ABILENE 4 0 (115 kV) | 1.073 pu |
| Open ANSON 0 - LUEDERS 0 ckt 1 | high voltage | STAMFORD 0 (115 kV) | 1.053 pu |
| Open ANSON 0 - STAMFORD 0 ckt 1 | high voltage | STAMFORD 0 (115 kV) | 1.081 pu |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | SAN ANGELO 1 0 (115 kV) | 9.9% deviation |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | BALLINGER 0 (115 kV) | 8.2% deviation |
| Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | MILES 0 (115 kV) | 9.3% deviation |
| Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.074 pu |
| Open ROSCOE 5 1 - ROSCOE 4 0 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.056 pu |
| Open ROSCOE 3 0 - ROSCOE 5 1 ckt 1 | high voltage | ROSCOE 5 1 (115 kV) | 1.051 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | SANDERSON 0 (115 kV) | 1.054 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.067 pu |
| Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | high voltage | DEL RIO 1 (115 kV) | 1.051 pu |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | low voltage | UVALDE 0 (115 kV) | 0.847 pu |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | 8% review flag | UVALDE 0 (115 kV) | 14.6% deviation |
| Open UVALDE 0 - BRACKETTVILLE 2 0 ckt 1 | 8% review flag | SABINAL 0 (115 kV) | 8.6% deviation |
| Open BRACKETTVILLE 2 0 - LAUGHLIN A F B 0 ckt 1 | high voltage | BRACKETTVILLE 1 0 (115 kV) | 1.054 pu |
| Open BRACKETTVILLE 2 0 - LAUGHLIN A F B 0 ckt 1 | high voltage | LAUGHLIN A F B 0 (115 kV) | 1.054 pu |
| Open KEMPNER 0 - LAMPASAS 0 ckt 1 | high voltage | LOMETA 0 (115 kV) | 1.054 pu |
| Open KEMPNER 0 - LAMPASAS 0 ckt 1 | high voltage | LAMPASAS 0 (115 kV) | 1.067 pu |
| Open ROSCOE 1 0 - ROSCOE 3 0 ckt 1 | high voltage | ROSCOE 3 0 (115 kV) | 1.058 pu |
| Open SABINAL 0 - UVALDE 0 ckt 1 | high voltage | SABINAL 0 (115 kV) | 1.060 pu |
| Open MENARD 0 - JUNCTION 0 ckt 1 | high voltage | JUNCTION 0 (115 kV) | 1.051 pu |
| Open EDINBURG 3 0 - MISSION 4 1 ckt 1 | 8% review flag | RIO GRANDE CITY 0 (115 kV) | 8.0% deviation |
| Open MERCEDES 0 - SANTA MARIA 0 ckt 1 | high voltage | SANTA MARIA 0 (115 kV) | 1.073 pu |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | low voltage | KINGSVILLE 0 (115 kV) | 0.882 pu |
| Open SARITA 1 1 - KINGSVILLE 0 ckt 1 | 8% review flag | KINGSVILLE 0 (115 kV) | 9.4% deviation |
| Open PEARSALL 1 - CRYSTAL CITY 0 ckt 1 | 8% review flag | CRYSTAL CITY 0 (115 kV) | 8.5% deviation |
| Open BEEVILLE 0 - GOLIAD 0 ckt 1 | high voltage | GOLIAD 0 (115 kV) | 1.086 pu |
| Open RIO HONDO 0 - SEBASTIAN 2 0 ckt 1 | high voltage | RIO HONDO 0 (115 kV) | 1.060 pu |
| Open CORPUS CHRISTI 6 0 - CORPUS CHRISTI 5 0 ckt 1 | high voltage | CORPUS CHRISTI 5 0 (115 kV) | 1.059 pu |
| Open LAREDO 2 0 - LAREDO 3 0 ckt 1 | high voltage | LAREDO 2 0 (115 kV) | 1.064 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | GEORGE WEST 0 (115 kV) | 0.889 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | PREMONT 0 (115 kV) | 0.822 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | FREER 0 (115 kV) | 0.836 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | THREE RIVERS 0 (115 kV) | 0.852 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | low voltage | SAN DIEGO 0 (115 kV) | 0.833 pu |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 8% review flag | GEORGE WEST 0 (115 kV) | 8.8% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 8% review flag | PREMONT 0 (115 kV) | 19.9% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 8% review flag | FREER 0 (115 kV) | 18.1% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 8% review flag | THREE RIVERS 0 (115 kV) | 13.4% deviation |
| Open PREMONT 0 - BRUNI 1 0 ckt 1 | 8% review flag | SAN DIEGO 0 (115 kV) | 17.2% deviation |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | high voltage | PREMONT 0 (115 kV) | 1.067 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | high voltage | FREER 0 (115 kV) | 1.085 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | low voltage | THREE RIVERS 0 (115 kV) | 0.899 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | low voltage | SAN DIEGO 0 (115 kV) | 0.880 pu |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 8% review flag | THREE RIVERS 0 (115 kV) | 8.6% deviation |
| Open FREER 0 - SAN DIEGO 0 ckt 1 | 8% review flag | SAN DIEGO 0 (115 kV) | 12.5% deviation |
| Open THREE RIVERS 0 - SAN DIEGO 0 ckt 1 | high voltage | FREER 0 (115 kV) | 1.051 pu |
| Open FALLS CITY 0 - PLEASANTON 0 ckt 1 | high voltage | FALLS CITY 0 (115 kV) | 1.052 pu |
| Open ATASCOSA 0 - LYTLE 0 ckt 1 | high voltage | LYTLE 0 (115 kV) | 1.055 pu |
| Open OILTON 1 - OILTON 0 ckt 1 | high voltage | OILTON 0 (500 kV) | 1.066 pu |
| Open FORT WORTH 23 0 - FORT WORTH 24 0 ckt 1 | high voltage | FORT WORTH 24 0 (161 kV) | 1.073 pu |
| Open MABANK 2 3 - MABANK 2 2 ckt 1 | high voltage | MABANK 2 2 (115 kV) | 1.058 pu |
| Open TERRELL 1 1 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.060 pu |
| Open TERRELL 2 0 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 0 (161 kV) | 1.060 pu |
| Open TERRELL 2 0 - TERRELL 1 0 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.060 pu |
| Open WILLS POINT 0 - TERRELL 1 1 ckt 1 | high voltage | TERRELL 1 1 (115 kV) | 1.079 pu |
| Open GORDON 0 - DE LEON 0 ckt 1 | high voltage | DE LEON 0 (161 kV) | 1.056 pu |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | 8% review flag | TROY 0 (161 kV) | 8.0% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | 8% review flag | TEMPLE 2 0 (161 kV) | 9.8% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | 8% review flag | TEMPLE 1 1 (161 kV) | 10.6% deviation |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | 8% review flag | TEMPLE 3 0 (161 kV) | 9.5% deviation |
| Open TEMPLE 1 1 - TEMPLE 3 0 ckt 1 | 8% review flag | TEMPLE 3 0 (161 kV) | 8.3% deviation |
| Open BRIDGEPORT 1 - BRIDGEPORT 0 ckt 1 | 8% review flag | BRIDGEPORT 1 (161 kV) | 9.3% deviation |
| Open GRANBURY 2 1 - GRANBURY 2 0 ckt 1 | 8% review flag | GRANBURY 2 1 (161 kV) | 8.2% deviation |
| Open COPPERAS COVE 1 - COPPERAS COVE 0 ckt 1 | 8% review flag | COPPERAS COVE 1 (161 kV) | 10.2% deviation |
| Open CONVERSE 0 - UNIVERSAL CITY 0 ckt 1 | high voltage | CONVERSE 0 (115 kV) | 1.058 pu |
| Open SAN ANTONIO 40 0 - SAN ANTONIO 34 0 ckt 1 | high voltage | SAN ANTONIO 34 0 (115 kV) | 1.057 pu |
| Open AUSTIN 10 0 - AUSTIN 17 0 ckt 1 | high voltage | AUSTIN 10 0 (115 kV) | 1.064 pu |
| Open AUSTIN 37 0 - LEANDER 2 0 ckt 1 | high voltage | LEANDER 2 0 (115 kV) | 1.055 pu |
| Open BRENHAM 2 - BRENHAM 1 ckt 1 | 8% review flag | BRENHAM 2 (115 kV) | 9.1% deviation |
| Open LA GRANGE 2 - FAYETTEVILLE 0 ckt 1 | 8% review flag | FAYETTEVILLE 0 (115 kV) | 8.7% deviation |
| Open CUERO 1 0 - GONZALES 0 ckt 1 | high voltage | GONZALES 0 (115 kV) | 1.050 pu |
| Open GONZALES 0 - NIXON 0 ckt 1 | high voltage | GONZALES 0 (115 kV) | 1.074 pu |
| Open HUTTO 0 - GEORGETOWN 1 0 ckt 1 | high voltage | GEORGETOWN 1 0 (115 kV) | 1.072 pu |
| Open SHINER 0 - SCHULENBURG 0 ckt 1 | high voltage | SCHULENBURG 0 (115 kV) | 1.051 pu |
| Open WASHINGTON 0 - CHAPPELL HILL 0 ckt 1 | high voltage | WASHINGTON 0 (115 kV) | 1.057 pu |
| Open NAVASOTA 0 - WASHINGTON 0 ckt 1 | high voltage | WASHINGTON 0 (115 kV) | 1.065 pu |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | high voltage | GONZALES 0 (115 kV) | 1.071 pu |
| Open CUERO 2 1 - CUERO 1 0 ckt 1 | high voltage | CUERO 1 0 (115 kV) | 1.079 pu |
| Open LEANDER 2 0 - AUSTIN 33 0 ckt 1 | high voltage | LEANDER 2 0 (115 kV) | 1.061 pu |
| Open KENEDY 1 - KENEDY 0 ckt 1 | low voltage | KENEDY 1 (115 kV) | 0.888 pu |
| Open KENEDY 1 - KENEDY 0 ckt 1 | 8% review flag | KENEDY 1 (115 kV) | 11.3% deviation |
| Open COMFORT 0 - BOERNE 2 1 ckt 1 | 8% review flag | COMFORT 0 (115 kV) | 8.9% deviation |
| Open NURSERY 2 - NURSERY 1 ckt 1 | 8% review flag | NURSERY 2 (115 kV) | 8.8% deviation |
| Open CONROE 2 0 - CONROE 4 0 ckt 1 | high voltage | CONROE 2 0 (115 kV) | 1.065 pu |
| Open HOUSTON 30 0 - HOUSTON 54 0 ckt 1 | high voltage | HOUSTON 30 0 (115 kV) | 1.056 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | BAY CITY 1 (115 kV) | 0.867 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | SWEENY 0 (115 kV) | 0.858 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | low voltage | BRAZORIA 0 (115 kV) | 0.877 pu |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | 8% review flag | BAY CITY 1 (115 kV) | 15.4% deviation |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | 8% review flag | SWEENY 0 (115 kV) | 14.6% deviation |
| Open BAY CITY 1 - BAY CITY 0 ckt 1 | 8% review flag | BRAZORIA 0 (115 kV) | 11.2% deviation |
| Open BAY CITY 1 - SWEENY 0 ckt 1 | 8% review flag | SWEENY 0 (115 kV) | 9.3% deviation |
| Open GANADO 0 - EDNA 0 ckt 1 | high voltage | GANADO 0 (115 kV) | 1.066 pu |
| Open FREEPORT 1 2 - FREEPORT 1 1 ckt 1 | 8% review flag | FREEPORT 3 0 (115 kV) | 8.1% deviation |
| Open FREEPORT 1 2 - FREEPORT 3 0 ckt 1 | 8% review flag | FREEPORT 3 0 (115 kV) | 8.2% deviation |
| Open MADISONVILLE 0 - CENTERVILLE 0 ckt 1 | high voltage | CENTERVILLE 0 (115 kV) | 1.069 pu |
| Open ARP 0 - TYLER 2 0 ckt 1 | 8% review flag | ARP 0 (115 kV) | 8.6% deviation |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | 8% review flag | POLLOK 0 (115 kV) | 8.3% deviation |
| Open PALESTINE 2 0 - TENNESSEE COLONY 0 ckt 1 | low voltage | PALESTINE 2 0 (115 kV) | 0.899 pu |
| Open TYLER 4 1 - TYLER 8 0 ckt 1 | 8% review flag | TYLER 8 0 (115 kV) | 9.1% deviation |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | 8% review flag | NACOGDOCHES 2 0 (115 kV) | 8.9% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.897 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.897 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.894 pu |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | 8% review flag | GARRISON 0 (115 kV) | 10.2% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | 8% review flag | ETOILE 0 (115 kV) | 8.5% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | 8% review flag | NACOGDOCHES 2 0 (115 kV) | 9.8% deviation |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | 8% review flag | NACOGDOCHES 3 0 (115 kV) | 8.6% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 1 2 (115 kV) | 0.883 pu |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 2 0 (115 kV) | 0.892 pu |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | 8% review flag | PALESTINE 1 0 (115 kV) | 8.6% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | 8% review flag | JACKSONVILLE 1 2 (115 kV) | 13.0% deviation |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | 8% review flag | JACKSONVILLE 2 0 (115 kV) | 10.8% deviation |
| Open CROCKETT 0 - GRAPELAND 0 ckt 1 | high voltage | GRAPELAND 0 (115 kV) | 1.052 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.891 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.883 pu |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | 8% review flag | BUFFALO 0 (115 kV) | 9.0% deviation |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | 8% review flag | OAKWOOD 0 (115 kV) | 8.3% deviation |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | 8% review flag | TEAGUE 0 (115 kV) | 9.9% deviation |
| Trip MCCAMEY 1 1 unit 1 (wind, 208 MW) | high voltage | DEL RIO 0 (230 kV) | 1.052 pu |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | SHEFFIELD 0 (115 kV) | 1.050 pu |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | SHEFFIELD 0 (115 kV) | 1.050 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | RALLS 2 0 (161 kV) | 1.066 pu |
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
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | PANHANDLE 1 0 (161 kV) | 1.082 pu |
| Trip Reactor PANHANDLE 4 0 (-200 Mvar) | high voltage | MIAMI 0 (500 kV) | 1.088 pu |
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
| Trip Reactor MIAMI 0 (-185 Mvar) | high voltage | MIAMI 1 (161 kV) | 1.078 pu |
| Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | 8% review flag | SAN ANGELO 1 0 (115 kV) | 9.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 3 0 (115 kV) | 0.875 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 2 0 (115 kV) | 0.878 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 2 0 (115 kV) | 0.885 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 3 0 (115 kV) | 0.889 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | HIDALGO 0 (115 kV) | 0.888 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | SAN JUAN 0 (230 kV) | 0.899 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | SAN JUAN 1 (115 kV) | 0.893 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | WESLACO 0 (115 kV) | 0.890 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | ELSA 0 (115 kV) | 0.889 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MISSION 3 0 (115 kV) | 0.886 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | PHARR 0 (115 kV) | 0.898 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | EDINBURG 1 0 (115 kV) | 0.885 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | DONNA 0 (115 kV) | 0.887 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MCALLEN 1 0 (115 kV) | 0.885 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | RIO GRANDE CITY 0 (115 kV) | 0.888 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | PENITAS 0 (115 kV) | 0.894 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | low voltage | MISSION 2 0 (115 kV) | 0.882 pu |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | EDINBURG 3 0 (115 kV) | 10.5% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MCALLEN 2 0 (115 kV) | 10.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | EDINBURG 2 0 (115 kV) | 10.2% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MCALLEN 3 0 (115 kV) | 10.6% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | HIDALGO 0 (115 kV) | 9.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MISSION 4 1 (115 kV) | 10.6% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | SAN JUAN 1 (115 kV) | 10.2% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | LA JOYA 0 (115 kV) | 8.9% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | WESLACO 0 (115 kV) | 10.5% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | ELSA 0 (115 kV) | 9.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MISSION 3 0 (115 kV) | 10.9% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | PHARR 0 (115 kV) | 10.5% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | EDINBURG 1 0 (115 kV) | 10.3% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | DONNA 0 (115 kV) | 10.4% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MCALLEN 1 0 (115 kV) | 10.7% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | RIO GRANDE CITY 0 (115 kV) | 9.2% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | PENITAS 0 (115 kV) | 9.2% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | SULLIVAN CITY 0 (115 kV) | 8.8% deviation |
| Trip Capacitor MISSION 4 1 (380 Mvar) | 8% review flag | MISSION 2 0 (115 kV) | 10.9% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | MCALLEN 2 0 (115 kV) | 0.883 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | MCALLEN 3 0 (115 kV) | 0.878 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | HIDALGO 0 (115 kV) | 0.899 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | SAN JUAN 1 (115 kV) | 0.891 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | WESLACO 0 (115 kV) | 0.894 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | PHARR 0 (115 kV) | 0.879 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | low voltage | DONNA 0 (115 kV) | 0.890 pu |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | MCALLEN 2 0 (115 kV) | 10.1% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | EDINBURG 2 0 (115 kV) | 8.7% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | MCALLEN 3 0 (115 kV) | 11.8% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | HIDALGO 0 (115 kV) | 8.6% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | SAN JUAN 1 (115 kV) | 10.3% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | WESLACO 0 (115 kV) | 10.1% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | ELSA 0 (115 kV) | 8.2% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | PHARR 0 (115 kV) | 12.4% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | DONNA 0 (115 kV) | 10.2% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | MCALLEN 1 0 (115 kV) | 8.8% deviation |
| Trip Capacitor PHARR 0 (283 Mvar) | 8% review flag | MISSION 2 0 (115 kV) | 8.1% deviation |

## Appendix C. Large-load violations set aside by the impact screen

Each row is one violation that is new or worsened with the load but fails the impact screen (section 3); it lowers the strict limit but not the attributable limit. Listed once, with the first load step and round where it appeared and the largest value seen.

**ABILENE 230**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 116.32% of Rate A | -1.4% | 5 | 200 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.871 pu | 1.0% |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.870 pu | 1.0% |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.868 pu | 1.0% |  | 400 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.879 pu | 1.0% |  | 400 | 1 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.889 pu | -0.3% |  | 500 | 1 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.884 pu | -0.6% |  | 500 | 1 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.884 pu | -0.6% |  | 500 | 1 |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.059 pu | -0.0% |  | 600 | 1 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | OAKWOOD 0 (115 kV) | 0.890 pu | 0.3% |  | 600 | 1 |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | DEL RIO 0 (230 kV) | 1.059 pu |  |  | 600 | 1 |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | MCCAMEY 1 1 (230 kV) | 1.056 pu | 0.0% |  | 700 | 1 |
| Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 116.07% of Rate A | 2.5% | 2 | 700 | 1 |
| Trip MCCAMEY 1 1 unit 1 (wind, 208 MW) | high voltage | DEL RIO 0 (230 kV) | 1.065 pu |  |  | 700 | 1 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | DEL RIO 0 (230 kV) | 1.059 pu |  |  | 700 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ETOILE 0 (115 kV) | 0.891 pu | 0.9% |  | 800 | 2 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.878 pu | 0.3% |  | 800 | 2 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.870 pu | 0.3% |  | 800 | 2 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.895 pu | -0.6% |  | 900 | 3 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | SANDERSON 0 (115 kV) | 1.056 pu |  |  | 900 | 3 |

**ROUND ROCK 230**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 116.94% of Rate A | -0.8% |  | 400 | 0 |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | low voltage | TEMPLE 1 1 (161 kV) | 0.889 pu | -0.2% |  | 1000 | 0 |
| Open AUSTIN 3 2 - AUSTIN 3 1 ckt 1 | overload | AUSTIN 3 2 - AUSTIN 3 1 ckt 2 | 114.61% of Rate A | -1.7% | 3 | 1000 | 0 |
| Open AUSTIN 3 2 - AUSTIN 3 1 ckt 2 | overload | AUSTIN 3 2 - AUSTIN 3 1 ckt 1 | 114.61% of Rate A | -1.7% | 3 | 1000 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.889 pu | 0.2% |  | 1000 | 0 |
| Open PAIGE 0 - BASTROP 2 ckt 1 | overload | PAIGE 0 - BASTROP 2 ckt 2 | 113.48% of Rate A | -2.0% |  | 1100 | 1 |
| Open PAIGE 0 - BASTROP 2 ckt 2 | overload | PAIGE 0 - BASTROP 2 ckt 1 | 113.48% of Rate A | -2.0% |  | 1100 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.881 pu | 0.2% |  | 1100 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.882 pu | 0.2% |  | 1200 | 2 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.879 pu | 0.2% |  | 1200 | 2 |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | low voltage | TEMPLE 3 0 (161 kV) | 0.892 pu | -0.2% |  | 1300 | 3 |
| Open AUSTIN 8 0 - AUSTIN 9 0 ckt 1 | overload | AUSTIN 24 0 - AUSTIN 9 0 ckt 1 | 111.33% of Rate A | 0.5% | 4 | 1400 | 3 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.894 pu | -0.1% |  | 1400 | 3 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.893 pu | -0.1% |  | 1400 | 3 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.893 pu | -0.1% |  | 1400 | 3 |
| Open TEMPLE 1 1 - TEMPLE 1 0 ckt 1 | low voltage | TEMPLE 2 0 (161 kV) | 0.893 pu | -0.2% |  | 1500 | 3 |
| Open AUSTIN 24 0 - AUSTIN 27 1 ckt 1 | overload | AUSTIN 24 0 - AUSTIN 27 1 ckt 2 | 110.77% of Rate A | -1.2% | 3 | 1500 | 3 |
| Open AUSTIN 24 0 - AUSTIN 27 1 ckt 2 | overload | AUSTIN 24 0 - AUSTIN 27 1 ckt 1 | 110.77% of Rate A | -1.2% | 3 | 1500 | 3 |

**DALLAS 500**: 

| Event | Type | Element | Worst value | DFAX | Buses from POI | First MW | Round |
|---|---|---|---|---|---|---|---|
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | GARRISON 0 (115 kV) | 0.852 pu | 1.2% |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.851 pu | 1.2% |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.850 pu | 1.2% |  | 300 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.862 pu | 1.2% |  | 300 | 0 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 ckt 1 | overload | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 ckt 1 | 113.03% of Rate A | -0.6% |  | 400 | 0 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.882 pu | -0.4% |  | 400 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 2 0 (115 kV) | 0.869 pu | -0.8% |  | 400 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | NACOGDOCHES 3 0 (115 kV) | 0.870 pu | -0.8% |  | 400 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | OAKWOOD 0 (115 kV) | 0.880 pu | 0.3% |  | 400 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ETOILE 0 (115 kV) | 0.873 pu | 1.1% |  | 600 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | BUFFALO 0 (115 kV) | 0.868 pu | 0.3% |  | 600 | 0 |
| Open TEAGUE 0 - STREETMAN 0 ckt 1 | low voltage | TEAGUE 0 (115 kV) | 0.860 pu | 0.3% |  | 600 | 0 |
| Open GARRISON 0 - NACOGDOCHES 2 0 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.881 pu | -0.8% |  | 700 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | NACOGDOCHES 1 0 (115 kV) | 0.880 pu | 1.1% |  | 700 | 0 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | ZAVALLA 0 (115 kV) | 0.881 pu | 1.1% |  | 700 | 0 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 1 2 (115 kV) | 0.866 pu | 0.3% |  | 700 | 0 |
| Open JACKSONVILLE 1 2 - JACKSONVILLE 1 1 ckt 1 | low voltage | JACKSONVILLE 2 0 (115 kV) | 0.876 pu | 0.3% |  | 700 | 0 |
| Open SAVOY 1 - BELLS 0 ckt 1 | low voltage | DENISON 1 0 (161 kV) | 0.893 pu | 0.0% |  | 800 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | HUNTINGTON 0 (115 kV) | 0.882 pu | 1.1% |  | 800 | 1 |
| Open GARRISON 0 - HENDERSON 1 0 ckt 1 | low voltage | POLLOK 0 (115 kV) | 0.883 pu | 1.1% |  | 800 | 1 |
| Open FORT STOCKTON 1 1 - FORT STOCKTON 1 0 ckt 1 | high voltage | DEL RIO 0 (230 kV) | 1.056 pu | -0.0% |  | 900 | 1 |
| Trip FORT STOCKTON 1 1 unit 1 (wind, 111 MW) | high voltage | DEL RIO 0 (230 kV) | 1.056 pu |  |  | 900 | 1 |
| Trip FORT STOCKTON 2 0 unit 1 (wind, 112 MW) | high voltage | DEL RIO 0 (230 kV) | 1.056 pu |  |  | 900 | 1 |
| Open ODESSA 1 10 - ODESSA 1 0 ckt 1 | high voltage | MCCAMEY 1 1 (230 kV) | 1.055 pu | 0.7% |  | 1000 | 2 |
| Open POLLOK 0 - LUFKIN 3 1 ckt 1 | low voltage | ALTO 0 (115 kV) | 0.893 pu | -0.3% |  | 1000 | 2 |
| Trip MCCAMEY 1 1 unit 1 (wind, 208 MW) | high voltage | DEL RIO 0 (230 kV) | 1.062 pu |  |  | 1000 | 2 |

## Appendix D. Solar + BESS: set-aside violations and review flags

Set aside: new or worsened with the project but failing the impact screen (section 3). Review flags: 8% voltage-deviation flags that pass the impact screen (not violations).

**Round 0, set aside**: 22.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | ODONNELL 0 (115 kV) | 0.887 pu | 0.898 pu | 2.6% |
| SP_DIS | P1 | Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | LAMESA 0 (115 kV) | 0.890 pu | new | 2.6% |
| SP_DIS | P1 | Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | low voltage | PANHANDLE 6 0 (161 kV) | 0.894 pu | new | -0.3% |
| SP_DIS | P1 | Open WINTERS 0 - BLACKWELL 0 ckt 1 | low voltage | WINTERS 0 (115 kV) | 0.894 pu | new | 1.2% |
| SP_DIS | P1 | Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | overload | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 111.75% of Rate A | new | -1.0% |
| SP_DIS | P1 | Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | overload | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 111.75% of Rate A | new | -1.0% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | BALLINGER 0 (115 kV) | 0.876 pu | new | 2.2% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | MILES 0 (115 kV) | 0.869 pu | new | 2.2% |
| LL_DIS | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 137.14% of Rate A | 124.55% of Rate A | 2.3% |
| LL_DIS | P1 | Open ROSCOE 2 1 - HERMLEIGH 2 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 117.42% of Rate A | 113.87% of Rate A | 0.5% |
| LL_DIS | P1 | Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 116.31% of Rate A | 113.23% of Rate A | 0.5% |
| LL_DIS | P1 | Open STERLING CITY 1 0 - WINGATE 0 ckt 1 | overload | MERKEL 1 1 - MERKEL 1 0 ckt 1 | 110.76% of Rate A | new | 1.7% |
| LL_DIS | P1 | Open MERKEL 1 0 - WINGATE 0 ckt 1 | overload | MERKEL 1 1 - MERKEL 1 0 ckt 1 | 111.07% of Rate A | new | 1.3% |
| LL_DIS | P1 | Open HERMLEIGH 1 - HERMLEIGH 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 111.28% of Rate A | new | 0.3% |
| LL_DIS | P1 | Open HERMLEIGH 2 - HERMLEIGH 1 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 117.37% of Rate A | 113.80% of Rate A | 0.5% |
| LL_DIS | P1 | Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 118.93% of Rate A | 114.08% of Rate A | 0.9% |
| LL_DIS | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 139.15% of Rate A | 126.17% of Rate A | -2.6% |
| LL_DIS | P1 | Open SYNDER 0 - ROTAN 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 112.98% of Rate A | 110.90% of Rate A | 0.4% |
| LL_DIS | P1 | Open ALICE 0 - BISHOP 0 ckt 1 | high voltage | ALICE 0 (115 kV) | 1.116 pu | new | 0.1% |
| LL_CHG | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 128.81% of Rate A | 124.55% of Rate A | 2.3% |
| LL_CHG | P1 | Open HERMLEIGH 1 - HERMLEIGH 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 110.38% of Rate A | new | 0.3% |
| LL_CHG | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 130.78% of Rate A | 126.17% of Rate A | -2.6% |

**Round 0, review flags**: 11.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | 8% review flag | NOTREES 0 (115 kV) | 8.5% deviation | new | -1.3% |
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | 8% review flag | SANDERSON 0 (115 kV) | 10.1% deviation | new | 14.0% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | SAN ANGELO 1 0 (115 kV) | 12.6% deviation | 9.9% deviation | 2.2% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | LAREDO 7 1 (115 kV) | 9.3% deviation | new | 1.1% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | EAGLE PASS 1 (115 kV) | 10.3% deviation | new | 1.1% |
| SP_DIS | P1 | Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | 8% review flag | SAN ANGELO 1 0 (115 kV) | 10.9% deviation | 9.7% deviation |  |
| SP_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 8.9% deviation | new | -35.5% |
| LL_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | 8% review flag | ODESSA 6 0 (115 kV) | 8.9% deviation | new | -1.3% |
| LL_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | 8% review flag | SANDERSON 0 (115 kV) | 9.2% deviation | new | 14.0% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 9.4% deviation | new | -12.3% |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 9.0% deviation | new | -35.3% |

**Round 1, set aside**: 17.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | LAMESA 0 (115 kV) | 0.894 pu | new | 2.8% |
| SP_DIS | P1 | Open PANHANDLE 2 1 - PANHANDLE 6 0 ckt 1 | low voltage | PANHANDLE 6 0 (161 kV) | 0.894 pu | new | -0.3% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | BALLINGER 0 (115 kV) | 0.877 pu | new | 2.0% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | MILES 0 (115 kV) | 0.871 pu | new | 2.0% |
| LL_DIS | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 132.74% of Rate A | 122.89% of Rate A | 1.8% |
| LL_DIS | P1 | Open ROSCOE 2 1 - HERMLEIGH 2 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 117.13% of Rate A | 113.75% of Rate A | 0.5% |
| LL_DIS | P1 | Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 116.12% of Rate A | 113.14% of Rate A | 0.5% |
| LL_DIS | P1 | Open MERKEL 1 0 - WINGATE 0 ckt 1 | overload | MERKEL 1 1 - MERKEL 1 0 ckt 1 | 110.27% of Rate A | new | 1.1% |
| LL_DIS | P1 | Open HERMLEIGH 1 - HERMLEIGH 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 111.13% of Rate A | new | 0.3% |
| LL_DIS | P1 | Open HERMLEIGH 2 - HERMLEIGH 1 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 117.08% of Rate A | 113.69% of Rate A | 0.5% |
| LL_DIS | P1 | Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 118.51% of Rate A | 113.90% of Rate A | 0.9% |
| LL_DIS | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 138.53% of Rate A | 125.84% of Rate A | -2.5% |
| LL_DIS | P1 | Open SYNDER 0 - ROTAN 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 112.84% of Rate A | 110.83% of Rate A | 0.4% |
| LL_DIS | P1 | Open ALICE 0 - BISHOP 0 ckt 1 | high voltage | ALICE 0 (115 kV) | 1.116 pu | new | 0.1% |
| LL_CHG | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 126.27% of Rate A | 122.89% of Rate A | 1.8% |
| LL_CHG | P1 | Open HERMLEIGH 1 - HERMLEIGH 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 110.28% of Rate A | new | 0.3% |
| LL_CHG | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 130.31% of Rate A | 125.84% of Rate A | -2.5% |

**Round 1, review flags**: 9.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open MCCAMEY 1 1 - DEL RIO 0 ckt 1 | 8% review flag | SANDERSON 0 (115 kV) | 9.0% deviation | new | 12.5% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | SAN ANGELO 1 0 (115 kV) | 12.4% deviation | 9.8% deviation | 2.0% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | LAREDO 7 1 (115 kV) | 9.0% deviation | new | 0.7% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | EAGLE PASS 1 (115 kV) | 9.9% deviation | new | 0.7% |
| SP_DIS | P1 | Trip Capacitor SAN ANGELO 1 0 (80 Mvar) | 8% review flag | SAN ANGELO 1 0 (115 kV) | 10.8% deviation | 9.7% deviation |  |
| SP_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 9.2% deviation | new | -40.6% |
| LL_DIS | P1 | Open ODESSA 6 0 - GOLDSMITH 0 ckt 1 | 8% review flag | ODESSA 6 0 (115 kV) | 8.6% deviation | new | -0.9% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 8.9% deviation | new | -11.4% |
| LL_CHG | P1 | Open ODESSA 1 8 - ODESSA 1 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 9.5% deviation | new | -40.5% |

**Round 2, set aside**: 14.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open ODONNELL 0 - O DONNELL 1 0 ckt 1 | low voltage | ODONNELL 0 (115 kV) | 0.894 pu | new | 2.1% |
| SP_DIS | P1 | Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | overload | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | 111.00% of Rate A | new | -0.7% |
| SP_DIS | P1 | Open CHRISTOVAL 1 - CHRISTOVAL 0 ckt 2 | overload | CHRISTOVAL 1 - CHRISTOVAL 0 ckt 1 | 111.00% of Rate A | new | -0.7% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | BALLINGER 0 (115 kV) | 0.892 pu | new | 1.8% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | MILES 0 (115 kV) | 0.889 pu | new | 1.8% |
| LL_DIS | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 130.57% of Rate A | 121.00% of Rate A | 1.7% |
| LL_DIS | P1 | Open ROSCOE 2 1 - HERMLEIGH 2 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 114.23% of Rate A | 111.63% of Rate A | 0.4% |
| LL_DIS | P1 | Open ROSCOE 5 1 - ROSCOE 5 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 112.87% of Rate A | 110.76% of Rate A | 0.3% |
| LL_DIS | P1 | Open HERMLEIGH 2 - HERMLEIGH 1 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 114.17% of Rate A | 111.56% of Rate A | 0.4% |
| LL_DIS | P1 | Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 115.33% of Rate A | 111.54% of Rate A | 0.7% |
| LL_DIS | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 135.33% of Rate A | 123.17% of Rate A | -2.3% |
| LL_DIS | P1 | Open SYNDER 0 - ROTAN 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 110.76% of Rate A | new | 0.3% |
| LL_CHG | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 124.15% of Rate A | 121.00% of Rate A | 1.7% |
| LL_CHG | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 127.33% of Rate A | 123.17% of Rate A | -2.3% |

**Round 2, review flags**: 3.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | SAN ANGELO 1 0 (115 kV) | 11.3% deviation | 9.5% deviation | 1.8% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | EAGLE PASS 1 (115 kV) | 9.2% deviation | new | 0.3% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 9.0% deviation | new | -10.4% |

**Round 3, set aside**: 10.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | BALLINGER 0 (115 kV) | 0.893 pu | new | 1.6% |
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | low voltage | MILES 0 (115 kV) | 0.891 pu | new | 1.6% |
| LL_DIS | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 127.88% of Rate A | 119.80% of Rate A | 1.4% |
| LL_DIS | P1 | Open ROSCOE 2 1 - HERMLEIGH 2 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 113.93% of Rate A | 111.49% of Rate A | 0.4% |
| LL_DIS | P1 | Open HERMLEIGH 2 - HERMLEIGH 1 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 113.87% of Rate A | 111.43% of Rate A | 0.4% |
| LL_DIS | P1 | Open ABILENE 5 0 - HAWLEY 0 ckt 1 | overload | HAWLEY 0 - ABILENE 3 0 ckt 1 | 114.95% of Rate A | 111.35% of Rate A | 0.7% |
| LL_DIS | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 134.73% of Rate A | 122.87% of Rate A | -2.3% |
| LL_DIS | P1 | Open SYNDER 0 - ROTAN 0 ckt 1 | overload | ROSCOE 2 1 - ROSCOE 2 0 ckt 1 | 110.58% of Rate A | new | 0.3% |
| LL_CHG | P1 | Open LENORAH 0 - BIG SPRING 3 0 ckt 1 | overload | BIG SPRING 7 0 - BIG SPRING 5 0 ckt 1 | 122.47% of Rate A | 119.80% of Rate A | 1.4% |
| LL_CHG | P1 | Open MARBLE FALLS 3 0 - BUCHANAN DAM 1 0 ckt 1 | overload | BURNET 1 - BUCHANAN DAM 2 0 ckt 1 | 126.92% of Rate A | 122.87% of Rate A | -2.3% |

**Round 3, review flags**: 3.

| Scenario | Cat. | Event | Type | Element | With project | Without project | DFAX |
|---|---|---|---|---|---|---|---|
| SP_DIS | P1 | Open SAN ANGELO 2 0 - SAN ANGELO 1 0 ckt 1 | 8% review flag | SAN ANGELO 1 0 (115 kV) | 11.1% deviation | 9.5% deviation | 1.6% |
| SP_DIS | P1 | Open OILTON 1 - OILTON 0 ckt 1 | 8% review flag | EAGLE PASS 1 (115 kV) | 9.1% deviation | new | 0.1% |
| LL_DIS | P1 | Open EAGLE PASS 0 - DEL RIO 0 ckt 1 | 8% review flag | DEL RIO 1 (115 kV) | 8.7% deviation | new | -9.8% |

