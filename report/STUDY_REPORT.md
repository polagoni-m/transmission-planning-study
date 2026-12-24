# Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid

Steady-state reliability assessment with TPL-001-style P0/P1 events, a large-load (data-center) interconnection study and a solar + battery storage interconnection impact study.

> Study system: ACTIVSg2000, a public, entirely synthetic 2000-bus test case on the footprint of Texas (Texas A&M Electric Grid Test Case Repository, CC BY 4.0). It does not represent the actual ERCOT grid; no ERCOT or utility data are used. Criteria and ratings are stated assumptions. Tool: pandapower (AC Newton-Raphson).

## 1. Executive summary

* **Base case.** The published case solves and reproduces the published voltage solution (median |dV| = 0.00037 pu). The summer-peak study case (loads x1.03) carries 69,122 MW of load with 1,696 MW of losses (2.45% of load); P0 has 0 thermal and 2 voltage exceedances (highest loading 85.8% of Rate A).
* **N-1 (P1).** 3,592 single-element events solved in full AC (3,206 branch, 386 generator): 0 events with thermal violations, 8 with voltage violations, 14 non-convergent, 448 island-forming (radial) outages. Highest post-contingency loading 106.7% of Rate A; lowest voltage 0.845 pu.
* **DC screening vs AC.** LODF/PTDF screening ranks the same events in 5.7 s versus 455 s for full AC. Worst-loading correlation r = 0.965, mean absolute difference 0.39 percentage points; no event overloads in AC, and the DC screen agrees (0 DC over-limit events; 73 flagged for AC review, all confirmed within limits).
* **Large load at ABILENE 230** (230 kV): 200 MW on the existing network, limited by non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 (L259)"; 300 MW after 2 tested upgrade(s).
* **Large load at ROUND ROCK 230** (230 kV): 900 MW on the existing network, limited by overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322) (115.9% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 (I525)"; 1,600 MW after 3 tested upgrade(s).
* **Large load at DALLAS 500** (500 kV): 1,200 MW on the existing network, limited by overload on MANSFIELD 0 - GLEN ROSE 1 0 (L692) (110.4% of Rate A) for "Open GRANBURY 1 0 - GLEN ROSE 1 0 (L1089)"; 1,900 MW after 2 tested upgrade(s).
* **Solar + BESS at ODESSA 230** (400 MW solar + 200 MW BESS): 8 attributable violations across 4 dispatch scenarios on the existing network; 1 after 2 tested upgrade(s). Short-circuit ratio at the POI 7.3.

![Study overview](figures/hero.png)

## 2. Study system and data

| Item | Value |
|---|---|
| Case | ACTIVSg2000 (synthetic, Texas footprint), MATPOWER format |
| Source | `https://raw.githubusercontent.com/MATPOWER/matpower/8.0/data/case_ACTIVSg2000.m` |
| SHA-256 | `8d00618de8fd10bf35a599f59d2deebfecd0d86e28fcff73219ad7c4ebab860b` |
| Buses / lines / transformers | 2000 / 2359 / 847 |
| Generators in service / total | 389 / 485 (+59 static renewable units) |
| Loads | 1125 |
| Voltage levels (kV) | 13.2, 13.8, 18, 20, 22, 24, 115, 161, 230, 500 |
| Published case load / generation / losses (MW) | 67,109.2 / 68,721.4 / 1,612.2 |

Licence and credit: ACTIVSg2000 by A.B. Birchfield, T. Xu, K.M. Gegner, K.S. Shetye and T.J. Overbye, CC BY 4.0; reference: Birchfield et al., "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," IEEE Trans. Power Systems 32(4), 2017. pandapower: BSD-3-Clause.

## 3. Study criteria and assumptions

| Criterion | Value |
|---|---|
| P0 thermal limit | 100% of Rate A (normal rating) |
| P1 thermal limit | 100% of Rate B; Rate B assumed = 1.10 x Rate A (the case has no Rate B) |
| Loading measure | larger of the from-end and to-end apparent power (MVA) / rating |
| P0 voltage range | 0.95 - 1.05 pu |
| P1 voltage range | 0.90 - 1.10 pu |
| Monitored elements | buses and branches >= 100 kV (1551 buses, 2749 branches) |
| P1 events | every in-service branch (line or transformer) and every in-service generator above 1 MW; the slack unit and its radial connection are excluded |
| Island-forming outages | de-energised island removed; its load reported as consequential load loss; its generation redispatched |
| Non-convergence | warm start, then DC start, then flat start; still failing = reported as non-convergent (potential voltage instability) |
| Generator response | lost or added MW shared by in-service units in proportion to Pmax within Pmin/Pmax; slack absorbs residual and losses |
| Reactive limits | generator Q limits enforced (PV to PQ switching) |
| Project attribution | new violation, or pre-existing violation worsened by > 2 pp loading / > 0.01 pu; new voltage violations counted beyond 0.005 pu of the limit |

These criteria are modelled on typical planning criteria and the NERC TPL-001 event categories. They are study assumptions, not any planning authority's criteria.

## 4. Study case and base-case (P0) results

Summer-peak study case: Published ACTIVSg2000 loads scaled by 1.03 (P and Q) as a summer-peak load-growth scenario; the increase is redispatched across units in proportion to Pmax within their limits. Load factor 1.03; the 2,013 MW increase is redispatched (unplaced: 0.0 MW). Remaining upward headroom on committed units: 7,771 MW.

| Quantity | Summer peak |
|---|---|
| Load (MW / Mvar) | 69,122.5 / 19,584.8 |
| Generation (MW) | 70,818.7 |
| Losses (MW, % of load) | 1,696.2 (2.45%) |
| Power-balance mismatch (MW) | -0.00e+00 |
| Monitored voltage min / mean / max (pu) | 0.9628 / 1.0031 / 1.0553 |
| Highest branch loading | 85.8% of Rate A (BAYTOWN 2 2 - BAYTOWN 2 1 (I585)) |
| P0 thermal / voltage exceedances | 0 / 2 |

P0 exceedances (pre-existing in the study case; used as the reference for project attribution):

| Type | Element | Value | Limit |
|---|---|---|---|
| high_v | PANHANDLE 2 0 (500 kV) | 1.0546 | 1.05 |
| high_v | MIAMI 0 (500 kV) | 1.0553 | 1.05 |

Case validation: re-solving the published case gives median / 95th-percentile / max |dV| of 0.00037 / 0.0062 / 0.0307 pu against the voltages stored in the case file (95th-percentile angle difference 0.162 deg).

![Base case](figures/base_case.png)

## 5. Contingency analysis (P1)

| Result | Value |
|---|---|
| P1 events defined / solved in AC | 3,592 / 3,592 |
| Branch / generator events | 3,206 / 386 |
| Converged / non-convergent | 3,578 / 14 |
| Island-forming outages (with load loss) | 448 (5) |
| Largest consequential load loss (MW) | 45.1 |
| Events with thermal violations | 0 |
| Events with voltage violations | 8 |
| Thermal / low-V / high-V violations | 0 / 12 / 67 |
| Distinct overloaded elements | 0 |
| Highest post-contingency loading | 106.7% of Rate A |
| Lowest post-contingency voltage | 0.845 pu |
| AC solve time | 455 s (127 ms per event) |

Worst events by post-contingency loading:

| Event | Max loading (% Rate A) | Most loaded element | Vmin (pu) | Thermal | Voltage |
|---|---|---|---|---|---|
| Open POINT COMFORT 2 0 - WADSWORTH 0 (L1777) | 106.7 | BAY CITY 0 - WADSWORTH 1 (L1860) | 0.912 | 0 | 0 |
| Open GREGORY 0 - CORPUS CHRISTI 1 0 (L465) | 105.8 | GREGORY 1 - GREGORY 0 (I163) | 0.959 | 0 | 0 |
| Open WICHITA FALLS 1 0 - OLNEY 1 0 (L168) | 104.9 | WICHITA FALLS 4 0 - WICHITA FALLS 1 1 (L124) | 0.959 | 0 | 0 |
| Open FLINT 0 - TYLER 7 1 (L2227) | 104.4 | FRANKSTON 0 - MURCHISON 0 (L2248) | 0.963 | 0 | 0 |
| Open THOMPSONS 0 - SUGAR LAND 2 0 (L1904) | 104.1 | SUGAR LAND 3 1 - MISSOURI CITY 2 0 (L1722) | 0.960 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 (I84) | 103.9 | CHRISTOVAL 1 - CHRISTOVAL 0 (I85) | 0.963 | 0 | 0 |
| Open CHRISTOVAL 1 - CHRISTOVAL 0 (I85) | 103.9 | CHRISTOVAL 1 - CHRISTOVAL 0 (I84) | 0.963 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 (I745) | 103.8 | THOMPSONS 2 - THOMPSONS 1 (I746) | 0.963 | 0 | 0 |
| Open THOMPSONS 2 - THOMPSONS 1 (I746) | 103.8 | THOMPSONS 2 - THOMPSONS 1 (I745) | 0.963 | 0 | 0 |
| Open GOLIAD 0 - YORKTOWN 0 (L580) | 103.7 | KENEDY 1 - KENEDY 0 (I492) | 0.963 | 0 | 0 |
| Open MCALLEN 1 0 - MISSION 2 0 (L540) | 103.6 | MCALLEN 1 0 - MISSION 2 0 (L539) | 0.961 | 0 | 0 |
| Open MCALLEN 1 0 - MISSION 2 0 (L539) | 103.6 | MCALLEN 1 0 - MISSION 2 0 (L540) | 0.961 | 0 | 0 |

<details><summary>P1 violation table (all 93 violations)</summary>

| Event | Type | Element | Value | Limit |
|---|---|---|---|---|
| Open ODESSA 6 0 - GOLDSMITH 0 (L43) | low_v | ODESSA 6 0 (115 kV) | 0.898 | 0.90 |
| Open UVALDE 0 - BRACKETTVILLE 2 0 (L309) | low_v | UVALDE 0 (115 kV) | 0.860 | 0.90 |
| Open EDINBURG 3 0 - MISSION 4 1 (L351) | diverged | (no solution) |  |  |
| Open SARITA 1 1 - KINGSVILLE 0 (L414) | low_v | KINGSVILLE 0 (115 kV) | 0.887 | 0.90 |
| Open MISSION 4 0 - ARMSTRONG 1 0 (L431) | diverged | (no solution) |  |  |
| Open MISSION 4 0 - ARMSTRONG 1 0 (L432) | diverged | (no solution) |  |  |
| Open MISSION 4 0 - ARMSTRONG 1 0 (L433) | diverged | (no solution) |  |  |
| Open MISSION 1 0 - SAN JUAN 0 (L440) | diverged | (no solution) |  |  |
| Open MISSION 1 0 - SAN JUAN 0 (L441) | diverged | (no solution) |  |  |
| Open FALCON HEIGHTS 1 0 - ROMA 0 (L447) | diverged | (no solution) |  |  |
| Open HARLINGEN 2 0 - HARLINGEN 1 0 (L479) | diverged | (no solution) |  |  |
| Open BROWNSVILLE 1 0 - MISSION 1 0 (L495) | diverged | (no solution) |  |  |
| Open SAN PERLITA 0 - CORPUS CHRISTI 3 0 (L504) | diverged | (no solution) |  |  |
| Open PREMONT 0 - BRUNI 1 0 (L550) | low_v | PREMONT 0 (115 kV) | 0.845 | 0.90 |
| Open PREMONT 0 - BRUNI 1 0 (L550) | low_v | FREER 0 (115 kV) | 0.859 | 0.90 |
| Open PREMONT 0 - BRUNI 1 0 (L550) | low_v | THREE RIVERS 0 (115 kV) | 0.869 | 0.90 |
| Open PREMONT 0 - BRUNI 1 0 (L550) | low_v | SAN DIEGO 0 (115 kV) | 0.855 | 0.90 |
| Open FREER 0 - SAN DIEGO 0 (L551) | low_v | SAN DIEGO 0 (115 kV) | 0.886 | 0.90 |
| Open MISSION 1 3 - MISSION 1 0 (I176) | diverged | (no solution) |  |  |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | EDINBURG 3 0 (115 kV) | 1.244 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BRUNI 2 0 (115 kV) | 1.102 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MCALLEN 2 0 (115 kV) | 1.251 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SARITA 3 0 (115 kV) | 1.175 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | HEBBRONVILLE 0 (115 kV) | 1.111 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | PROGRESO 0 (115 kV) | 1.264 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | EDINBURG 2 0 (115 kV) | 1.252 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MERCEDES 0 (115 kV) | 1.229 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | EDCOUCH 0 (115 kV) | 1.247 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MCALLEN 3 0 (115 kV) | 1.265 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN YGNACIO 0 (115 kV) | 1.115 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | HIDALGO 0 (115 kV) | 1.245 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 4 0 (230 kV) | 1.214 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 4 1 (115 kV) | 1.240 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN JUAN 0 (230 kV) | 1.228 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN JUAN 1 (115 kV) | 1.254 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | FALCON HEIGHTS 2 0 (115 kV) | 1.136 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | FALCON HEIGHTS 1 0 (115 kV) | 1.141 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | LA JOYA 0 (115 kV) | 1.214 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SEBASTIAN 2 0 (115 kV) | 1.231 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ARMSTRONG 2 0 (115 kV) | 1.175 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | WESLACO 0 (115 kV) | 1.268 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | HARLINGEN 1 0 (115 kV) | 1.223 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ELSA 0 (115 kV) | 1.259 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BROWNSVILLE 2 0 (230 kV) | 1.191 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BROWNSVILLE 2 1 (115 kV) | 1.184 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 1 0 (230 kV) | 1.215 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 1 1 (115 kV) | 1.234 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 3 0 (115 kV) | 1.239 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | CORPUS CHRISTI 3 0 (230 kV) | 1.111 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | RIO HONDO 0 (115 kV) | 1.249 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | PHARR 0 (115 kV) | 1.274 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SANTA ROSA 1 0 (115 kV) | 1.254 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | OLMITO 0 (115 kV) | 1.216 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | EDINBURG 1 0 (115 kV) | 1.264 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | PORT ISABEL 0 (115 kV) | 1.198 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | DONNA 0 (115 kV) | 1.258 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | LOS FRESNOS 0 (115 kV) | 1.234 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | HARLINGEN 2 0 (115 kV) | 1.228 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | RIVIERA 0 (115 kV) | 1.166 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ROMA 0 (115 kV) | 1.141 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SANTA MARIA 0 (115 kV) | 1.260 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MCALLEN 1 0 (115 kV) | 1.256 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | FALFURRIAS 0 (115 kV) | 1.189 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BROWNSVILLE 3 0 (115 kV) | 1.207 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | RIO GRANDE CITY 0 (115 kV) | 1.226 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SARITA 1 0 (230 kV) | 1.145 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SARITA 1 1 (115 kV) | 1.161 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | LAREDO 4 0 (230 kV) | 1.104 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | LAREDO 4 1 (115 kV) | 1.103 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ARMSTRONG 1 0 (230 kV) | 1.154 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ARMSTRONG 1 1 (115 kV) | 1.170 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | PENITAS 0 (115 kV) | 1.218 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SULLIVAN CITY 0 (115 kV) | 1.213 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | MISSION 2 0 (115 kV) | 1.245 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | GRULLA 0 (115 kV) | 1.203 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SARITA 2 0 (115 kV) | 1.173 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | HARGILL 0 (115 kV) | 1.248 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN BENITO 0 (115 kV) | 1.236 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN PERLITA 0 (230 kV) | 1.164 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SAN PERLITA 1 (115 kV) | 1.204 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | ZAPATA 0 (115 kV) | 1.131 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SANTA ROSA 2 0 (115 kV) | 1.250 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | RAYMONDVILLE 0 (115 kV) | 1.189 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BROWNSVILLE 1 0 (230 kV) | 1.205 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | BROWNSVILLE 1 1 (115 kV) | 1.205 | 1.10 |
| Open MISSION 1 4 - MISSION 1 0 (I177) | high_v | SEBASTIAN 1 0 (115 kV) | 1.226 | 1.10 |
| Open OILTON 1 - OILTON 0 (I227) | diverged | (no solution) |  |  |
| Open KENEDY 1 - KENEDY 0 (I492) | low_v | KENEDY 1 (115 kV) | 0.893 | 0.90 |
| Open BAY CITY 1 - BAY CITY 0 (I684) | low_v | BAY CITY 1 (115 kV) | 0.885 | 0.90 |
| Open BAY CITY 1 - BAY CITY 0 (I684) | low_v | SWEENY 0 (115 kV) | 0.874 | 0.90 |
| Open BAY CITY 1 - BAY CITY 0 (I684) | low_v | BRAZORIA 0 (115 kV) | 0.890 | 0.90 |
| Trip gen 132 at MISSION 1 3 (176 MW) | diverged | (no solution) |  |  |
| Trip gen 133 at MISSION 1 4 (111 MW) | diverged | (no solution) |  |  |

</details>

Mitigation notes for the base-case P1 results: the voltage violations are at 115, 230 kV buses; low-voltage cases are candidates for local reactive support (shunt capacitors) or a second source, high-voltage cases for reactors or capacitor switching, and the non-convergent events are flagged for a detailed voltage-stability (PV/QV) review. These pre-existing conditions are the reference against which both projects are measured.

![Worst P1 events](figures/n1_worst.png)

### DC (PTDF/LODF) screening compared with full AC

| Statistic | Value |
|---|---|
| Events compared (converged, non-islanding) | 3,129 |
| AC thermal-violation events / DC over-limit events | 0 / 0 |
| DC-flagged events (>= 90% of limit) | 73 |
| Recall of AC thermal events: DC over limit / DC flagged | no AC thermal events to recall |
| Recall within DC top-N ranking | n/a |
| Worst-loading Pearson r / MAE | 0.965 / 0.39 pp |
| Branch-flow points compared | 8,598,891 |
| Flow MAE / 95th pct abs error / R^2 | 0.04 MW / 0.13 MW / 0.999999 |
| Screening time vs AC time | 5.7 s vs 455 s |

The linear screen is applied to the solved AC base case (base Mvar held constant), so it captures active-power redistribution well; voltage violations and non-convergence are AC phenomena that the DC screen does not see, which is why the study keeps a full AC check on every screened event set.

![DC vs AC](figures/dc_vs_ac.png)

## 6. Large-load (data-center) interconnection study

A constant-power load at 0.98 power factor (lagging) is added at each candidate POI in 100 MW steps up to 3000 MW. Each step is redispatched and solved for P0 and for a screened P1 set (DC-flagged events, DC top-40, all branch outages within 2 buses of the POI, and every event that violated pre-project) in full AC. The maximum load is the last step with no violation attributable to the load. The governing violation selects the next upgrade: reconductor (Rate A x1.5, R x0.7, assumed) for a line on first overload, a second circuit / parallel transformer after that, and a 150 Mvar shunt capacitor for low voltage or non-convergence.

### POI ABILENE 230: ABILENE 2 0 (230 kV, West-central Texas)

| Round | Network | Max load (MW) | Limiting violation |
|---|---|---|---|
| 0 | existing network | 200 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 (L259)" at 300 MW |
| 1 | Add 150 Mvar shunt capacitor at ABILENE 2 0 | 200 | overload on ABILENE 3 0 - ABILENE 1 3 (L323) (134.2% of Rate A) for "Open ABILENE 2 0 - ALBANY 1 1 (L259)" at 300 MW |
| 2 | Add 150 Mvar shunt capacitor at ABILENE 2 0; Reconductor ABILENE 3 0 - ABILENE 1 3 (L323): Rate A x1.5 | 300 | non-convergence for "Open ABILENE 2 0 - ALBANY 1 1 (L259)" at 400 MW |
| 3 | Add 150 Mvar shunt capacitor at ABILENE 2 0; Reconductor ABILENE 3 0 - ABILENE 1 3 (L323): Rate A x1.5; Add 150 Mvar shunt capacitor at ABILENE 2 0 | 300 | high voltage on ABILENE 2 0 (230 kV) (1.065 pu) for "System intact (P0)" at 400 MW |

### POI ROUND ROCK 230: ROUND ROCK 3 1 (230 kV, Central Texas (north of Austin))

| Round | Network | Max load (MW) | Limiting violation |
|---|---|---|---|
| 0 | existing network | 900 | overload on PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322) (115.9% of Rate A) for "Open ROUND ROCK 3 1 - ROUND ROCK 3 0 (I525)" at 1,000 MW |
| 1 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322): Rate A x1.5 | 1,000 | overload on ROUND ROCK 3 1 - AUSTIN 1 1 (L1636) (110.7% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 (L1317)" at 1,100 MW |
| 2 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (L1636): Rate A x1.5 | 1,200 | overload on PFLUGERVILLE 1 - AUSTIN 2 1 (L1321) (111.5% of Rate A) for "Open ROCKDALE 1 0 - PFLUGERVILLE 0 (L1317)" at 1,300 MW |
| 3 | Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (L1636): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (L1321): Rate A x1.5 | 1,600 | overload on ROUND ROCK 3 1 - ROUND ROCK 4 0 (L1637) (116.2% of Rate A) for "Open PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322)" at 1,700 MW |

### POI DALLAS 500: DALLAS 1 0 (500 kV, North Texas (Dallas))

| Round | Network | Max load (MW) | Limiting violation |
|---|---|---|---|
| 0 | existing network | 1,200 | overload on MANSFIELD 0 - GLEN ROSE 1 0 (L692) (110.4% of Rate A) for "Open GRANBURY 1 0 - GLEN ROSE 1 0 (L1089)" at 1,300 MW |
| 1 | Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (L692): Rate A x1.5 | 1,700 | overload on JEWETT 1 1 - FRANKLIN 1 (L2309) (110.2% of Rate A) for "Open RIESEL 1 0 - CORSICANA 2 0 (L972)" at 1,800 MW |
| 2 | Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (L692): Rate A x1.5; Reconductor JEWETT 1 1 - FRANKLIN 1 (L2309): Rate A x1.5 | 1,900 | non-convergence for "Open POINT COMFORT 2 0 - WADSWORTH 0 (L1777)" at 2,000 MW |
| 3 | Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (L692): Rate A x1.5; Reconductor JEWETT 1 1 - FRANKLIN 1 (L2309): Rate A x1.5; Add 150 Mvar shunt capacitor at DALLAS 1 0 | 1,900 | non-convergence for "Open POINT COMFORT 2 0 - WADSWORTH 0 (L1777)" at 2,000 MW |

![Large-load capacity by upgrade round](figures/large_load_curves.png)

## 7. Solar + BESS interconnection impact study

Project: 400 MW solar PV + 200 MW battery storage behind one POI at ODESSA 1 10 (230 kV, West Texas (Permian Basin)). The plant regulates the POI voltage to its pre-project value within +/-0.95 power factor at 600 MW (assumed reactive capability). Its output displaces other units by participation-factor redispatch. Each scenario is compared with the same case without the project, on the same screened P1 event set (both cases' DC screens, outages within three buses of the POI, loss of the plant).

| Scenario | Dispatch |
|---|---|
| SP_DIS | Summer peak, solar at 100%, BESS discharging at 100% |
| SP_CHG | Summer peak, solar at 100%, BESS charging at 100% |
| LL_DIS | Light load (60% of summer peak, switched shunt capacitors off), existing wind/solar at maximum, project solar at 100%, BESS discharging |
| LL_CHG | Light load (60% of summer peak, switched shunt capacitors off), existing wind/solar at maximum, project solar at 100%, BESS charging |

**Round 0** - network: existing; attributable violations: 8

| Scenario | Plant MW | Plant Mvar | P1 max load pre (%) | P1 max load post (%) | POI V (pu) | P1 Vmin pre / post | Attrib. thermal / V / div. | Events |
|---|---|---|---|---|---|---|---|---|
| SP_DIS | 600 | 116 | 106.7 | 137.9 | 1.033 | 0.898 / 0.872 | 3 / 3 / 1 | 148 |
| SP_CHG | 200 | 24 | 106.7 | 107.1 | 1.033 | 0.912 / 0.897 | 0 / 0 / 0 | 144 |
| LL_DIS | 600 | 39 | 106.9 | 131.8 | 1.007 | 0.795 / 0.756 | 1 / 0 / 0 | 112 |
| LL_CHG | 200 | 5 | 106.9 | 106.2 | 1.007 | 0.795 / 0.796 | 0 / 0 / 0 | 112 |

| Scenario | Event | Type | Element | With project | Without project |
|---|---|---|---|---|---|
| SP_DIS | Open ODESSA 6 0 - GOLDSMITH 0 (L43) | low_v | ODESSA 6 0 (115 kV) | 0.879 | 0.898 |
| SP_DIS | Open MCCAMEY 1 1 - DEL RIO 0 (L53) | thermal | ODESSA 1 10 - ODESSA 1 0 (I34) | 112.330 | new |
| SP_DIS | Open MCCAMEY 1 1 - DEL RIO 0 (L53) | low_v | SANDERSON 0 (115 kV) | 0.872 | new |
| SP_DIS | Open ODESSA 1 10 - STERLING CITY 1 0 (L83) | thermal | ODESSA 1 10 - ODESSA 1 0 (I34) | 137.883 | new |
| SP_DIS | Open ODESSA 1 10 - STERLING CITY 1 0 (L83) | low_v | DEL RIO 1 (115 kV) | 0.888 | new |
| SP_DIS | Open ODESSA 1 8 - ODESSA 1 0 (I32) | diverged |  |  | new |
| SP_DIS | Open ODESSA 1 10 - ODESSA 1 0 (I34) | thermal | MONAHANS 1 0 - ODESSA 4 0 (L30) | 117.069 | new |
| LL_DIS | Open ODESSA 1 10 - STERLING CITY 1 0 (L83) | thermal | ODESSA 1 10 - ODESSA 1 0 (I34) | 119.762 | new |

**Round 1** - network: Add parallel transformer alongside ODESSA 1 10 - ODESSA 1 0 (I34); attributable violations: 3

| Scenario | Plant MW | Plant Mvar | P1 max load pre (%) | P1 max load post (%) | POI V (pu) | P1 Vmin pre / post | Attrib. thermal / V / div. | Events |
|---|---|---|---|---|---|---|---|---|
| SP_DIS | 600 | 116 | 106.6 | 108.1 | 1.022 | 0.912 / 0.885 | 0 / 1 / 1 | 149 |
| SP_CHG | 200 | 26 | 106.6 | 114.2 | 1.022 | 0.912 / 0.894 | 0 / 1 / 0 | 146 |
| LL_DIS | 600 | 34 | 106.9 | 105.8 | 1.004 | 0.795 / 0.797 | 0 / 0 / 0 | 113 |
| LL_CHG | 200 | 2 | 106.9 | 106.1 | 1.004 | 0.795 / 0.796 | 0 / 0 / 0 | 113 |

| Scenario | Event | Type | Element | With project | Without project |
|---|---|---|---|---|---|
| SP_DIS | Open MCCAMEY 1 1 - DEL RIO 0 (L53) | low_v | SANDERSON 0 (115 kV) | 0.885 | new |
| SP_DIS | Open ODESSA 1 8 - ODESSA 1 0 (I32) | diverged |  |  | new |
| SP_CHG | Open ODESSA 1 8 - ODESSA 1 0 (I32) | low_v | DEL RIO 1 (115 kV) | 0.894 | new |

**Round 2** - network: Add parallel transformer alongside ODESSA 1 10 - ODESSA 1 0 (I34); Add parallel transformer alongside ODESSA 1 8 - ODESSA 1 0 (I32); attributable violations: 1

| Scenario | Plant MW | Plant Mvar | P1 max load pre (%) | P1 max load post (%) | POI V (pu) | P1 Vmin pre / post | Attrib. thermal / V / div. | Events |
|---|---|---|---|---|---|---|---|---|
| SP_DIS | 600 | 82 | 106.3 | 108.1 | 1.025 | 0.886 / 0.891 | 0 / 1 / 0 | 151 |
| SP_CHG | 200 | 9 | 106.3 | 106.5 | 1.025 | 0.886 / 0.914 | 0 / 0 / 0 | 148 |
| LL_DIS | 600 | 34 | 106.9 | 105.5 | 1.006 | 0.794 / 0.798 | 0 / 0 / 0 | 114 |
| LL_CHG | 200 | 2 | 106.9 | 106.0 | 1.006 | 0.794 / 0.796 | 0 / 0 / 0 | 114 |

| Scenario | Event | Type | Element | With project | Without project |
|---|---|---|---|---|---|
| SP_DIS | Open ODESSA 6 0 - GOLDSMITH 0 (L43) | low_v | ODESSA 6 0 (115 kV) | 0.891 | new |

**Round 3** - network: Add parallel transformer alongside ODESSA 1 10 - ODESSA 1 0 (I34); Add parallel transformer alongside ODESSA 1 8 - ODESSA 1 0 (I32); Add 150 Mvar shunt capacitor at ODESSA 6 0; attributable violations: 68

| Scenario | Plant MW | Plant Mvar | P1 max load pre (%) | P1 max load post (%) | POI V (pu) | P1 Vmin pre / post | Attrib. thermal / V / div. | Events |
|---|---|---|---|---|---|---|---|---|
| SP_DIS | 600 | 197 | P0 first | P0 first | 1.082 | P0 first / P0 first | 0 / 26 / 0 | 0 |
| SP_CHG | 200 | 197 | P0 first | P0 first | 1.107 | P0 first / P0 first | 0 / 36 / 0 | 0 |
| LL_DIS | 600 | 39 | 264.3 | 260.7 | 1.017 | 0.811 / 0.813 | 0 / 3 / 0 | 100 |
| LL_CHG | 200 | 0 | 264.3 | 263.6 | 1.017 | 0.811 / 0.812 | 0 / 3 / 0 | 99 |

| Scenario | Event | Type | Element | With project | Without project |
|---|---|---|---|---|---|
| SP_DIS | System intact (P0) | high_v | VAN HORN 0 (115 kV) | 1.120 | 1.075 |
| SP_DIS | System intact (P0) | high_v | IRAAN 2 0 (115 kV) | 1.085 | new |
| SP_DIS | System intact (P0) | high_v | PRESIDIO 1 0 (115 kV) | 1.116 | 1.067 |
| SP_DIS | System intact (P0) | high_v | MONAHANS 2 0 (115 kV) | 1.098 | 1.064 |
| SP_DIS | System intact (P0) | high_v | GRANDFALLS 0 (115 kV) | 1.095 | 1.055 |
| SP_DIS | System intact (P0) | high_v | ODESSA 4 0 (115 kV) | 1.067 | 1.056 |
| SP_DIS | System intact (P0) | high_v | NOTREES 0 (115 kV) | 1.140 | 1.124 |
| SP_DIS | System intact (P0) | high_v | ODESSA 6 0 (115 kV) | 1.194 | 1.176 |
| SP_DIS | System intact (P0) | high_v | ALPINE 0 (115 kV) | 1.095 | new |
| SP_DIS | System intact (P0) | high_v | FORT DAVIS 0 (115 kV) | 1.110 | 1.069 |
| SP_DIS | System intact (P0) | high_v | MCCAMEY 1 0 (115 kV) | 1.064 | new |
| SP_DIS | System intact (P0) | high_v | MCCAMEY 1 1 (230 kV) | 1.074 | new |
| SP_DIS | System intact (P0) | high_v | FORT STOCKTON 1 0 (115 kV) | 1.087 | new |
| SP_DIS | System intact (P0) | high_v | ANDREWS 0 (115 kV) | 1.090 | 1.077 |
| SP_DIS | System intact (P0) | high_v | MONAHANS 1 0 (115 kV) | 1.093 | 1.060 |
| SP_DIS | System intact (P0) | high_v | MONAHANS 1 6 (230 kV) | 1.086 | new |
| SP_DIS | System intact (P0) | high_v | LENORAH 0 (115 kV) | 1.055 | new |
| SP_DIS | System intact (P0) | high_v | IRAAN 3 0 (115 kV) | 1.084 | new |
| SP_DIS | System intact (P0) | high_v | IRAAN 1 0 (115 kV) | 1.089 | new |
| SP_DIS | System intact (P0) | high_v | ODESSA 1 10 (230 kV) | 1.082 | new |
| SP_DIS | System intact (P0) | high_v | FORT STOCKTON 2 0 (115 kV) | 1.088 | new |
| SP_DIS | System intact (P0) | high_v | FORT STOCKTON 3 0 (115 kV) | 1.094 | new |
| SP_DIS | System intact (P0) | high_v | KERMIT 0 (115 kV) | 1.111 | 1.081 |
| SP_DIS | System intact (P0) | high_v | PECOS 0 (115 kV) | 1.117 | 1.084 |
| SP_DIS | System intact (P0) | high_v | SHEFFIELD 0 (115 kV) | 1.081 | new |
| SP_DIS | System intact (P0) | high_v | GOLDSMITH 0 (115 kV) | 1.154 | 1.134 |
| SP_CHG | System intact (P0) | high_v | VAN HORN 0 (115 kV) | 1.159 | 1.075 |
| SP_CHG | System intact (P0) | high_v | IRAAN 2 0 (115 kV) | 1.126 | new |
| SP_CHG | System intact (P0) | high_v | PRESIDIO 1 0 (115 kV) | 1.157 | 1.067 |
| SP_CHG | System intact (P0) | high_v | SANDERSON 0 (115 kV) | 1.103 | new |

Recommended mitigation set (round 2): Add parallel transformer alongside ODESSA 1 10 - ODESSA 1 0 (I34); Add parallel transformer alongside ODESSA 1 8 - ODESSA 1 0 (I32); 1 attributable violation(s) remain.
Tested and rejected: Add 150 Mvar shunt capacitor at ODESSA 6 0 (attributable violations rose to 68).

Remaining attributable violation(s) with the recommended set:

| Scenario | Event | Type | Element | Value | Limit |
|---|---|---|---|---|---|
| SP_DIS | Open ODESSA 6 0 - GOLDSMITH 0 (L43) | low_v | ODESSA 6 0 (115 kV) | 0.891 | 0.9 |

### Short-circuit contribution

Method: Thevenin impedance from the network admittance matrix with synchronous units as x''d = 0.20 pu on their MVA base (assumed), loads neglected, voltage factor c = 1.10 (IEC 60909 style); the inverter-based plant is a current source at 1.2 x rated current (assumed).

| Quantity | Value |
|---|---|
| Grid fault level at POI (MVA) | 4,372 |
| Three-phase fault current without project (kA) | 10.97 |
| Plant contribution (kA) | 1.81 |
| Fault current with project (kA) | 12.78 |
| Short-circuit ratio (fault MVA / plant MW) | 7.3 |

![Solar + BESS](figures/gen_interconnect.png)

## 8. Conclusions

* The summer-peak study case is P0-secure thermally (highest loading 85.8% of Rate A); P1 analysis of 3,592 events finds 0 thermal-violation events, 8 voltage-violation events and 14 non-convergent events.
* Linear PTDF/LODF screening tracks the AC worst loading with r = 0.965 (MAE 0.39 pp) at about 1/80 of the AC time, supporting DC ranking + AC verification for the repeated project studies; voltage and convergence problems still need AC.
* ABILENE 230: 200 MW of large load can connect on the existing network; with Add 150 Mvar shunt capacitor at ABILENE 2 0; Reconductor ABILENE 3 0 - ABILENE 1 3 (L323): Rate A x1.5 the tested limit is 300 MW.
* ROUND ROCK 230: 900 MW of large load can connect on the existing network; with Reconductor PFLUGERVILLE 1 - ROUND ROCK 3 1 (L1322): Rate A x1.5; Reconductor ROUND ROCK 3 1 - AUSTIN 1 1 (L1636): Rate A x1.5; Reconductor PFLUGERVILLE 1 - AUSTIN 2 1 (L1321): Rate A x1.5 the tested limit is 1,600 MW.
* DALLAS 500: 1,200 MW of large load can connect on the existing network; with Reconductor MANSFIELD 0 - GLEN ROSE 1 0 (L692): Rate A x1.5; Reconductor JEWETT 1 1 - FRANKLIN 1 (L2309): Rate A x1.5 the tested limit is 1,900 MW.
* The 400 MW solar + 200 MW BESS project produces 8 attributable violations on the existing network and 1 with Add parallel transformer alongside ODESSA 1 10 - ODESSA 1 0 (I34); Add parallel transformer alongside ODESSA 1 8 - ODESSA 1 0 (I32).

## 9. Scope and limitations

* Public synthetic test case; no ERCOT, utility or market data. Ratings: case Rate A, assumed Rate B.
* Steady state only (no dynamics, transient stability, or EMT); P0/P1 events only (no P2-P7 multi-element events).
* Dispatch by participation factors, not security-constrained economic dispatch; no unit commitment changes.
* Upgrade options are tested electrically; costs, routing and outage scheduling are out of scope.
* Short-circuit values are a Thevenin estimate with assumed machine reactances, not a full IEC 60909 calculation.

## Appendix A. Reproducibility

Run `python scripts/run_study.py` then `python scripts/make_report.py`. Study runtime 56.2 min on a laptop. Per-event results: `results/n1_results.csv`; violations: `results/n1_violations.csv`; large-load search curves: `results/large_load_curve_*.csv`; solar + BESS tables: `results/gen_round*_table.csv`; all headline values: `results/summary.json`.

