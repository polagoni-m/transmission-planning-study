"""Test-case acquisition and parsing.

The study system is ACTIVSg2000, a 2000-bus *synthetic* grid on the footprint of Texas from
the Texas A&M Electric Grid Test Case Repository (Birchfield et al., "Grid Structural
Characteristics as Validation Criteria for Synthetic Networks", IEEE Trans. Power Syst.
32(4), 2017, doi:10.1109/TPWRS.2016.2616385). It is distributed with MATPOWER under
CC BY 4.0. It does not represent the actual ERCOT grid. The file is not committed: it is
downloaded from a pinned MATPOWER release tag and verified against a SHA-256 checksum.

The MATPOWER file is parsed directly (bus, gen, branch, genfuel, bus_name), so every unit in
the case, including second units at a shared bus, is kept as a generator with its fuel type.
"""
from __future__ import annotations

import hashlib
import os
import re
import urllib.request
from pathlib import Path

import numpy as np

from .grid import Grid

CASE_NAME = "ACTIVSg2000"
CASE_URL = "https://raw.githubusercontent.com/MATPOWER/matpower/8.0/data/case_ACTIVSg2000.m"
CASE_SHA256 = "8d00618de8fd10bf35a599f59d2deebfecd0d86e28fcff73219ad7c4ebab860b"
CASE_DOI = "10.1109/TPWRS.2016.2616385"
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


def _matrix(text: str, name: str) -> np.ndarray:
    m = re.search(r"mpc\.%s\s*=\s*\[(.*?)\];" % name, text, re.S)
    if m is None:
        raise KeyError(name)
    rows = []
    for line in m.group(1).split("\n"):
        line = line.split("%")[0]
        for part in line.split(";"):
            if part.strip():
                rows.append([float(x) for x in part.split()])
    return np.array(rows, dtype=float)


def _cell(text: str, name: str) -> list[str] | None:
    m = re.search(r"mpc\.%s\s*=\s*\{(.*?)\};" % name, text, re.S)
    return re.findall(r"'([^']*)'", m.group(1)) if m else None


def _scalar(text: str, name: str, default: float) -> float:
    m = re.search(r"mpc\.%s\s*=\s*([0-9.eE+-]+)\s*;" % name, text)
    return float(m.group(1)) if m else default


def mpc_from_text(text: str) -> dict:
    mpc = {"baseMVA": _scalar(text, "baseMVA", 100.0), "bus": _matrix(text, "bus"),
           "gen": _matrix(text, "gen"), "branch": _matrix(text, "branch")}
    for key in ("genfuel", "bus_name"):
        v = _cell(text, key)
        if v is not None:
            mpc[key] = v
    return mpc


def grid_from_mpc(mpc: dict, name: str) -> Grid:
    """Build a Grid from MATPOWER arrays (version 2 column layout)."""
    bus, gen, br = mpc["bus"], mpc["gen"], mpc["branch"]
    base = float(mpc.get("baseMVA") or 100.0)
    ids = bus[:, 0].astype(int)
    pos = {b: i for i, b in enumerate(ids)}
    names = mpc.get("bus_name") or [f"BUS {b}" for b in ids]
    fuel = mpc.get("genfuel") or ["unknown"] * len(gen)
    g = Grid(name=name, base_mva=base)
    g.bus_id = ids
    g.kv = bus[:, 9].astype(float)
    g.bus_name = np.array([str(s).strip() for s in names], dtype=object)
    g.vm_pub = bus[:, 7].astype(float)
    g.va_pub = bus[:, 8].astype(float)
    g.ref = int(np.flatnonzero(bus[:, 1] == 3)[0])
    has_load = (bus[:, 2] != 0) | (bus[:, 3] != 0)
    lb = np.flatnonzero(has_load)
    g.ld_bus, g.ld_p, g.ld_q = lb, bus[lb, 2].astype(float), bus[lb, 3].astype(float)
    g.ld_on = np.ones(len(lb), bool)
    g.ld_name = np.array([f"Load {g.bus_name[b]}" for b in lb], dtype=object)
    has_sh = (bus[:, 4] != 0) | (bus[:, 5] != 0)
    sb = np.flatnonzero(has_sh)
    g.sh_bus, g.sh_mvar, g.sh_mw = sb, bus[sb, 5].astype(float), bus[sb, 4].astype(float)
    g.sh_on = np.ones(len(sb), bool)
    g.sh_auto = np.zeros(len(sb), bool)
    g.sh_vlow = np.full(len(sb), np.nan)
    g.sh_vhigh = np.full(len(sb), np.nan)
    g.sh_name = np.array([("Capacitor " if q > 0 else "Reactor ") + str(g.bus_name[b])
                          for b, q in zip(sb, g.sh_mvar)], dtype=object)
    g.g_bus = np.array([pos[int(b)] for b in gen[:, 0]], dtype=int)
    g.g_p, g.g_q = gen[:, 1].astype(float), gen[:, 2].astype(float)
    g.g_qmax, g.g_qmin = gen[:, 3].astype(float), gen[:, 4].astype(float)
    g.g_vset = gen[:, 5].astype(float)
    g.g_mbase = np.where(gen[:, 6] > 0, gen[:, 6], base).astype(float)
    g.g_on = gen[:, 7] > 0
    g.g_pmax, g.g_pmin = gen[:, 8].astype(float), gen[:, 9].astype(float)
    g.g_fuel = np.array([str(f) for f in fuel], dtype=object)
    count: dict[int, int] = {}
    gname = []
    for b in g.g_bus:
        count[b] = count.get(b, 0) + 1
        gname.append(f"{g.bus_name[b]} unit {count[b]}")
    g.g_name = np.array(gname, dtype=object)
    g.br_f = np.array([pos[int(b)] for b in br[:, 0]], dtype=int)
    g.br_t = np.array([pos[int(b)] for b in br[:, 1]], dtype=int)
    g.br_r, g.br_x, g.br_b = br[:, 2].astype(float), br[:, 3].astype(float), br[:, 4].astype(float)
    g.br_rate_a, g.br_rate_b = br[:, 5].astype(float), br[:, 6].astype(float)
    g.br_tap, g.br_shift = br[:, 8].astype(float), br[:, 9].astype(float)
    g.br_on = br[:, 10] > 0
    g.br_kind = np.where((g.br_tap != 0) | (g.kv[g.br_f] != g.kv[g.br_t]), "xfmr", "line").astype(object)
    g.br_id = np.array([f"B{i + 1}" for i in range(len(br))], dtype=object)
    ckt: dict[tuple, int] = {}
    bname = []
    for f, t in zip(g.br_f, g.br_t):
        k = (min(f, t), max(f, t))
        ckt[k] = ckt.get(k, 0) + 1
        bname.append(f"{g.bus_name[f]} - {g.bus_name[t]} ckt {ckt[k]}")
    g.br_name = np.array(bname, dtype=object)
    g.validate()
    return g


def load_activsg2000(cache_dir: Path | None = None) -> Grid:
    """ACTIVSg2000 as a Grid (all 544 units kept as generators, with fuel from genfuel)."""
    path = fetch_case(cache_dir)
    return grid_from_mpc(mpc_from_text(path.read_text()), CASE_NAME)


def load_builtin(name: str) -> Grid:
    """Small public IEEE / WSCC cases (case9, case14, case30) for hand-checkable tests.

    They are taken from pandapower's bundled copies of the MATPOWER cases and converted to
    MATPOWER arrays; line ratings come from the converter (RATE_A)."""
    import warnings

    import pandapower.networks as pn
    from pandapower.converter.matpower import to_mpc

    from .powerflow import solve

    net = getattr(pn, name)()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mpc = to_mpc(net, init="flat")["mpc"]
    g = grid_from_mpc(mpc, name)
    # the converter leaves the slack unit's MW at 0: set it to its solved output
    r = solve(g, qlim=False)
    at = np.flatnonzero(g.g_on & (g.g_bus == g.ref))
    g.g_p[at[0]] = r.pg[at[0]]
    return g
