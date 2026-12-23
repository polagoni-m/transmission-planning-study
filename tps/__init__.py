"""ERCOT-style steady-state transmission planning study on a public synthetic Texas grid.

Modules
-------
case          fetch / load test cases and attach branch ratings
network       branch table, loadings, voltage checks, element switching
dispatch      load scaling and participation-factor redispatch
criteria      study criteria (TPL-001-style categories, assumed limits)
contingency   AC N-1 engine (branch + generator outages, islanding, non-convergence)
dcscreen      PTDF / LODF linear screening and DC-vs-AC agreement statistics
large_load    large-load (data-center) interconnection: max load per POI, upgrades
interconnect  solar + BESS interconnection impact study
shortcircuit  three-phase fault level estimate at a POI (Thevenin / IEC 60909 c-factor)
"""

__version__ = "1.0.0"
