"""Study criteria.

These are *assumptions* modelled on typical transmission planning criteria and the
NERC TPL-001 planning-event categories (P0 = system intact, P1 = single contingency).
They are not taken from any utility's or ISO's planning guide.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Criteria:
    # thermal: loading is measured as max(|S_from|, |S_to|) in MVA against the rating
    normal_rating_pct: float = 100.0      # P0 limit, % of Rate A (normal rating)
    rate_b_factor: float = 1.10           # Rate B (emergency) = 1.10 x Rate A (assumed; case has no Rate B)
    emergency_rating_pct: float = 100.0   # P1 limit, % of Rate B
    # voltage (pu), applied to buses at or above monitor_kv
    v_min_normal: float = 0.95
    v_max_normal: float = 1.05
    v_min_emergency: float = 0.90
    v_max_emergency: float = 1.10
    monitor_kv: float = 100.0             # monitored buses / branches: >= 100 kV
    # attribution of violations to a new project (large load or generation)
    worsen_loading_pp: float = 2.0        # pre-existing overload counted if it worsens by > 2 percentage points
    worsen_voltage_pu: float = 0.01       # pre-existing voltage violation counted if it worsens by > 0.01 pu
    new_voltage_margin_pu: float = 0.005  # a new voltage violation is counted once it is > 0.005 pu beyond the limit
    # project impact screen: a thermal violation counts only if the project's distribution factor
    # on that branch is >= 3%; a voltage violation only if the bus is within 5 buses of the POI
    min_dfax: float = 0.03
    voltage_hops: int = 5
    # DC screening flag threshold, % of the applicable rating
    dc_flag_pct: float = 90.0

    @property
    def n1_limit_pct_of_rate_a(self) -> float:
        """P1 thermal limit expressed as % of Rate A."""
        return self.emergency_rating_pct * self.rate_b_factor

    def as_dict(self) -> dict:
        d = asdict(self)
        d["n1_limit_pct_of_rate_a"] = self.n1_limit_pct_of_rate_a
        return d


DEFAULT = Criteria()
