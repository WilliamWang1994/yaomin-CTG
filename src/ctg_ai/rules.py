"""Explicit joint-readout rules (virtual report Tables 2, 4, 12).

Mode of action and sensitivity grade are **separate** outputs. Never collapse
them into one opaque score. Brightfield death-like is a phenotype, not a
death-mechanism call.

Acceptance case (Luo / work guide): oxaliplatin CTG RV ~ 39% with iGR ~ 0
and low death-like area must be inhibitory-sensitive, **not** net-kill.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class ModeOfAction(str, Enum):
    LITTLE_EFFECT = "little_effect"
    GROWTH_RATE_INHIBITION = "growth_rate_inhibition"
    STRONG_GROWTH_INHIBITION = "strong_growth_inhibition"
    NEAR_COMPLETE_ARREST = "near_complete_arrest"
    NET_KILL = "net_kill"


class SensitivityGrade(str, Enum):
    HIGHLY_SENSITIVE = "highly_sensitive"
    SENSITIVE = "sensitive"
    SENSITIVE_INHIBITORY = "sensitive_inhibitory"
    MODERATELY_SENSITIVE = "moderately_sensitive"
    LOW_SENSITIVE_RESISTANT = "low_sensitive_resistant"


# Report labels (virtual report Tables 2 and 4). Kept as unicode escapes so
# this file stays ASCII in the editor while decoding to Chinese at runtime.
MODE_ZH = {
    ModeOfAction.LITTLE_EFFECT: "\u65e0\u660e\u663e\u4f5c\u7528/\u63a5\u8fd1\u6b63\u5e38\u589e\u957f",
    ModeOfAction.GROWTH_RATE_INHIBITION: "\u751f\u957f\u901f\u5ea6\u6291\u5236",
    ModeOfAction.STRONG_GROWTH_INHIBITION: "\u5f3a\u751f\u957f\u6291\u5236",
    ModeOfAction.NEAR_COMPLETE_ARREST: "\u8fd1\u5b8c\u5168\u589e\u6b96\u505c\u6ede",
    ModeOfAction.NET_KILL: "\u51c0\u6740\u4f24\u578b\u54cd\u5e94",
}

SENSITIVITY_ZH = {
    SensitivityGrade.HIGHLY_SENSITIVE: "\u9ad8\u5ea6\u654f\u611f",
    SensitivityGrade.SENSITIVE: "\u654f\u611f",
    SensitivityGrade.SENSITIVE_INHIBITORY: "\u654f\u611f\uff08\u6291\u5236\u578b\uff09",
    SensitivityGrade.MODERATELY_SENSITIVE: "\u4e2d\u5ea6\u654f\u611f",
    SensitivityGrade.LOW_SENSITIVE_RESISTANT: "\u4f4e\u654f\u611f/\u8010\u836f",
}

# Table 2 bins. Boundaries: 0.75 exclusive on the little-effect side;
# 0.10 belongs to arrest (paclitaxel 30 nM iGR=0.10 in Table 7).
# Thresholds are example values; lock after validation.
IGR_LITTLE_EFFECT = 0.75
IGR_GROWTH_INHIBITION = 0.25
IGR_STRONG_INHIBITION = 0.10
IGR_ARREST = -0.10
IGR_HIGH_KILL = -0.50
IGR_MODERATE_SENSITIVE = 0.50
DEATH_LIKE_LOW = 0.15
CTG_LOOKS_ACTIVE = 0.50


@dataclass(frozen=True, slots=True)
class JointCall:
    rule_id: str
    triggered_rule_ids: tuple[str, ...]
    mode: ModeOfAction
    mode_zh: str
    sensitivity: SensitivityGrade
    sensitivity_zh: str
    confidence: str
    igr: float
    ctg_relative_viability: float | None = None
    death_like_fraction: float | None = None
    rationale: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["mode"] = self.mode.value
        payload["sensitivity"] = self.sensitivity.value
        payload["triggered_rule_ids"] = list(self.triggered_rule_ids)
        payload["rationale"] = list(self.rationale)
        return payload


def mode_from_igr(igr_value: float) -> tuple[ModeOfAction, str]:
    """Table 2 iGR bins. Returns (mode, rule_id)."""
    if igr_value > IGR_LITTLE_EFFECT:
        return ModeOfAction.LITTLE_EFFECT, "IGR_BIN_LITTLE_EFFECT"
    if igr_value > IGR_GROWTH_INHIBITION:
        return ModeOfAction.GROWTH_RATE_INHIBITION, "IGR_BIN_GROWTH_RATE_INHIBITION"
    if igr_value > IGR_STRONG_INHIBITION:
        return ModeOfAction.STRONG_GROWTH_INHIBITION, "IGR_BIN_STRONG_GROWTH_INHIBITION"
    if igr_value >= IGR_ARREST:
        return ModeOfAction.NEAR_COMPLETE_ARREST, "IGR_BIN_NEAR_COMPLETE_ARREST"
    return ModeOfAction.NET_KILL, "IGR_BIN_NET_KILL"


def sensitivity_from_igr(igr_value: float) -> tuple[SensitivityGrade, str]:
    """Sensitivity grade from min / well iGR (Table 4 alignment).

    Kept separate from mode. CTG drop alone must not upgrade a call to kill.
    """
    if igr_value < IGR_HIGH_KILL:
        return SensitivityGrade.HIGHLY_SENSITIVE, "SENS_HIGHLY_SENSITIVE"
    if igr_value < IGR_ARREST:
        return SensitivityGrade.SENSITIVE, "SENS_SENSITIVE"
    if igr_value <= IGR_STRONG_INHIBITION:
        return SensitivityGrade.SENSITIVE_INHIBITORY, "SENS_INHIBITORY"
    if igr_value <= IGR_MODERATE_SENSITIVE:
        return SensitivityGrade.MODERATELY_SENSITIVE, "SENS_MODERATE"
    return SensitivityGrade.LOW_SENSITIVE_RESISTANT, "SENS_LOW_RESISTANT"


def _confidence(
    mode: ModeOfAction,
    ctg_rv: float | None,
    death_like: float | None,
) -> str:
    if ctg_rv is None:
        return "medium"
    if mode is ModeOfAction.NET_KILL and ctg_rv <= 0.30:
        return "high"
    if mode is ModeOfAction.NEAR_COMPLETE_ARREST:
        return "high"
    if mode is ModeOfAction.LITTLE_EFFECT and ctg_rv >= 0.70:
        return "high"
    if (
        mode in {ModeOfAction.GROWTH_RATE_INHIBITION, ModeOfAction.STRONG_GROWTH_INHIBITION}
        and death_like is not None
        and death_like < DEATH_LIKE_LOW
    ):
        return "medium-high"
    return "medium"


def interpret_joint(
    igr_value: float,
    ctg_relative_viability: float | None = None,
    death_like_fraction: float | None = None,
) -> JointCall:
    """Joint CTG + image call with explicit rule_id values (traceable).

    Image iGR decides process class. CTG is the endpoint anchor. A low CTG
    relative viability with iGR near 0 and low death-like area is **not**
    net-kill (oxaliplatin / Table 12).
    """
    mode, mode_rule = mode_from_igr(igr_value)
    sensitivity, sens_rule = sensitivity_from_igr(igr_value)
    triggered = [mode_rule, sens_rule]
    rationale = [
        f"iGR={igr_value:.2f} -> {MODE_ZH[mode]} ({mode_rule})",
        f"sensitivity={SENSITIVITY_ZH[sensitivity]} ({sens_rule})",
    ]

    if (
        ctg_relative_viability is not None
        and ctg_relative_viability < CTG_LOOKS_ACTIVE
        and igr_value >= IGR_ARREST
    ):
        low_death = death_like_fraction is None or death_like_fraction < DEATH_LIKE_LOW
        if low_death:
            triggered.append("JOINT_CORRECT_CTG_NOT_KILL")
            rationale.append(
                "CTG relative viability looks active "
                f"({ctg_relative_viability:.0%}) but iGR>={IGR_ARREST} "
                "and death-like area is low; do not call net-kill "
                "(Table 12 oxaliplatin pattern)."
            )
            if mode is ModeOfAction.NET_KILL:
                mode = ModeOfAction.NEAR_COMPLETE_ARREST
                triggered.append("IGR_BIN_NEAR_COMPLETE_ARREST")
            if sensitivity not in {
                SensitivityGrade.SENSITIVE_INHIBITORY,
                SensitivityGrade.MODERATELY_SENSITIVE,
                SensitivityGrade.LOW_SENSITIVE_RESISTANT,
            }:
                sensitivity = SensitivityGrade.SENSITIVE_INHIBITORY
                triggered.append("SENS_INHIBITORY")

    if mode is ModeOfAction.NET_KILL and sensitivity is SensitivityGrade.SENSITIVE_INHIBITORY:
        sensitivity = SensitivityGrade.SENSITIVE
        triggered.append("SENS_SENSITIVE")

    primary = triggered[-1] if triggered[-1].startswith("JOINT_") else mode_rule
    if "JOINT_CORRECT_CTG_NOT_KILL" in triggered:
        primary = "JOINT_CORRECT_CTG_NOT_KILL"

    return JointCall(
        rule_id=primary,
        triggered_rule_ids=tuple(dict.fromkeys(triggered)),
        mode=mode,
        mode_zh=MODE_ZH[mode],
        sensitivity=sensitivity,
        sensitivity_zh=SENSITIVITY_ZH[sensitivity],
        confidence=_confidence(mode, ctg_relative_viability, death_like_fraction),
        igr=float(igr_value),
        ctg_relative_viability=ctg_relative_viability,
        death_like_fraction=death_like_fraction,
        rationale=tuple(rationale),
    )
