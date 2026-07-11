import numpy as np
import pytest

from freuid.metrics import det_curve, det_metrics


def test_perfect_detector_has_zero_errors() -> None:
    result = det_metrics([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9])
    assert result.audet == pytest.approx(0.0)
    assert result.apcer_at_bpcer == pytest.approx(0.0)


def test_reversed_detector_has_unit_audet() -> None:
    result = det_metrics([0, 0, 1, 1], [0.8, 0.9, 0.1, 0.2])
    assert result.audet == pytest.approx(1.0)
    assert result.apcer_at_bpcer == pytest.approx(1.0)


def test_ties_move_as_one_threshold_group() -> None:
    bpcer, apcer = det_curve([0, 1, 0, 1], [0.5, 0.5, 0.1, 0.1])
    np.testing.assert_allclose(bpcer, [0.0, 0.5, 1.0, 1.0])
    np.testing.assert_allclose(apcer, [1.0, 0.5, 0.0, 0.0])


def test_invalid_inputs_fail_loudly() -> None:
    with pytest.raises(ValueError):
        det_metrics([0, 1], [0.2, np.nan])
    with pytest.raises(ValueError):
        det_metrics([0, 0], [0.2, 0.3])

