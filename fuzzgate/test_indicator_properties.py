"""Property tests for EMA and RSI indicators."""

from __future__ import annotations

import math

from hypothesis import given, strategies as st

import magic_signal_scorecard as ms

_finite = st.floats(allow_nan=False, allow_infinity=False, min_value=-1e6, max_value=1e6)


@given(_finite, st.integers(min_value=1, max_value=20), st.integers(min_value=0, max_value=40))
def test_ema_of_constant_series_equals_the_constant(value, period, extra):
    """After warmup, EMA of a constant series stays at that constant; earlier slots are None."""
    values = [value] * (period + extra)
    out = ms.ema(values, period)
    assert len(out) == len(values)
    assert out[: period - 1] == [None] * (period - 1)
    for sample in out[period - 1 :]:
        assert sample is not None
        assert math.isfinite(sample)
        assert math.isclose(sample, value, rel_tol=1e-9, abs_tol=1e-9)


@given(
    st.lists(_finite, min_size=8, max_size=48),
    st.integers(min_value=2, max_value=14),
)
def test_rsi_values_are_none_or_bounded(closes, period):
    """Wilder RSI is undefined during warmup and otherwise lies in [0, 100]."""
    out = ms.rsi_wilder(closes, period)
    assert len(out) == len(closes)
    defined = [v for v in out if v is not None]
    for sample in defined:
        assert math.isfinite(sample)
        assert 0.0 <= sample <= 100.0
