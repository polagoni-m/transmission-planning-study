"""ERCOT-style steady-state transmission planning study on a public synthetic Texas grid.

Modules
-------
case          fetch and parse test cases (MATPOWER format) into a Grid
grid          array-based network model (loads, shunts, units, branches)
powerflow     AC Newton-Raphson with reactive limits (PV/PQ switching and release)
network       loadings, limit checks, totals, topology helpers
dispatch      load scaling and participation-factor redispatch
criteria      study criteria (TPL-001-style categories, ERCOT PG 4.1.1.4 voltages, assumed ratings)
contingency   AC N-1 engine (branch, unit and shunt outages, islanding, non-convergence)
dcscreen      PTDF / LODF linear screening and DC-vs-AC agreement statistics
large_load    large-load (data-center) interconnection: max load per POI, upgrades
interconnect  solar + BESS interconnection impact study
shortcircuit  three-phase fault level estimate at a POI (Thevenin / IEC 60909 c-factor)
"""

__version__ = "2.0.0"
