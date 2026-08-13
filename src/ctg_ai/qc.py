"""Plate-level QC gates from the virtual report (Table 3) / formula file section 5.

Pilot thresholds; lock after validation. Failures send the plate (or well)
to reject rather than into curve fitting.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ctg_ai.metrics import ArrayLike, _as_float_array

# Virtual-report example accept criteria (may be revised on pilot data).
VEHICLE_FOLD_MIN = 1.50
KILL_FOLD_MAX = 0.30
CTG_CV_MAX = 0.15
IMAGE_CV_MAX = 0.20
Z_PRIME_MIN = 0.50
IN_FOCUS_MIN = 0.95
T0_VALID_MIN = 0.95


def coefficient_of_variation(values: ArrayLike) -> float:
    """Sample CV = sd / |mean|. Returns 0 when mean is 0 and sd is 0."""
    arr = _as_float_array(values)
    if arr.size < 2:
        raise ValueError("CV needs at least two replicates")
    mean = float(np.mean(arr))
    sd = float(np.std(arr, ddof=1))
    if abs(mean) < 1e-15:
        if sd < 1e-15:
            return 0.0
        raise ValueError("CV undefined: mean is 0 with non-zero spread")
    return sd / abs(mean)


def z_prime(high: ArrayLike, low: ArrayLike) -> float:
    """Z' = 1 - 3 (sd_high + sd_low) / |mean_high - mean_low|.

    `high` is vehicle / negative control; `low` is kill / positive control.
    """
    high_arr = _as_float_array(high)
    low_arr = _as_float_array(low)
    if high_arr.size < 2 or low_arr.size < 2:
        raise ValueError("Z' needs at least two replicates per control")
    mu_h, mu_l = float(np.mean(high_arr)), float(np.mean(low_arr))
    sd_h = float(np.std(high_arr, ddof=1))
    sd_l = float(np.std(low_arr, ddof=1))
    denom = abs(mu_h - mu_l)
    if denom < 1e-15:
        raise ValueError("Z' undefined: control means are identical")
    return 1.0 - 3.0 * (sd_h + sd_l) / denom


@dataclass(frozen=True, slots=True)
class QCCheck:
    name: str
    value: float
    threshold: float
    comparator: str
    passed: bool


@dataclass(frozen=True, slots=True)
class PlateQC:
    checks: tuple[QCCheck, ...]
    passed: bool
    failures: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "failures": list(self.failures),
            "checks": [
                {
                    "name": c.name,
                    "value": c.value,
                    "threshold": c.threshold,
                    "comparator": c.comparator,
                    "passed": c.passed,
                }
                for c in self.checks
            ],
        }


def _check(name: str, value: float, threshold: float, comparator: str) -> QCCheck:
    if comparator == ">=":
        passed = value >= threshold
    elif comparator == ">":
        passed = value > threshold
    elif comparator == "<=":
        passed = value <= threshold
    elif comparator == "<":
        passed = value < threshold
    else:
        raise ValueError(f"unknown comparator: {comparator}")
    return QCCheck(name, value, threshold, comparator, passed)


def evaluate_plate_qc(
    *,
    vehicle_fold: float,
    kill_fold: float,
    ctg_cv: float,
    image_cv: float,
    z_prime_ctg: float,
    z_prime_image: float,
    in_focus_coverage: float = 1.0,
    t0_valid_fraction: float = 1.0,
) -> PlateQC:
    """Apply the virtual-report QC gates. All must pass for the plate to be valid."""
    checks = (
        _check("t0_valid_fraction", t0_valid_fraction, T0_VALID_MIN, ">="),
        _check("in_focus_coverage", in_focus_coverage, IN_FOCUS_MIN, ">="),
        _check("vehicle_fold", vehicle_fold, VEHICLE_FOLD_MIN, ">="),
        _check("kill_fold", kill_fold, KILL_FOLD_MAX, "<="),
        _check("ctg_cv", ctg_cv, CTG_CV_MAX, "<="),
        _check("image_cv", image_cv, IMAGE_CV_MAX, "<="),
        _check("z_prime_ctg", z_prime_ctg, Z_PRIME_MIN, ">"),
        _check("z_prime_image", z_prime_image, Z_PRIME_MIN, ">"),
    )
    failures = tuple(c.name for c in checks if not c.passed)
    return PlateQC(checks=checks, passed=not failures, failures=failures)
