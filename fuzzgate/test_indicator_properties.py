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


@given(
    st.lists(_finite, min_size=0, max_size=40),
    st.integers(min_value=1, max_value=16),
)
def test_ema_length_and_warmup(values, period):
    """EMA output length matches the input; values before the first full window are None."""
    out = ms.ema(values, period)
    assert len(out) == len(values)
    if len(values) < period:
        assert out == [None] * len(values)
        return
    assert out[: period - 1] == [None] * (period - 1)
    for sample in out[period - 1 :]:
        assert sample is not None
        assert math.isfinite(sample)


@given(
    st.floats(allow_nan=False, allow_infinity=False, min_value=-1e5, max_value=1e5),
    st.lists(
        st.floats(allow_nan=False, allow_infinity=False, min_value=0.01, max_value=10.0),
        min_size=16,
        max_size=32,
    ),
    st.integers(min_value=2, max_value=10),
)
def test_rsi_of_strictly_rising_closes_is_100(start, deltas, period):
    """A strictly rising close series has zero average loss, so defined RSI is 100."""
    closes = [start]
    for delta in deltas:
        closes.append(closes[-1] + delta)
    out = ms.rsi_wilder(closes, period)
    defined = [v for v in out if v is not None]
    assert defined
    for sample in defined:
        assert sample == 100.0


@given(
    st.floats(allow_nan=False, allow_infinity=False, min_value=-1e5, max_value=1e5),
    st.lists(
        st.floats(allow_nan=False, allow_infinity=False, min_value=0.01, max_value=10.0),
        min_size=16,
        max_size=32,
    ),
    st.integers(min_value=2, max_value=10),
)
def test_rsi_of_strictly_falling_closes_is_0(start, deltas, period):
    """A strictly falling close series has zero average gain, so defined RSI is 0."""
    closes = [start]
    for delta in deltas:
        closes.append(closes[-1] - delta)
    out = ms.rsi_wilder(closes, period)
    defined = [v for v in out if v is not None]
    assert defined
    for sample in defined:
        assert sample == 0.0
