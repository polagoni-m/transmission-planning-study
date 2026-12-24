"""AC power flow (polar Newton-Raphson) with generator reactive limits and switched shunts.

* Ybus from the MATPOWER pi model (series impedance, line charging, off-nominal tap, phase shift).
* Energised buses are the largest connected component; other buses are de-energised (their
  loads and units are lost) and reported as such. If the slack unit is out of service or
  outside that component, the largest synchronous unit in it becomes the slack.
* Every in-service unit at a bus regulates that bus jointly: the bus voltage setpoint is the
  units' setpoint and the bus Q limits are the sums of the units' Qmax / Qmin.
* Reactive limits use an outer loop with a per-bus state: free (PV), pinned at Qmax or pinned at
  Qmin (PQ). A pinned bus is released back to PV when its limit is no longer binding
  (pinned at Qmax with V above setpoint, or at Qmin with V below setpoint). If a state repeats
  (cycling), only the single worst bus changes per outer iteration.
* Automatically switched shunt banks (Grid.sh_auto) switch in below vlow and out above vhigh,
  one step per outer iteration.
* The slack unit absorbs the active-power balance (losses); redispatch is done by the caller.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu

from .grid import Grid

V_TOL = 1e-4      # pu, release test (|V - Vset|)
Q_TOL = 1e-3      # MVA, limit test
MAX_FLIPS = 4     # single-bus mode: a bus switched this often stays at its limit


@dataclass
class PFResult:
    converged: bool
    V: np.ndarray            # complex bus voltage, 0 on de-energised buses
    live: np.ndarray         # energised buses
    ref: int
    pin: np.ndarray          # +1 at Qmax, -1 at Qmin, 0 free (per bus)
    sf: np.ndarray           # complex MVA at the from end
    st: np.ndarray           # complex MVA at the to end
    pg: np.ndarray           # MW per unit (slack updated)
    qg: np.ndarray           # Mvar per unit
    sh_on: np.ndarray        # shunt status after automatic switching
    iterations: int = 0
    outer: int = 0
    note: str = ""

    @property
    def vm(self) -> np.ndarray:
        return np.abs(self.V)

    @property
    def smax(self) -> np.ndarray:
        return np.maximum(np.abs(self.sf), np.abs(self.st))

    def losses_mw(self) -> float:
        return float((self.sf + self.st).real.sum())


def branch_admittances(g: Grid):
    on = g.br_on.astype(float)
    tap = np.where(g.br_tap == 0, 1.0, g.br_tap) * np.exp(1j * np.deg2rad(g.br_shift))
    ys = on / (g.br_r + 1j * g.br_x)
    bc = on * g.br_b
    ytt = ys + 1j * bc / 2
    yff = ytt / (tap * np.conj(tap))
    yft = -ys / np.conj(tap)
    ytf = -ys / tap
    return yff, yft, ytf, ytt


def make_ybus(g: Grid, sh_on: np.ndarray | None = None):
    n, nl = g.nb, g.nl
    yff, yft, ytf, ytt = branch_admittances(g)
    i = np.arange(nl)
    yf = sp.csr_matrix((np.r_[yff, yft], (np.r_[i, i], np.r_[g.br_f, g.br_t])), shape=(nl, n))
    yt = sp.csr_matrix((np.r_[ytf, ytt], (np.r_[i, i], np.r_[g.br_f, g.br_t])), shape=(nl, n))
    cf = sp.csr_matrix((np.ones(nl), (i, g.br_f)), shape=(nl, n))
    ct = sp.csr_matrix((np.ones(nl), (i, g.br_t)), shape=(nl, n))
    ybr = (cf.T @ yf + ct.T @ yt).tocsr()
    return ybr, yf, yt, shunt_diag(g, sh_on)


def shunt_diag(g: Grid, sh_on: np.ndarray | None = None) -> np.ndarray:
    on = g.sh_on if sh_on is None else sh_on
    if not on.any():
        return np.zeros(g.nb, complex)
    gs = np.bincount(g.sh_bus[on], g.sh_mw[on], g.nb)
    bs = np.bincount(g.sh_bus[on], g.sh_mvar[on], g.nb)
    return (gs + 1j * bs) / g.base_mva


def _components(g: Grid) -> np.ndarray:
    on = g.br_on
    a = sp.csr_matrix((np.ones(int(on.sum())), (g.br_f[on], g.br_t[on])), shape=(g.nb, g.nb))
    return connected_components(a, directed=False)[1]


def slack_and_live(g: Grid) -> tuple[int, np.ndarray]:
    """Slack bus and energised buses.

    The energised network is the connected component with the most buses. Its slack is the case
    slack bus while that bus is in it and has an in-service unit; otherwise the bus of the largest
    in-service synchronous unit in it (for example when the slack unit itself is tripped)."""
    lab = _components(g)
    main = np.bincount(lab).argmax()
    live = lab == main
    if live[g.ref] and np.any(g.g_on & (g.g_bus == g.ref)):
        return g.ref, live
    cand = np.flatnonzero(g.g_on & g.synchronous & live[g.g_bus])
    if not len(cand):
        cand = np.flatnonzero(g.g_on & live[g.g_bus])
    return int(g.g_bus[cand[np.argmax(g.g_pmax[cand])]]), live


def _newton(Y, S, V, pv, pq, tol, max_it):
    pvpq = np.r_[pv, pq]
    npvpq = len(pvpq)

    def mis(V):
        m = V * np.conj(Y @ V) - S
        return np.r_[m[pvpq].real, m[pq].imag]

    f = mis(V)
    for it in range(max_it + 1):
        if np.max(np.abs(f), initial=0.0) < tol:
            return V, True, it
        if it == max_it:
            break
        ib = Y @ V
        dv = sp.diags(V)
        di = sp.diags(ib)
        vn = sp.diags(V / np.abs(V))
        ds_dvm = (dv @ np.conj(Y @ vn) + np.conj(di) @ vn).tocsr()
        ds_dva = (1j * dv @ np.conj(di - Y @ dv)).tocsr()
        a = ds_dva[pvpq]
        b = ds_dvm[pvpq]
        c = ds_dva[pq]
        d = ds_dvm[pq]
        J = sp.bmat([[a[:, pvpq].real, b[:, pq].real], [c[:, pvpq].imag, d[:, pq].imag]], format="csc")
        try:
            dx = -splu(J).solve(f)
        except RuntimeError:
            return V, False, it
        if not np.all(np.isfinite(dx)):
            return V, False, it
        n0 = np.linalg.norm(f)
        step = 1.0
        for _ in range(10):
            va = np.angle(V)
            vm = np.abs(V)
            va[pvpq] += step * dx[:npvpq]
            vm[pq] += step * dx[npvpq:]
            if vm.min() > 0.05:
                vnew = vm * np.exp(1j * va)
                fn = mis(vnew)
                if np.linalg.norm(fn) < n0 * (1 - 1e-4 * step) or step < 0.01:
                    break
            step /= 2
        else:
            return V, False, it
        V, f = vnew, fn
    return V, False, max_it


def solve(g: Grid, V0: np.ndarray | None = None, pin0: np.ndarray | None = None, qlim: bool = True,
          tol_mva: float = 1e-6, max_it: int = 30, max_outer: int = 200) -> PFResult:
    n = g.nb
    ref, live = slack_and_live(g)
    ybr, yf, yt, ysh0 = make_ybus(g)
    sh_on = g.sh_on.copy()
    act = g.g_on & live[g.g_bus]
    qmx = np.bincount(g.g_bus[act], g.g_qmax[act], n)
    qmn = np.bincount(g.g_bus[act], g.g_qmin[act], n)
    isg = np.zeros(n, bool)
    isg[g.g_bus[act]] = True
    vset = np.ones(n)
    first = act.nonzero()[0][::-1]           # first listed unit at a bus wins
    vset[g.g_bus[first]] = g.g_vset[first]
    ld_p, ld_q = g.bus_load()
    p_inj = np.bincount(g.g_bus[act], g.g_p[act], n) - ld_p
    q_fix = -ld_q
    p_inj[~live] = 0.0
    q_fix[~live] = 0.0
    regulated = isg.copy()
    regulated[ref] = False
    if V0 is not None and np.all(np.abs(V0[live]) > 0.3):
        V = np.where(live, V0, 0.0).astype(complex)
        V = V * np.exp(-1j * np.angle(V[ref]))
    else:
        V = np.where(live, 1.0 + 0j, 0.0)
    pin = np.zeros(n, int) if pin0 is None else np.where(regulated, pin0, 0)
    vm = np.abs(V)
    vm[regulated & (pin == 0)] = vset[regulated & (pin == 0)]
    vm[ref] = vset[ref]
    V = vm * np.exp(1j * np.angle(V))
    lidx = np.flatnonzero(live)
    hist: set[bytes] = set()
    single = False
    prev = None
    flips = np.zeros(n, int)
    locked = 0
    total_it = 0
    sh_auto = g.sh_auto & live[g.sh_bus]
    for outer in range(max_outer):
        Y = (ybr + sp.diags(shunt_diag(g, sh_on))).tocsr()
        pv_mask = regulated & (pin == 0) & live
        pq_mask = live & ~pv_mask
        pq_mask[ref] = False
        q = q_fix + np.where(pin > 0, qmx, 0.0) + np.where(pin < 0, qmn, 0.0)
        S = (p_inj + 1j * q) / g.base_mva
        vm = np.abs(V)
        vm[pv_mask] = vset[pv_mask]
        V = np.where(live, vm * np.exp(1j * np.angle(V)), 0.0)
        # solve on the energised sub-network
        Yl = Y[lidx][:, lidx]
        loc = -np.ones(n, int)
        loc[lidx] = np.arange(len(lidx))
        Vl, ok, it = _newton(Yl.tocsr(), S[lidx], V[lidx], loc[np.flatnonzero(pv_mask)],
                             loc[np.flatnonzero(pq_mask)], tol_mva / g.base_mva, max_it)
        total_it += it
        V = np.zeros(n, complex)
        V[lidx] = Vl
        if not ok:
            if prev is not None and not prev[-1]:
                # the last batch of limit changes broke Newton: go back and change one bus at a time
                pin, V, cand = prev[0].copy(), prev[1].copy(), prev[2]
                single = True
                j = int(np.argmax(cand[3]))
                _apply_pin(pin, cand, j)
                prev = (prev[0], prev[1], cand, True)
                continue
            return _result(g, False, V, live, ref, pin, sh_on, total_it, outer, "newton did not converge",
                           yf, yt, act, q_fix)
        q_bus = (V * np.conj(Y @ V)).imag * g.base_mva - q_fix
        changed = False
        if qlim:
            up = pv_mask & (q_bus > qmx + Q_TOL)
            dn = pv_mask & (q_bus < qmn - Q_TOL)
            vmag = np.abs(V)
            rel = ((pin > 0) & (vmag > vset + V_TOL)) | ((pin < 0) & (vmag < vset - V_TOL))
            if (up | dn | rel).any():
                key = pin.tobytes()
                if key in hist:
                    single = True
                hist.add(key)
                score = np.where(up, q_bus - qmx, 0) + np.where(dn, qmn - q_bus, 0) \
                    + np.where(rel, 1e3 * np.abs(vmag - vset), 0)
                if single:
                    # a bus that keeps switching back and forth is left at its limit
                    score = np.where(flips >= MAX_FLIPS, 0.0, score)
                if score.max() > 0:
                    cand = (up, dn, rel, score)
                    prev = (pin.copy(), V.copy(), cand, single)
                    j = int(np.argmax(score)) if single else None
                    _apply_pin(pin, cand, j)
                    if j is not None:
                        flips[j] += 1
                    changed = True
                else:
                    locked = int((flips >= MAX_FLIPS).sum())
        if not changed and sh_auto.any():
            vb = np.abs(V[g.sh_bus])
            cap = g.sh_mvar > 0
            sw_in = sh_auto & ~sh_on & ((cap & (vb < g.sh_vlow)) | (~cap & (vb > g.sh_vhigh)))
            sw_out = sh_auto & sh_on & ((cap & (vb > g.sh_vhigh)) | (~cap & (vb < g.sh_vlow)))
            if (sw_in | sw_out).any():
                # one bank per outer iteration: the one furthest outside its band
                dev = np.where(sw_in | sw_out, np.maximum(vb - g.sh_vhigh, g.sh_vlow - vb), -np.inf)
                j = int(np.argmax(dev))
                sh_on[j] = not sh_on[j]
                changed = True
        if not changed:
            note = f"{locked} bus(es) held at a reactive limit after repeated switching" if locked else ""
            return _result(g, True, V, live, ref, pin, sh_on, total_it, outer, note, yf, yt, act, q_fix, Y)
    return _result(g, False, V, live, ref, pin, sh_on, total_it, max_outer, "outer loop limit", yf, yt, act,
                   q_fix)


def _apply_pin(pin: np.ndarray, cand, j: int | None) -> None:
    up, dn, rel, _ = cand
    if j is not None:
        m = np.zeros(len(pin), bool)
        m[j] = True
        up, dn, rel = up & m, dn & m, rel & m
    pin[rel] = 0
    pin[up] = 1
    pin[dn] = -1


def _result(g, ok, V, live, ref, pin, sh_on, it, outer, note, yf, yt, act, q_fix, Y=None) -> PFResult:
    base = g.base_mva
    sf = V[g.br_f] * np.conj(yf @ V) * base
    st = V[g.br_t] * np.conj(yt @ V) * base
    pg = np.where(act, g.g_p, 0.0)
    qg = np.zeros(g.ng)
    if ok and Y is not None:
        s_bus = V * np.conj(Y @ V) * base
        ld_p, ld_q = g.bus_load()
        # slack active power: bus injection + load, minus the other units at the slack bus
        at_ref = np.flatnonzero(act & (g.g_bus == ref))
        p_ref = s_bus[ref].real + ld_p[ref]
        others = pg[at_ref].sum() - pg[at_ref[0]]
        pg[at_ref[0]] = p_ref - others
        # reactive output shared by units at a bus in proportion to their Q range
        q_need = s_bus.imag - q_fix
        rng = np.where(act, np.maximum(g.g_qmax - g.g_qmin, 1e-6), 0.0)
        tot = np.bincount(g.g_bus, rng, g.nb)
        qg = np.where(act, q_need[g.g_bus] * rng / np.where(tot[g.g_bus] > 0, tot[g.g_bus], 1.0), 0.0)
    return PFResult(ok, V, live, ref, pin.copy(), sf, st, pg, qg, sh_on, it, outer, note)


def dc_angles(g: Grid, ref: int, live: np.ndarray) -> np.ndarray:
    """DC power-flow angles (rad), used as a fallback starting point."""
    on = g.br_on & live[g.br_f] & live[g.br_t]
    b = np.where(on, 1.0 / (g.br_x * np.where(g.br_tap == 0, 1.0, g.br_tap)), 0.0)
    n = g.nb
    i = np.arange(g.nl)
    cft = sp.csr_matrix((np.r_[np.ones(g.nl), -np.ones(g.nl)], (np.r_[i, i], np.r_[g.br_f, g.br_t])), shape=(g.nl, n))
    B = (cft.T @ sp.diags(b) @ cft).tocsc()
    ld_p, _ = g.bus_load()
    act = g.g_on & live[g.g_bus]
    p = (np.bincount(g.g_bus[act], g.g_p[act], n) - ld_p) / g.base_mva
    idx = np.flatnonzero(live & (np.arange(n) != ref))
    th = np.zeros(n)
    th[idx] = splu(B[idx][:, idx].tocsc()).solve(p[idx])
    return th


def solve_robust(g: Grid, V0: np.ndarray | None = None, pin0: np.ndarray | None = None, **kw) -> PFResult:
    """Warm start (if given), then a DC-angle start with flat magnitudes, then a flat start."""
    tries = []
    if V0 is not None:
        tries.append((V0, pin0))
    ref, live = slack_and_live(g)
    try:
        tries.append((np.where(live, np.exp(1j * dc_angles(g, ref, live)), 0.0), None))
    except Exception:  # singular DC matrix
        pass
    tries.append((None, None))
    res = None
    for v, p in tries:
        res = solve(g, V0=v, pin0=p, **kw)
        if res.converged:
            if res.note == "" and v is not V0 and V0 is not None:
                res.note = "converged from fallback start"
            return res
    return res
