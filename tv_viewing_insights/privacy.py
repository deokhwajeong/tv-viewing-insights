"""Privacy guards for anything that leaves the analysis.

Two rules: device identifiers never appear in output (a keyed hash stands in
when a stable pseudonym is needed), and any published cell built from fewer
than k devices is suppressed, because a small cell can point at one household.
"""

from __future__ import annotations

import hashlib
import hmac


def pseudonymize(device_id: str, key: bytes) -> str:
    """Keyed hash: stable within one run, unlinkable without the key."""
    if not key:
        raise ValueError("a non-empty key is required")
    return hmac.new(key, device_id.encode(), hashlib.sha256).hexdigest()[:16]


def suppress(value, devices: int, k: int):
    """Return value, or None when the cell rests on fewer than k devices."""
    if k < 1:
        raise ValueError("k must be at least 1")
    return value if devices >= k else None
