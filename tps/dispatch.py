"""Load scaling and generator redispatch.

Imbalances (load growth, a new large load, a generator outage, a new plant) are shared by
in-service dispatchable units in proportion to their Pmax, limited by each unit's
headroom (Pmax - P up, P - Pmin down), iterating when units hit a limit. The slack unit
(ext_grid) only absorbs the residual and loss changes. This stands in for governor/AGC
response and economic redispatch; unit commitment is not modelled.
"""
from __future__ import annotations

import numpy as np


def redispatch(net, delta_mw: float, respect_pmin: bool = True, tol: float = 1e-6) -> float:
    """Add `delta_mw` of generation across dispatchable units. Returns MW not placed."""
    g = net.gen
    on = g.in_service.to_numpy(bool)
    p = g.p_mw.to_numpy(float).copy()
    pmax = g.max_p_mw.to_numpy(float)
    pmin = g.min_p_mw.to_numpy(float) if respect_pmin else np.zeros_like(p)
    pmin = np.minimum(pmin, p)  # never force a unit up to Pmin
    weight = np.where(on, np.maximum(pmax, 0.0), 0.0)
    remaining = float(delta_mw)
    for _ in range(50):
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
    net.gen["p_mw"] = p
    return remaining


def scale_load(net, factor: float, respect_pmin: bool = True) -> float:
    """Scale every load (P and Q) by `factor` and redispatch the change. Returns unplaced MW."""
    before = float(net.load.loc[net.load.in_service, "p_mw"].sum())
    net.load["p_mw"] *= factor
    net.load["q_mvar"] *= factor
    after = float(net.load.loc[net.load.in_service, "p_mw"].sum())
    return redispatch(net, after - before, respect_pmin=respect_pmin)


def headroom(net) -> tuple[float, float]:
    g = net.gen[net.gen.in_service]
    return float((g.max_p_mw - g.p_mw).clip(lower=0).sum()), float((g.p_mw - g.min_p_mw).clip(lower=0).sum())
