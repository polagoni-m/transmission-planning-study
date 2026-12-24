"""Three-phase short-circuit level estimate at a bus.

Method (classical Thevenin, IEC 60909-style voltage factor):
  * network admittance matrix from the solved case (lines, transformers, shunts);
  * every in-service synchronous unit (and the slack unit) added as a shunt admittance
    1 / (j * x''d) with x''d = 0.20 pu on the unit MVA base (assumed; the case has no
    subtransient data); loads are neglected, as IEC 60909 does;
  * Z_th = [Y^-1]_kk, I''k3 = c * V_n / (sqrt(3) * |Z_th|) with c = 1.10 (max fault level);
  * an inverter-based plant is modelled as a current source limited to k = 1.2 x its
    rated current (assumed), added arithmetically (upper bound).
Short-circuit ratio SCR = S''k (without the plant) / plant MW rating.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import splu

XDSS_PU = 0.20
C_MAX = 1.10
IBR_K = 1.2


def thevenin_impedance_pu(net, bus: int, xdss_pu: float = XDSS_PU) -> float:
    """|Z_th| at `bus` in pu on the system base. `net` must be solved."""
    ppc = net._ppc
    ybus = ppc["internal"]["Ybus"]
    base = ppc["baseMVA"]
    lookup = net._pd2ppc_lookups["bus"]
    n = ybus.shape[0]
    y_add = np.zeros(n, dtype=complex)
    g = net.gen[net.gen.in_service & ~net.gen.name.astype(str).str.startswith("PROJECT")]  # IBR handled separately
    if len(g):
        sn = np.where(g.sn_mva.fillna(0) > 0, g.sn_mva.fillna(0), np.maximum(g.max_p_mw, 1.0) / 0.9)
        np.add.at(y_add, lookup[g.bus.to_numpy(int)], 1.0 / (1j * xdss_pu * base / sn))
    for _, e in net.ext_grid[net.ext_grid.in_service].iterrows():
        pmax = float(e.get("max_p_mw", np.nan))
        sn_e = pmax / 0.9 if np.isfinite(pmax) and pmax > 0 else 1000.0
        y_add[lookup[int(e.bus)]] += 1.0 / (1j * xdss_pu * base / sn_e)
    Y = csc_matrix(ybus + diags(y_add))
    k = int(lookup[bus])
    e = np.zeros(n, dtype=complex)
    e[k] = 1.0
    z = splu(Y).solve(e)
    return float(abs(z[k]))


def fault_level(net, bus: int, ibr_mva: float = 0.0, xdss_pu: float = XDSS_PU) -> dict:
    vn = float(net.bus.vn_kv.at[bus])
    base = net._ppc["baseMVA"]
    zth = thevenin_impedance_pu(net, bus, xdss_pu)
    s_grid = C_MAX * base / zth                      # MVA
    i_grid = s_grid / (np.sqrt(3) * vn)              # kA
    i_ibr = IBR_K * ibr_mva / (np.sqrt(3) * vn) if ibr_mva else 0.0
    return {"bus": int(bus), "kv": vn, "zth_pu": zth, "sk_mva_grid": s_grid, "ik_ka_grid": i_grid,
            "ik_ka_ibr": i_ibr, "ik_ka_total": i_grid + i_ibr}
