"""Well-level metrics. Implement from the key-formula markdown, not PDF dumps.

iGR (identical to NOGR piecewise form) is the primary image metric.
RV is the CTG endpoint anchor. GR and NDR are ablation / comparison.
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np

ArrayLike = float | int | np.ndarray | Iterable[float]


def _as_float_array(values: ArrayLike) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.size == 0:
        raise ValueError("expected at least one value")
    return arr


def _maybe_scalar(arr: np.ndarray) -> float | np.ndarray:
    if arr.ndim == 0 or arr.size == 1:
        return float(np.reshape(arr, ()))
    return arr


def relative_viability(x_drug: ArrayLike, x_vehicle: float) -> float | np.ndarray:
    """Conventional endpoint RV(c) = x_drug(T, c) / x_vehicle(T).

    Keep as the CTG anchor. Do not use as a process (kill vs arrest) conclusion.
    """
    if x_vehicle <= 0:
        raise ValueError("vehicle endpoint must be positive")
    return _maybe_scalar(_as_float_array(x_drug) / float(x_vehicle))


def fold_change(x_end: ArrayLike, x_start: ArrayLike) -> float | np.ndarray:
    """F = B(T) / B(0) (or any start/end readout pair)."""
    start = _as_float_array(x_start)
    end = _as_float_array(x_end)
    if np.any(start <= 0):
        raise ValueError("start readout must be positive")
    return _maybe_scalar(end / start)


def biomass(areas: ArrayLike, p_live: ArrayLike) -> float:
    """Live image biomass B = sum A_i P_live,i.

    MVP: P in {0, 1}. Later stages may pass a soft probability.
    """
    area_arr = _as_float_array(areas)
    live_arr = _as_float_array(p_live)
    if area_arr.shape != live_arr.shape:
        raise ValueError("areas and p_live must have the same shape")
    if np.any(area_arr < 0):
        raise ValueError("areas must be non-negative")
    if np.any((live_arr < 0) | (live_arr > 1)):
        raise ValueError("p_live must be in [0, 1]")
    return float(np.sum(area_arr * live_arr))


def gr(x_drug: ArrayLike, x_0: float, x_ctrl: float) -> float | np.ndarray:
    """Hafner GR: 2^{log2(x_drug/x_0) / log2(x_ctrl/x_0)} - 1.

    Time cancels; only T0 and vehicle are used (no kill control).
    Fast growers: cytotoxicity is underestimated relative to iGR.
    """
    if x_0 <= 0:
        raise ValueError("T0 readout must be positive")
    if x_ctrl <= 0:
        raise ValueError("vehicle readout must be positive")
    log_ctrl = math.log2(x_ctrl / x_0)
    if abs(log_ctrl) < 1e-12:
        raise ValueError("vehicle fold-change is 1; GR is undefined")
    drug = _as_float_array(x_drug)
    if np.any(drug <= 0):
        raise ValueError("drug readout must be positive")
    return _maybe_scalar(np.exp2(np.log2(drug / x_0) / log_ctrl) - 1.0)


def ndr(
    fc_drug: ArrayLike,
    fc_neg: float,
    fc_pos: float,
    *,
    clip: bool = True,
) -> float | np.ndarray:
    """Normalized drug response (internal formula-file form).

    NDR = 2^{(log2 fc_drug - log2 fc_pos) / (log2 fc_neg - log2 fc_pos)} - 1

    Uses median control folds at the call site. Clipped to [-1, 1] by default.
    Slow growers: this log form overestimates kill vs iGR; fast growers:
    it underestimates cytostasis.
    """
    if fc_neg <= 0 or fc_pos <= 0:
        raise ValueError("control fold-changes must be positive")
    denom = math.log2(fc_neg) - math.log2(fc_pos)
    if abs(denom) < 1e-12:
        raise ValueError("negative and positive control folds are identical")
    drug = _as_float_array(fc_drug)
    if np.any(drug <= 0):
        raise ValueError("drug fold-change must be positive")
    value = np.exp2((np.log2(drug) - math.log2(fc_pos)) / denom) - 1.0
    if clip:
        value = np.clip(value, -1.0, 1.0)
    return _maybe_scalar(value)


def igr(f: ArrayLike, f_vehicle: float, f_kill: float) -> float | np.ndarray:
    """Project iGR / NOGR piecewise linear metric (primary image readout).

    F = B(T)/B(0)

    - F >= 1: iGR = (F - 1) / (F_vehicle - 1)
    - F < 1:  iGR = -(1 - F) / (1 - F_kill)

    Numeric check (virtual report): F=0.38, F_vehicle=2.80, F_kill=0.15
    => iGR = -0.73.
    """
    if f_vehicle <= 1.0:
        raise ValueError(
            f"vehicle fold-change must be > 1 for a growth window, got {f_vehicle}"
        )
    if not (0.0 <= f_kill < 1.0):
        raise ValueError(
            f"kill-control fold-change must be in [0, 1), got {f_kill}"
        )
    folds = _as_float_array(f)
    if np.any(folds < 0):
        raise ValueError("fold-change F must be non-negative")

    out = np.empty_like(folds, dtype=float)
    growing = folds >= 1.0
    out[growing] = (folds[growing] - 1.0) / (f_vehicle - 1.0)
    dying = ~growing
    out[dying] = -(1.0 - folds[dying]) / (1.0 - f_kill)
    return _maybe_scalar(out)
