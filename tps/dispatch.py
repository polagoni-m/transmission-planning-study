"""Load scaling and generator redispatch.

Imbalances (load growth, a new large load, a generator outage, a new plant, generation lost
in an island) are shared by in-service, energised, dispatchable units (all units except wind,
solar and storage) in proportion to their Pmax, limited by each unit's headroom (Pmax - P up,
P - Pmin down), iterating when units hit a limit. Wind and solar output is a scenario input,
not redispatched. The slack unit takes part like any other unit and also absorbs the loss
change in the power flow, within a reserve kept free for that purpose: its schedule stays at or
below (1 - SLACK_RESERVE_FRAC) x Pmax, and balance_slack() moves the loss change it picks up
in a solved case back onto the other units, so the solved slack output stays within its limits.
When generation must fall and every dispatchable unit is at Pmin (light load, a new plant),
gas units are decommitted, smallest Pmax first, then coal units, so every online unit stays
within Pmin/Pmax (redispatch_commit). This stands in for governor/AGC response and economic
redispatch with a simple commitment rule.
"""
from __future__ import annotations

import numpy as np

from .grid import Grid

SLACK_RESERVE_FRAC = 0.10   # share of the slack unit's Pmax kept free for loss changes after a contingency
DECOMMIT_ORDER = ("ng", "coal")


def redispatch(g: Grid, delta_mw: float, live: np.ndarray | None = None, respect_pmin: bool = True,
               tol: float = 1e-6) -> float:
    """Add `delta_mw` of generation across dispatchable units. Returns MW not placed."""
    p = g.g_p.astype(float).copy()
    pmax = slack_pmax(g)
    pmin = g.g_pmin if respect_pmin else np.zeros_like(p)
    pmin = np.minimum(pmin, p)   # never force a unit up to Pmin
    ok = g.g_on & g.dispatchable
    if live is not None:
        ok &= live[g.g_bus]
    weight = np.where(ok, np.maximum(pmax, 0.0), 0.0)
    remaining = float(delta_mw)
    for _ in range(60):
        if abs(remaining) < tol:
            break
        room = (pmax - p) if remaining > 0 else (p - pmin)
        free = (weight > 0) & (room > tol)
        if not free.any():
            break
        w = weight * free
        share = remaining * w / w.sum()
        step = np.sign(remaining) * np.minimum(np.abs(share), room * free)
        p += step
        remaining -= step.sum()
    g.g_p = p
    return remaining


def slack_pmax(g: Grid) -> np.ndarray:
    """Pmax used for redispatch: units at the case slack bus keep SLACK_RESERVE_FRAC of Pmax free."""
    pmax = g.g_pmax.astype(float).copy()
    at = g.g_bus == g.ref
    pmax[at] = (1.0 - SLACK_RESERVE_FRAC) * pmax[at]
    return pmax


def redispatch_commit(g: Grid, delta_mw: float, live: np.ndarray | None = None) -> tuple[float, list[int]]:
    """Redispatch within Pmin/Pmax; when generation must fall below the sum of Pmin, decommit gas
    units (then coal units), smallest Pmax first, never the slack unit. Returns (unplaced MW,
    decommitted unit indices)."""
    rem = redispatch(g, delta_mw, live=live)
    off: list[int] = []
    while rem < -1e-6:
        cand = np.array([], int)
        for fuel in DECOMMIT_ORDER:
            cand = np.flatnonzero(g.g_on & (g.g_fuel == fuel) & (g.g_bus != g.ref) & (g.g_p > 0)
                                  & (live[g.g_bus] if live is not None else True))
            if len(cand):
                break
        if not len(cand):
            break
        k = int(cand[np.argmin(g.g_pmax[cand])])
        p = float(g.g_p[k])
        g.g_on[k] = False
        g.g_p[k] = 0.0
        off.append(k)
        rem = redispatch(g, rem + p, live=live)
    return rem, off


def balance_slack(g: Grid, V0=None, pin0=None, max_iter: int = 8, tol_mw: float = 0.5):
    """Solve, then move the MW the slack picked up (losses, unplaced imbalance) onto the other
    units and re-solve, until the solved slack output matches its schedule within `tol_mw`.
    The slack schedule is first brought within its redispatch limit. Returns the PFResult."""
    from .powerflow import solve_robust

    at = np.flatnonzero(g.g_on & (g.g_bus == g.ref))
    if len(at):
        cap = slack_pmax(g)[at]
        over = np.clip(g.g_p[at] - cap, 0, None)
        if over.sum() > 0:
            g.g_p[at] -= over
            redispatch(g, float(over.sum()))
    r = solve_robust(g, V0=V0, pin0=pin0)
    for _ in range(max_iter):
        if not r.converged:
            break
        s = np.flatnonzero(g.g_on & (g.g_bus == r.ref))
        d = float(r.pg[s].sum() - g.g_p[s].sum())
        if abs(d) < tol_mw:
            break
        redispatch(g, d)
        r = solve_robust(g, V0=r.V, pin0=r.pin)
    return r


def scale_load(g: Grid, factor: float) -> float:
    """Scale every load (P and Q) by `factor` and redispatch the change (decommitting units if
    load falls below the committed Pmin). Returns unplaced MW."""
    before = float(g.ld_p[g.ld_on].sum())
    g.ld_p = g.ld_p * factor
    g.ld_q = g.ld_q * factor
    after = float(g.ld_p[g.ld_on].sum())
    return redispatch_commit(g, after - before)[0]


def set_renewables(g: Grid, frac_of_pmax: float) -> float:
    """Set every in-service wind and solar unit to `frac_of_pmax` x Pmax and redispatch the change.
    Returns the MW change in wind/solar output."""
    ren = g.g_on & np.isin(g.g_fuel, ("wind", "solar"))
    before = float(g.g_p[ren].sum())
    g.g_p = np.where(ren, frac_of_pmax * g.g_pmax, g.g_p)
    add = float(g.g_p[ren].sum()) - before
    redispatch_commit(g, -add)
    return add


def units_outside_limits(g: Grid) -> int:
    """Online dispatchable units outside Pmin/Pmax (schedule)."""
    ok = g.g_on & g.dispatchable
    return int(((g.g_p[ok] < g.g_pmin[ok] - 1e-6) | (g.g_p[ok] > g.g_pmax[ok] + 1e-6)).sum())


def headroom(g: Grid) -> tuple[float, float]:
    ok = g.g_on & g.dispatchable
    return (float(np.clip(g.g_pmax[ok] - g.g_p[ok], 0, None).sum()),
            float(np.clip(g.g_p[ok] - g.g_pmin[ok], 0, None).sum()))
