"""Study criteria.

Voltage criteria follow the text of ERCOT Planning Guide Section 4.1.1.4 ("Steady State
Voltage Response Criteria", version of 29 October 2026): 0.95-1.05 pu pre-contingency,
0.90-1.05 pu post-contingency. The guide also says that a post-contingency steady-state voltage
deviation above 8% at a load-serving bus above 100 kV (excluding buses on a radial system that
serves only Resource Entities and/or Load) requires further voltage-stability analysis. That
8% value is not a limit: this study reports it as a "voltage-stability review flag", counted
separately and kept out of every pass/fail decision. The guide gives no formula; the study
uses |V_post - V_pre| / V_pre (an assumption), and treats a bus as radial when it has a single
neighbouring bus, which is narrower than the guide's radial-system exclusion. The guide lets a
transmission owner specify other limits; this study applies the guide values to every
monitored bus. Thermal criteria are assumptions: the case has a single rating (Rate A), used as
the normal rating, with an emergency rating of 1.10 x Rate A for P1 events. Event categories
follow NERC TPL-001 naming (P0 system intact, P1 single contingency). These are study
assumptions, not a compliance assessment.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Criteria:
    # thermal: loading = max(|S_from|, |S_to|) in MVA against the rating
    normal_rating_pct: float = 100.0      # P0 limit, % of Rate A (normal rating)
    rate_b_factor: float = 1.10           # emergency rating = 1.10 x Rate A (assumed; the case has no Rate B)
    emergency_rating_pct: float = 100.0   # P1 limit, % of the emergency rating
    # voltage (pu), at monitored buses (>= monitor_kv, energised)
    v_min_normal: float = 0.95
    v_max_normal: float = 1.05
    v_min_emergency: float = 0.90
    v_max_emergency: float = 1.05
    max_voltage_deviation: float = 0.08   # P1 review flag (not a limit): |V_post - V_pre| / V_pre, load-serving, non-radial
    monitor_kv: float = 100.0
    # attribution of a violation to a new project (large load or generation)
    worsen_loading_pp: float = 2.0        # a pre-existing overload counts if it worsens by > 2 percentage points
    worsen_voltage_pu: float = 0.01       # a pre-existing voltage violation counts if it worsens by > 0.01 pu
    new_voltage_margin_pu: float = 0.005  # a new voltage violation counts once it is > 0.005 pu beyond the limit
    worsen_deviation: float = 0.01        # a pre-existing review flag is "worsened" if it grows by > 1 point
    # project impact screen (attributable limit only; the strict limit applies no screen):
    # a thermal violation counts if the project's post-outage distribution factor on the branch is
    # >= 3%; a voltage violation counts if the bus is within 5 buses of the POI OR the project's
    # distribution factor on the outaged branch is >= 3%; a new non-convergent event always counts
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
