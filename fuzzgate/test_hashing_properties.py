"""Property tests for canonical JSON hashing."""

from __future__ import annotations

import json

from hypothesis import given, strategies as st

import magic_signal_scorecard as ms

_json_scalar = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(min_value=-(2**53), max_value=2**53),
    st.floats(allow_nan=False, allow_infinity=False, width=64),
    st.text(max_size=24),
)
_json_value = st.recursive(
    _json_scalar,
    lambda children: st.one_of(
        st.lists(children, max_size=4),
        st.dictionaries(st.text(min_size=1, max_size=12), children, max_size=4),
    ),
    max_leaves=16,
)
_json_object = st.dictionaries(st.text(min_size=1, max_size=12), _json_value, min_size=1, max_size=6)


@given(_json_object, st.randoms())
def test_canonical_dumps_is_key_order_independent(payload, rng):
    """Inserting the same keys in a different order must not change the dump or hash."""
    items = list(payload.items())
    rng.shuffle(items)
    shuffled = dict(items)
    assert ms.canonical_dumps(payload) == ms.canonical_dumps(shuffled)
    assert ms.sha256_canonical(payload) == ms.sha256_canonical(shuffled)


@given(_json_value)
def test_canonical_dumps_json_round_trips(payload):
    """canonical_dumps is JSON: loads(dumps(x)) recovers a value equal to x."""
    encoded = ms.canonical_dumps(payload)
    decoded = json.loads(encoded)
    assert decoded == payload
    assert ms.canonical_dumps(decoded) == encoded


@given(_json_value)
def test_sha256_canonical_is_deterministic_hex(payload):
    """Hashing the same payload twice yields the same 64-character lowercase hex digest."""
    first = ms.sha256_canonical(payload)
    second = ms.sha256_canonical(payload)
    assert first == second
    assert len(first) == 64
    assert all(ch in "0123456789abcdef" for ch in first)


@given(_json_value)
def test_sha256_canonical_matches_hashlib_of_dump(payload):
    """sha256_canonical is SHA-256 of the UTF-8 canonical dump."""
    import hashlib

    digest = hashlib.sha256(ms.canonical_dumps(payload).encode("utf-8")).hexdigest()
    assert ms.sha256_canonical(payload) == digest


@given(_json_value)
def test_canonical_dumps_is_compact_ascii_json(payload):
    """Frozen hashing uses compact separators and ASCII escapes."""
    encoded = ms.canonical_dumps(payload)
    assert encoded == json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    )
    encoded.encode("ascii")
