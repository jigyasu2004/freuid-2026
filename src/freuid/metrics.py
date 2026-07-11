"""Detection Error Trade-off metrics.

The challenge defines label 1 / high scores as fraudulent and label 0 as
bona-fide. BPCER is the fraction of bona-fide samples incorrectly classified
as attacks; APCER is the fraction of attacks incorrectly classified as
bona-fide.

This implementation matches the organizer's published Kaggle evaluator:
https://www.kaggle.com/code/irelic1/freuid-score
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from numpy.typing import ArrayLike


@dataclass(frozen=True)
class DetMetrics:
    """Summary of a binary fraud detector; lower error metrics are better."""

    audet: float
    apcer_at_bpcer: float
    bpcer_target: float
    n_bona_fide: int
    n_attack: int

    def as_dict(self) -> dict[str, float | int]:
        return asdict(self)


def _validate(y_true: ArrayLike, y_score: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    y = np.asarray(y_true)
    score = np.asarray(y_score, dtype=np.float64)
    if y.ndim != 1 or score.ndim != 1 or y.size != score.size:
        raise ValueError("y_true and y_score must be one-dimensional arrays of equal length")
    if y.size == 0:
        raise ValueError("inputs must not be empty")
    if not np.isfinite(score).all():
        raise ValueError("y_score contains NaN or infinite values")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("y_true must contain only 0 (bona-fide) and 1 (fraud)")
    if not np.any(y == 0) or not np.any(y == 1):
        raise ValueError("both bona-fide and fraud samples are required")
    return y.astype(np.int8, copy=False), score


def det_curve(y_true: ArrayLike, y_score: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Return all attainable (BPCER, APCER) points, including both endpoints.

    Tied scores cross the decision boundary together. The returned BPCER is
    non-decreasing and APCER is non-increasing as the threshold is relaxed.
    """

    y, score = _validate(y_true, y_score)
    order = np.argsort(-score, kind="mergesort")
    y_sorted = y[order]
    score_sorted = score[order]

    distinct_ends = np.r_[np.flatnonzero(np.diff(score_sorted)), y.size - 1]
    predicted_fraud = distinct_ends + 1
    true_fraud = np.cumsum(y_sorted, dtype=np.int64)[distinct_ends]
    false_fraud = predicted_fraud - true_fraud

    n_attack = int(y.sum())
    n_bona_fide = int(y.size - n_attack)
    bpcer = np.r_[0.0, false_fraud / n_bona_fide]
    apcer = np.r_[1.0, (n_attack - true_fraud) / n_attack]
    return bpcer, apcer


def det_metrics(
    y_true: ArrayLike,
    y_score: ArrayLike,
    *,
    bpcer_target: float = 0.01,
) -> DetMetrics:
    """Compute trapezoidal AuDET and conservative APCER at a BPCER budget.

    APCER at the target uses the best attainable threshold whose empirical
    BPCER does not exceed the budget. This is conservative and avoids granting
    an unattainable fractional confusion count.
    """

    if not 0.0 <= bpcer_target <= 1.0:
        raise ValueError("bpcer_target must be in [0, 1]")
    y, score = _validate(y_true, y_score)
    bpcer, apcer = det_curve(y, score)
    eligible = np.flatnonzero(bpcer <= bpcer_target)
    apcer_at_target = float(apcer[eligible[-1]])
    return DetMetrics(
        audet=float(np.trapezoid(apcer, bpcer)),
        apcer_at_bpcer=apcer_at_target,
        bpcer_target=float(bpcer_target),
        n_bona_fide=int(np.count_nonzero(y == 0)),
        n_attack=int(np.count_nonzero(y == 1)),
    )


def freuid_score(
    y_true: ArrayLike,
    y_score: ArrayLike,
    *,
    bpcer_target: float = 0.01,
) -> float:
    """Return the official lower-is-better combined FREUID Score.

    The two error components are converted to goodness values and combined by
    their harmonic mean::

        1 - 2 * (1 - AuDET) * (1 - APCER) / (2 - AuDET - APCER)
    """

    metrics = det_metrics(y_true, y_score, bpcer_target=bpcer_target)
    goodness_audet = 1.0 - metrics.audet
    goodness_apcer = 1.0 - metrics.apcer_at_bpcer
    denominator = goodness_audet + goodness_apcer
    if denominator <= 0.0:
        return 1.0
    return float(1.0 - 2.0 * goodness_audet * goodness_apcer / denominator)
