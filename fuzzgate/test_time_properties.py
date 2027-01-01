"""Property tests for UTC timestamp encoding."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from hypothesis import given, strategies as st

import magic_signal_scorecard as ms

_aware_datetimes = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2099, 12, 31, 23, 59, 59),
    timezones=st.timezones(),
)


@given(_aware_datetimes)
def test_utc_stamp_round_trips_to_utc_seconds(moment):
    """utc_stamp encodes an aware instant; decoding recovers UTC truncated to seconds."""
    stamped = ms.utc_stamp(moment)
    decoded = datetime.fromisoformat(stamped.replace("Z", "+00:00"))
    expected = moment.astimezone(timezone.utc).replace(microsecond=0)
    assert decoded == expected
    assert decoded.tzinfo is not None
    assert decoded.utcoffset() == timedelta(0)
    assert stamped.endswith("Z")
    assert ms.utc_stamp(decoded) == stamped


@given(_aware_datetimes)
def test_utc_stamp_matches_iso_zulu_format(moment):
    """utc_stamp always emits YYYY-MM-DDTHH:MM:SSZ."""
    import re

    stamped = ms.utc_stamp(moment)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", stamped)


@given(_aware_datetimes, st.integers(min_value=-12, max_value=14))
def test_utc_stamp_is_timezone_invariant(moment, offset_hours):
    """The same instant stamped from another fixed offset yields the same UTC string."""
    shifted = moment.astimezone(timezone(timedelta(hours=offset_hours)))
    assert ms.utc_stamp(moment) == ms.utc_stamp(shifted)


@given(_aware_datetimes)
def test_parse_time_accepts_utc_stamp(moment):
    """_parse_time decodes utc_stamp output to the truncated UTC instant."""
    stamped = ms.utc_stamp(moment)
    parsed = ms._parse_time(stamped)
    expected = moment.astimezone(timezone.utc).replace(microsecond=0)
    assert parsed == expected
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timedelta(0)


@given(_aware_datetimes)
def test_utc_stamp_drops_subsecond_precision(moment):
    """Microseconds do not change the stamp; the encoding is second-resolution."""
    with_micros = moment.replace(microsecond=999999)
    assert ms.utc_stamp(moment) == ms.utc_stamp(with_micros)
