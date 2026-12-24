"""Three-phase short-circuit level estimate at a bus.

Method (classical Thevenin, IEC 60909-style simplifications):
  * positive-sequence network of the energised system: branch series impedances with off-nominal
    taps; line charging, shunts and loads neglected;
  * every in-service synchronous unit (all fuels except wind, solar and storage) added as a shunt
    admittance 1 / (j x''d) with x''d = 0.20 pu on the unit's own MVA base (assumed; the case has
    no subtransient data);
  * Z_th = [Y^-1]_kk;  S''k = c * S_base / |Z_th|;  I''k = S''k / (sqrt(3) * V_n), with c = 1.10;
  * inverter-based resources (existing wind and solar units, and the project) are not voltage
    sources: each is a current source limited to 1.2 x its rated current (assumed), and its
    contribution at the faulted bus k is |I_j| * |Z_kj| / |Z_kk|, added arithmetically (upper
    bound). The inverter contribution is reported separately from the synchronous fault level.
Short-circuit ratio SCR = S''k (synchronous sources only) / project MW rating.
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from .grid import Grid
from .powerflow import slack_and_live

XDSS_PU = 0.20
C_MAX = 1.10
IBR_K = 1.2


def _zcol(g: Grid, bus: int, xdss_pu: float) -> tuple[np.ndarray, np.ndarray]:
    _, live = slack_and_live(g)
    on = g.br_on & live[g.br_f] & live[g.br_t]
    tap = np.where(g.br_tap == 0, 1.0, g.br_tap) * np.exp(1j * np.deg2rad(g.br_shift))
    ys = np.where(on, 1.0 / (g.br_r + 1j * g.br_x), 0.0)
    n, nl = g.nb, g.nl
    i = np.arange(nl)
    yff, yft, ytf, ytt = ys / (tap * np.conj(tap)), -ys / np.conj(tap), -ys / tap, ys
    y = sp.csr_matrix((np.r_[yff, yft, ytf, ytt], (np.r_[g.br_f, g.br_f, g.br_t, g.br_t],
                                                    np.r_[g.br_f, g.br_t, g.br_f, g.br_t])), shape=(n, n))
    sync = g.g_on & g.synchronous & live[g.g_bus]
    ygen = np.zeros(n, complex)
    np.add.at(ygen, g.g_bus[sync], 1.0 / (1j * xdss_pu * g.base_mva / g.g_mbase[sync]))
    idx = np.flatnonzero(live)
    Y = (y + sp.diags(ygen)).tocsc()[idx][:, idx]
    loc = {int(b): k for k, b in enumerate(idx)}
    e = np.zeros(len(idx), complex)
    e[loc[bus]] = 1.0
    z = np.zeros(n, complex)
    z[idx] = splu(Y.tocsc()).solve(e)
    return z, live


def fault_level(g: Grid, bus: int, project_mva: float = 0.0, xdss_pu: float = XDSS_PU) -> dict:
    """Synchronous fault level at `bus`, plus the inverter contribution of existing wind/solar and
    of a project of `project_mva` rated apparent power at the same bus."""
    z, live = _zcol(g, bus, xdss_pu)
    zkk = abs(z[bus])
    vn = float(g.kv[bus])
    ibase_ka = g.base_mva / (np.sqrt(3) * vn)
    s_sync = C_MAX * g.base_mva / zkk
    i_sync = s_sync / (np.sqrt(3) * vn)
    project = np.array([str(n).startswith("PROJECT") for n in g.g_name], bool)
    ibr = g.g_on & ~g.synchronous & live[g.g_bus] & ~project
    i_pu = IBR_K * g.g_mbase[ibr] / g.base_mva                       # pu current at 1 pu voltage
    i_exist = float(np.sum(i_pu * np.abs(z[g.g_bus[ibr]]) / zkk)) * ibase_ka
    i_proj = IBR_K * project_mva / g.base_mva * ibase_ka
    return {"bus": int(bus), "kv": vn, "zth_pu": zkk, "sk_mva_sync": s_sync, "ik_ka_sync": i_sync,
            "ik_ka_ibr_existing": i_exist, "ik_ka_project": i_proj,
            "ik_ka_total": i_sync + i_exist + i_proj}
