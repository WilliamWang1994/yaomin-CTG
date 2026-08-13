"""Dose-response curve helpers (IC50 / iGR50).

Hill form from Hafner / NOGR (y is RV or iGR):

    y(c) = y_inf + (1 - y_inf) / (1 + (c / GEC50)^h)

5-FU / erlotinib-type curves that never cross the target are returned as
``DoseNotReached`` rather than an extrapolated number.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import curve_fit

from ctg_ai.metrics import ArrayLike, _as_float_array


@dataclass(frozen=True, slots=True)
class DoseNotReached:
    """The curve never crosses ``target`` within the tested range."""

    target: float
    max_concentration: float
    min_response: float

    def __str__(self) -> str:
        return f">{self.max_concentration:g}"


@dataclass(frozen=True, slots=True)
class FitResult:
    y_inf: float
    gec50: float
    hill: float
    threshold: float | DoseNotReached
    method: str


def hill_sigmoid(
    concentration: ArrayLike,
    y_inf: float,
    gec50: float,
    hill: float,
) -> np.ndarray:
    conc = np.asarray(concentration, dtype=float)
    return y_inf + (1.0 - y_inf) / (1.0 + (conc / gec50) ** hill)


def interpolate_threshold(
    concentrations: ArrayLike,
    responses: ArrayLike,
    target: float = 0.5,
) -> float | DoseNotReached:
    """Log-concentration linear interpolation where response crosses ``target``.

    Concentrations must be positive and strictly increasing. Response is assumed
    to be generally decreasing (RV or iGR vs dose).
    """
    conc = _as_float_array(concentrations)
    resp = _as_float_array(responses)
    if conc.shape != resp.shape:
        raise ValueError("concentrations and responses must match")
    if conc.size < 2:
        raise ValueError("need at least two dose points")
    if np.any(conc <= 0):
        raise ValueError("concentrations must be positive")
    if np.any(np.diff(conc) <= 0):
        raise ValueError("concentrations must be strictly increasing")

    min_resp = float(np.min(resp))
    max_conc = float(conc[-1])
    if min_resp > target:
        return DoseNotReached(
            target=target, max_concentration=max_conc, min_response=min_resp
        )

    for left, right in zip(range(conc.size - 1), range(1, conc.size)):
        y0, y1 = float(resp[left]), float(resp[right])
        if (y0 - target) * (y1 - target) > 0:
            continue
        if y0 == y1:
            return float(conc[left])
        log_c0 = np.log(conc[left])
        log_c1 = np.log(conc[right])
        weight = (target - y0) / (y1 - y0)
        return float(np.exp(log_c0 + weight * (log_c1 - log_c0)))

    # Crossed the target only via the last point sitting exactly on it, or
    # via a non-monotonic wiggle: fall back to the first point at or below.
    below = np.where(resp <= target)[0]
    return float(conc[int(below[0])])


def _solve_hill_threshold(
    y_inf: float, gec50: float, hill: float, target: float, max_conc: float
) -> float | DoseNotReached:
    if y_inf >= target or hill == 0:
        min_resp = float(hill_sigmoid(max_conc, y_inf, gec50, hill))
        return DoseNotReached(
            target=target, max_concentration=max_conc, min_response=min_resp
        )
    inner = (1.0 - y_inf) / (target - y_inf) - 1.0
    if inner <= 0:
        min_resp = float(hill_sigmoid(max_conc, y_inf, gec50, hill))
        return DoseNotReached(
            target=target, max_concentration=max_conc, min_response=min_resp
        )
    dose = gec50 * inner ** (1.0 / hill)
    if dose > max_conc * 1.001:
        min_resp = float(hill_sigmoid(max_conc, y_inf, gec50, hill))
        return DoseNotReached(
            target=target, max_concentration=max_conc, min_response=min_resp
        )
    return float(dose)


def fit_hill(
    concentrations: ArrayLike,
    responses: ArrayLike,
    target: float = 0.5,
    *,
    y_inf_bounds: tuple[float, float] = (-1.05, 1.05),
) -> FitResult:
    """Fit the Hafner sigmoid and report the dose at ``target`` (IC50 / iGR50)."""
    conc = _as_float_array(concentrations)
    resp = _as_float_array(responses)
    if conc.shape != resp.shape or conc.size < 3:
        raise ValueError("need at least three matched dose points")
    if np.any(conc <= 0):
        raise ValueError("concentrations must be positive")

    interp = interpolate_threshold(conc, resp, target=target)
    p0 = (
        float(np.min(resp)),
        float(np.exp(np.mean(np.log(conc)))),
        1.0,
    )
    bounds = (
        [y_inf_bounds[0], conc[0] * 1e-3, 0.1],
        [y_inf_bounds[1], conc[-1] * 1e3, 10.0],
    )
    try:
        params, _ = curve_fit(
            hill_sigmoid,
            conc,
            resp,
            p0=p0,
            bounds=bounds,
            maxfev=20000,
        )
        y_inf, gec50, hill = (float(p) for p in params)
        threshold = _solve_hill_threshold(y_inf, gec50, hill, target, float(conc[-1]))
        # If the Hill asymptote claims "not reached" but the observed curve
        # already crossed, trust interpolation (virtual 5-FU iGR50 case).
        if isinstance(threshold, DoseNotReached) and not isinstance(interp, DoseNotReached):
            threshold = interp
        return FitResult(
            y_inf=y_inf,
            gec50=gec50,
            hill=hill,
            threshold=threshold,
            method="hill",
        )
    except (RuntimeError, ValueError):
        min_resp = float(np.min(resp))
        return FitResult(
            y_inf=min_resp,
            gec50=float("nan"),
            hill=float("nan"),
            threshold=interp,
            method="interpolation_fallback",
        )


def threshold_dose(
    concentrations: ArrayLike,
    responses: ArrayLike,
    target: float = 0.5,
    *,
    method: str = "auto",
) -> float | DoseNotReached:
    """IC50 (target=0.5 on RV) or iGR50 (target=0.5 on iGR)."""
    if method == "interpolation":
        return interpolate_threshold(concentrations, responses, target=target)
    if method in {"auto", "hill"}:
        y_inf_bounds = (-0.05, 1.05) if target >= 0 else (-1.05, 1.05)
        # RV is in [0, 1]; iGR is in [-1, 1]. Infer from data range.
        resp = _as_float_array(responses)
        if float(np.min(resp)) < -0.05:
            y_inf_bounds = (-1.05, 1.05)
        return fit_hill(
            concentrations, responses, target=target, y_inf_bounds=y_inf_bounds
        ).threshold
    raise ValueError(f"unknown method: {method}")
