"""Gold-standard numbers from the internal virtual report (Tables 3-11).

F_vehicle = 2.80, F_kill = 0.15 throughout.
"""

from __future__ import annotations

from dataclasses import dataclass

from ctg_ai.rules import MODE_ZH, ModeOfAction

F_VEHICLE = 2.80
F_KILL = 0.15

# Paclitaxel 100 nM numeric check in the key-formula file section 4.
PACLITAXEL_100NM_F = 0.38
PACLITAXEL_100NM_IGR = -0.73

LITTLE = MODE_ZH[ModeOfAction.LITTLE_EFFECT]
GROWTH = MODE_ZH[ModeOfAction.GROWTH_RATE_INHIBITION]
STRONG = MODE_ZH[ModeOfAction.STRONG_GROWTH_INHIBITION]
ARREST = MODE_ZH[ModeOfAction.NEAR_COMPLETE_ARREST]
KILL = MODE_ZH[ModeOfAction.NET_KILL]


@dataclass(frozen=True, slots=True)
class DosePoint:
    concentration: float
    unit: str
    ctg_rv: float
    fold: float
    igr: float
    mode_zh: str


PACLITAXEL = (
    DosePoint(0.3, "nM", 0.96, 2.69, 0.94, LITTLE),
    DosePoint(1.0, "nM", 0.89, 2.55, 0.86, LITTLE),
    DosePoint(3.0, "nM", 0.74, 2.22, 0.68, GROWTH),
    DosePoint(10.0, "nM", 0.52, 1.77, 0.43, GROWTH),
    DosePoint(30.0, "nM", 0.28, 1.18, 0.10, ARREST),
    DosePoint(100.0, "nM", 0.09, 0.38, -0.73, KILL),
    DosePoint(300.0, "nM", 0.06, 0.30, -0.82, KILL),
)

GEMCITABINE = (
    DosePoint(1.0, "nM", 0.97, 2.73, 0.96, LITTLE),
    DosePoint(3.0, "nM", 0.90, 2.58, 0.88, LITTLE),
    DosePoint(10.0, "nM", 0.76, 2.30, 0.72, GROWTH),
    DosePoint(30.0, "nM", 0.58, 1.94, 0.52, GROWTH),
    DosePoint(100.0, "nM", 0.41, 1.36, 0.20, STRONG),
    DosePoint(300.0, "nM", 0.31, 0.96, -0.05, ARREST),
    DosePoint(1000.0, "nM", 0.27, 0.82, -0.21, KILL),
)

OXALIPLATIN = (
    DosePoint(0.3, "uM", 0.96, 2.67, 0.93, LITTLE),
    DosePoint(1.0, "uM", 0.84, 2.46, 0.81, LITTLE),
    DosePoint(3.0, "uM", 0.66, 2.12, 0.62, GROWTH),
    DosePoint(6.0, "uM", 0.50, 1.90, 0.50, GROWTH),
    DosePoint(10.0, "uM", 0.44, 1.52, 0.29, GROWTH),
    DosePoint(20.0, "uM", 0.41, 1.22, 0.12, STRONG),
    DosePoint(40.0, "uM", 0.39, 1.02, 0.01, ARREST),
)

FIVE_FU = (
    DosePoint(0.3, "uM", 0.98, 2.76, 0.98, LITTLE),
    DosePoint(1.0, "uM", 0.95, 2.71, 0.95, LITTLE),
    DosePoint(3.0, "uM", 0.90, 2.60, 0.89, LITTLE),
    DosePoint(10.0, "uM", 0.82, 2.33, 0.74, GROWTH),
    DosePoint(20.0, "uM", 0.71, 2.06, 0.59, GROWTH),
    DosePoint(40.0, "uM", 0.64, 1.79, 0.44, GROWTH),
    DosePoint(80.0, "uM", 0.58, 1.56, 0.31, GROWTH),
)

ERLOTINIB = (
    DosePoint(0.01, "uM", 1.00, 2.78, 0.99, LITTLE),
    DosePoint(0.03, "uM", 0.99, 2.75, 0.97, LITTLE),
    DosePoint(0.1, "uM", 0.96, 2.66, 0.92, LITTLE),
    DosePoint(0.3, "uM", 0.92, 2.55, 0.86, LITTLE),
    DosePoint(1.0, "uM", 0.87, 2.40, 0.78, LITTLE),
    DosePoint(3.0, "uM", 0.83, 2.26, 0.70, GROWTH),
    DosePoint(10.0, "uM", 0.79, 2.15, 0.64, GROWTH),
)

DRUGS = {
    "paclitaxel": PACLITAXEL,
    "gemcitabine": GEMCITABINE,
    "oxaliplatin": OXALIPLATIN,
    "5-fu": FIVE_FU,
    "erlotinib": ERLOTINIB,
}

# Table 4 top-line expected joint calls (min iGR / top-dose CTG).
TABLE4 = {
    "paclitaxel": {
        "min_igr": -0.73,
        "top_ctg_rv": 0.09,
        "death_like": 0.68,
        "mode": "net_kill",
        "sensitivity": "highly_sensitive",
        "ic50_reached": True,
        "igr50_reached": True,
    },
    "gemcitabine": {
        "min_igr": -0.21,
        "top_ctg_rv": 0.27,
        "death_like": 0.31,
        "mode": "net_kill",
        "sensitivity": "sensitive",
        "ic50_reached": True,
        "igr50_reached": True,
    },
    "oxaliplatin": {
        "min_igr": 0.01,
        "top_ctg_rv": 0.39,
        "death_like": 0.07,
        "mode": "near_complete_arrest",
        "sensitivity": "sensitive_inhibitory",
        "ic50_reached": True,
        "igr50_reached": True,
    },
    "5-fu": {
        "min_igr": 0.31,
        "top_ctg_rv": 0.58,
        "death_like": 0.05,
        "mode": "growth_rate_inhibition",
        "sensitivity": "moderately_sensitive",
        "ic50_reached": False,
        "igr50_reached": True,
    },
    "erlotinib": {
        "min_igr": 0.64,
        "top_ctg_rv": 0.79,
        "death_like": 0.03,
        "mode": "growth_rate_inhibition",
        "sensitivity": "low_sensitive_resistant",
        "ic50_reached": False,
        "igr50_reached": False,
    },
}

# Table 3 virtual QC summary.
TABLE3 = {
    "vehicle_fold": 2.80,
    "kill_fold": 0.15,
    "ctg_cv": 0.074,
    "image_cv": 0.092,
    "z_prime_ctg": 0.74,
    "z_prime_image": 0.67,
    "in_focus_coverage": 0.986,
    "t0_valid_fraction": 1.0,
}
