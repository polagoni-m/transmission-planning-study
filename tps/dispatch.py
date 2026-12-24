"""Load scaling and generator redispatch.

Imbalances (load growth, a new large load, a generator outage, a new plant, generation lost
in an island) are shared by in-service, energised, dispatchable units (all units except wind,
solar and storage) in proportion to their Pmax, limited by each unit's headroom (Pmax - P up,
P - Pmin down), iterating when units hit a limit. Wind and solar output is a scenario input,
not redispatched. The slack unit takes part like any other unit and also absorbs the loss
change in the power flow. This stands in for governor/AGC response and economic redispatch;
unit commitment is not modelled.
"""
from __future__ import annotations

import numpy as np

from .grid import Grid


def redispatch(g: Grid, delta_mw: float, live: np.ndarray | None = None, respect_pmin: bool = True,
               tol: float = 1e-6) -> float:
    """Add `delta_mw` of generation across dispatchable units. Returns MW not placed."""
    p = g.g_p.astype(float).copy()
    pmax = g.g_pmax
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


def scale_load(g: Grid, factor: float, respect_pmin: bool = True) -> float:
    """Scale every load (P and Q) by `factor` and redispatch the change. Returns unplaced MW."""
    before = float(g.ld_p[g.ld_on].sum())
    g.ld_p = g.ld_p * factor
    g.ld_q = g.ld_q * factor
    after = float(g.ld_p[g.ld_on].sum())
    return redispatch(g, after - before, respect_pmin=respect_pmin)


def set_renewables(g: Grid, frac_of_pmax: float, respect_pmin: bool = False) -> float:
    """Set every in-service wind and solar unit to `frac_of_pmax` x Pmax and redispatch the change.
    Returns the MW change in wind/solar output."""
    ren = g.g_on & np.isin(g.g_fuel, ("wind", "solar"))
    before = float(g.g_p[ren].sum())
    g.g_p = np.where(ren, frac_of_pmax * g.g_pmax, g.g_p)
    add = float(g.g_p[ren].sum()) - before
    redispatch(g, -add, respect_pmin=respect_pmin)
    return add


def headroom(g: Grid) -> tuple[float, float]:
    ok = g.g_on & g.dispatchable
    return (float(np.clip(g.g_pmax[ok] - g.g_p[ok], 0, None).sum()),
            float(np.clip(g.g_p[ok] - g.g_pmin[ok], 0, None).sum()))
