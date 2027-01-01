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
