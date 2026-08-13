"""CTG-anchored organoid drug-response metrics (Phase A).

Primary shipped pair: **iGR + CTG**. GR and NDR are computed for method
comparison / Class III write-up, not as the process conclusion.
"""

from ctg_ai.curve_fit import DoseNotReached, FitResult, fit_hill, threshold_dose
from ctg_ai.metrics import biomass, fold_change, gr, igr, ndr, relative_viability
from ctg_ai.qc import PlateQC, coefficient_of_variation, evaluate_plate_qc, z_prime
from ctg_ai.rules import JointCall, ModeOfAction, SensitivityGrade, interpret_joint

__all__ = [
    "DoseNotReached",
    "FitResult",
    "JointCall",
    "ModeOfAction",
    "PlateQC",
    "SensitivityGrade",
    "biomass",
    "coefficient_of_variation",
    "evaluate_plate_qc",
    "fit_hill",
    "fold_change",
    "gr",
    "igr",
    "interpret_joint",
    "ndr",
    "relative_viability",
    "threshold_dose",
    "z_prime",
]
