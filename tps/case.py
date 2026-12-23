"""Test-case acquisition and loading.

The study system is ACTIVSg2000, a 2000-bus *synthetic* grid on the footprint of Texas from
the Texas A&M Electric Grid Test Case Repository (Birchfield et al., IEEE Trans. Power Syst.
32(4), 2017). It is distributed with MATPOWER under CC BY 4.0. It does not represent the
actual ERCOT grid. The file is not committed: it is downloaded from a pinned MATPOWER
release tag and verified against a SHA-256 checksum.
"""
from __future__ import annotations

import hashlib
import os
import urllib.request
import warnings
from pathlib import Path

import numpy as np
import pandapower as pp

CASE_NAME = "ACTIVSg2000"
CASE_URL = "https://raw.githubusercontent.com/MATPOWER/matpower/8.0/data/case_ACTIVSg2000.m"
CASE_SHA256 = "8d00618de8fd10bf35a599f59d2deebfecd0d86e28fcff73219ad7c4ebab860b"
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = REPO_ROOT / "data" / "cache"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_case(cache_dir: Path | None = None) -> Path:
    """Download the pinned case file once and verify its checksum."""
    cache_dir = Path(cache_dir or os.environ.get("TPS_CACHE", DEFAULT_CACHE))
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / "case_ACTIVSg2000.m"
    if not path.exists():
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(CASE_URL, tmp)
        tmp.replace(path)
    digest = _sha256(path)
    if digest != CASE_SHA256:
        raise RuntimeError(f"checksum mismatch for {path.name}: {digest}")
    return path


def attach_ratings(net, rate_a_by_ppc_row: np.ndarray | None = None) -> None:
    """Store Rate A (MVA) on every branch element as column ``rate_a_mva``.

    With a MATPOWER source, the branch RATE_A column is mapped through pandapower's
    converter lookup. Otherwise lines use max_i_ka * sqrt(3) * kV and transformers sn_mva.
    """
    vn = net.bus.vn_kv
    net.line["rate_a_mva"] = (net.line.max_i_ka * np.sqrt(3) * vn.loc[net.line.from_bus].values
                              * net.line.parallel).astype(float)
    if len(net.trafo):
        net.trafo["rate_a_mva"] = net.trafo.sn_mva.astype(float) * net.trafo.parallel
    if len(net.impedance):
        net.impedance["rate_a_mva"] = net.impedance.sn_mva.astype(float)
    if rate_a_by_ppc_row is not None:
        lk = net._from_ppc_lookups["branch"]
        for etype in ("line", "trafo", "impedance"):
            rows = lk.index[lk.element_type == etype]
            if len(rows):
                elems = lk.loc[rows, "element"].astype(int).values
                net[etype].loc[elems, "rate_a_mva"] = rate_a_by_ppc_row[rows]


def load_activsg2000(cache_dir: Path | None = None):
    """Return the ACTIVSg2000 pandapower net with ratings and metadata attached."""
    from matpowercaseframes import CaseFrames
    from pandapower.converter.matpower import from_mpc

    path = fetch_case(cache_dir)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        net = from_mpc(str(path), f_hz=60)
        cf = CaseFrames(str(path))
    rate_a = cf.branch["RATE_A"].to_numpy(dtype=float)
    attach_ratings(net, rate_a)
    # published solved voltages, kept for validation
    net.bus["mpc_vm_pu"] = cf.bus["VM"].to_numpy(dtype=float)
    net.bus["mpc_va_degree"] = cf.bus["VA"].to_numpy(dtype=float)
    net.bus["base_name"] = net.bus.name.astype(str)
    net["case_name"] = CASE_NAME
    return net


def load_builtin(name: str):
    """Small pandapower built-in cases used for hand-checkable tests (case9, case14, ...)."""
    import pandapower.networks as pn

    net = getattr(pn, name)()
    attach_ratings(net)
    net["case_name"] = name
    return net


def solve(net, **kw) -> None:
    """AC Newton-Raphson power flow with study defaults."""
    opts = dict(algorithm="nr", calculate_voltage_angles=True, numba=True, max_iteration=30, enforce_q_lims=True,
                tolerance_mva=1e-6)
    opts.update(kw)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp.runpp(net, **opts)


def solve_robust(net, **kw) -> None:
    """Warm start from existing results when available, then DC, then flat start."""
    inits = ["dc", "flat"]
    if len(net.res_bus) == len(net.bus) and net.res_bus.vm_pu.notna().any():
        inits.insert(0, "results")
    err = None
    for init in inits:
        try:
            solve(net, init=init, **kw)
            if net.converged:
                return
        except Exception as e:  # LoadflowNotConverged
            err = e
    raise err if err else RuntimeError("power flow did not converge")
