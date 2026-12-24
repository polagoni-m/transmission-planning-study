"""Mutable network model held as numpy arrays (0-based internal bus indices).

One row per element: loads, shunts, generators and branches. Study code changes these arrays
(outages, redispatch, new loads, new plants, upgrades) and solves with tps.powerflow.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np

RENEWABLE_FUELS = ("wind", "solar")
INVERTER_FUELS = ("wind", "solar", "storage", "ibr")


@dataclass
class Grid:
    name: str
    base_mva: float = 100.0
    ref: int = 0
    # buses
    bus_id: np.ndarray = field(default=None)
    kv: np.ndarray = field(default=None)
    bus_name: np.ndarray = field(default=None)
    vm_pub: np.ndarray = field(default=None)
    va_pub: np.ndarray = field(default=None)
    # loads (MW, Mvar)
    ld_bus: np.ndarray = field(default=None)
    ld_p: np.ndarray = field(default=None)
    ld_q: np.ndarray = field(default=None)
    ld_on: np.ndarray = field(default=None)
    ld_name: np.ndarray = field(default=None)
    # shunts: sh_mvar > 0 capacitive, < 0 reactive (Mvar at 1 pu); sh_mw conductance (MW at 1 pu)
    sh_bus: np.ndarray = field(default=None)
    sh_mvar: np.ndarray = field(default=None)
    sh_mw: np.ndarray = field(default=None)
    sh_on: np.ndarray = field(default=None)
    sh_auto: np.ndarray = field(default=None)    # automatically voltage-switched bank
    sh_vlow: np.ndarray = field(default=None)    # switch a capacitor in below this voltage
    sh_vhigh: np.ndarray = field(default=None)   # switch a capacitor out above this voltage
    sh_name: np.ndarray = field(default=None)
    # generators
    g_bus: np.ndarray = field(default=None)
    g_p: np.ndarray = field(default=None)
    g_q: np.ndarray = field(default=None)
    g_qmax: np.ndarray = field(default=None)
    g_qmin: np.ndarray = field(default=None)
    g_vset: np.ndarray = field(default=None)
    g_mbase: np.ndarray = field(default=None)
    g_on: np.ndarray = field(default=None)
    g_pmax: np.ndarray = field(default=None)
    g_pmin: np.ndarray = field(default=None)
    g_fuel: np.ndarray = field(default=None)
    g_name: np.ndarray = field(default=None)
    # branches (MATPOWER pi model; tap 0 = line)
    br_f: np.ndarray = field(default=None)
    br_t: np.ndarray = field(default=None)
    br_r: np.ndarray = field(default=None)
    br_x: np.ndarray = field(default=None)
    br_b: np.ndarray = field(default=None)
    br_rate_a: np.ndarray = field(default=None)
    br_rate_b: np.ndarray = field(default=None)
    br_tap: np.ndarray = field(default=None)
    br_shift: np.ndarray = field(default=None)
    br_on: np.ndarray = field(default=None)
    br_kind: np.ndarray = field(default=None)
    br_id: np.ndarray = field(default=None)
    br_name: np.ndarray = field(default=None)

    # ---------- sizes ----------
    @property
    def nb(self) -> int:
        return len(self.bus_id)

    @property
    def nl(self) -> int:
        return len(self.br_f)

    @property
    def ng(self) -> int:
        return len(self.g_bus)

    def copy(self) -> "Grid":
        return copy.deepcopy(self)

    def validate(self) -> None:
        for prefix, n in (("ld_", len(self.ld_bus)), ("sh_", len(self.sh_bus)), ("g_", len(self.g_bus)),
                          ("br_", len(self.br_f))):
            for k, v in self.__dict__.items():
                if k.startswith(prefix) and isinstance(v, np.ndarray) and len(v) != n:
                    raise ValueError(f"{k} has {len(v)} rows, expected {n}")

    # ---------- element helpers ----------
    @property
    def dispatchable(self) -> np.ndarray:
        """Units that take part in redispatch: everything except wind, solar and storage/IBR projects."""
        return ~np.isin(self.g_fuel, INVERTER_FUELS)

    @property
    def synchronous(self) -> np.ndarray:
        return ~np.isin(self.g_fuel, INVERTER_FUELS)

    def bus_load(self) -> tuple[np.ndarray, np.ndarray]:
        on = self.ld_on
        p = np.bincount(self.ld_bus[on], self.ld_p[on], self.nb)
        q = np.bincount(self.ld_bus[on], self.ld_q[on], self.nb)
        return p, q

    def _append(self, prefix: str, values: dict) -> int:
        n = len(getattr(self, prefix + ("bus" if prefix != "br_" else "f")))
        for k in list(self.__dict__):
            if k.startswith(prefix) and isinstance(getattr(self, k), np.ndarray):
                arr = getattr(self, k)
                if k[len(prefix):] not in values:
                    raise KeyError(f"missing value for {k}")
                v = np.array([values[k[len(prefix):]]], dtype=arr.dtype)
                setattr(self, k, np.concatenate([arr, v]))
        return n

    def add_load(self, bus: int, p: float, q: float, name: str) -> int:
        return self._append("ld_", dict(bus=bus, p=p, q=q, on=True, name=name))

    def add_shunt(self, bus: int, mvar: float, name: str, auto: bool = False, vlow: float = np.nan,
                  vhigh: float = np.nan, on: bool = True) -> int:
        return self._append("sh_", dict(bus=bus, mvar=mvar, mw=0.0, on=on, auto=auto, vlow=vlow, vhigh=vhigh,
                                        name=name))

    def add_gen(self, bus: int, p: float, qmax: float, qmin: float, vset: float, mbase: float, pmax: float,
                pmin: float, fuel: str, name: str) -> int:
        return self._append("g_", dict(bus=bus, p=p, q=0.0, qmax=qmax, qmin=qmin, vset=vset, mbase=mbase, on=True,
                                       pmax=pmax, pmin=pmin, fuel=fuel, name=name))

    def add_parallel_branch(self, k: int, suffix: str = "new") -> int:
        vals = {key[3:]: getattr(self, key)[k] for key in self.__dict__ if key.startswith("br_")
                and isinstance(getattr(self, key), np.ndarray)}
        vals["on"] = True
        vals["id"] = f"{self.br_id[k]}-{suffix}"
        vals["name"] = f"{self.br_name[k]} ({suffix})"
        return self._append("br_", vals)

    def bus_pos(self, bus_id: int) -> int:
        """Internal index of the bus with case (MATPOWER) number `bus_id`."""
        hit = np.flatnonzero(self.bus_id == int(bus_id))
        if not len(hit):
            raise KeyError(bus_id)
        return int(hit[0])

    def branch_index(self, br_id: str) -> int:
        hit = np.flatnonzero(self.br_id == br_id)
        if not len(hit):
            raise KeyError(br_id)
        return int(hit[0])
