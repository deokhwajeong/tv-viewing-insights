"""Turn the metrics into decisions, each with its evidence and confidence.

The output is a recommendation for a person to accept or reject, not an
automatic change to the schedule or the shelves.
"""

from __future__ import annotations


def _hour(h: int) -> str:
    return f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def recommend(grid: dict, shows: list[dict], heavy: dict, funnels: list[dict], gate: dict) -> list[dict]:
    from .metrics import peak

    recs: list[dict] = []

    reach_peak, attn_peak = peak(grid["reach"]), peak(grid["attention"])
    if reach_peak and attn_peak:
        split = reach_peak["hour"] != attn_peak["hour"]
        recs.append(
            {
                "area": "time_slots",
                "finding": (
                    f"Reach peaks {reach_peak['weekday']} {_hour(reach_peak['hour'])}; "
                    f"attention peaks {attn_peak['weekday']} {_hour(attn_peak['hour'])}."
                ),
                "recommendation": (
                    "Program long live shows where viewers stay longest and short segments where the most devices tune in."
                    if split
                    else "Reach and attention peak together; keep the anchor show in that slot."
                ),
                "evidence": {"reach_peak": reach_peak, "attention_peak": attn_peak},
                "confidence": "high" if grid["suppressed_cells"] == 0 else "medium",
            }
        )

    gems = [s for s in shows if s["quadrant"] == "hidden_gem"]
    shallow = [s for s in shows if s["quadrant"] == "wide_but_shallow"]
    if gems:
        recs.append(
            {
                "area": "curation",
                "finding": (
                    f"{len(gems)} shows hold viewers longer than the median but reach fewer devices; "
                    f"{len(shallow)} reach many devices but hold them briefly."
                ),
                "recommendation": "Give hidden gems better shelf positions instead of ranking shelves by reach alone: "
                + ", ".join(s["show"] for s in gems[:3])
                + ".",
                "evidence": {
                    "hidden_gems": [s["show"] for s in gems],
                    "wide_but_shallow": [s["show"] for s in shallow],
                },
                "confidence": "high" if all(s["confidence"] == "high" for s in gems) else "low",
            }
        )

    if heavy["devices"]:
        recs.append(
            {
                "area": "heavy_viewers",
                "finding": (
                    f"{heavy['device_share']:.0%} of devices, returning on at least {heavy['min_days']} days, "
                    f"hold {heavy['minutes_share']:.0%} of viewing time."
                ),
                "recommendation": "Run a heavy-viewer program (early alerts for new shows they return to) "
                "targeted at the segment, with the segment re-derived each period.",
                "evidence": {k: heavy[k] for k in ("devices", "device_share", "minutes_share", "min_days")},
                "confidence": "high" if gate["devices_out"] else "medium",
            }
        )

    worst = None
    for f in funnels:
        last = f["step_rates"][-1]
        if last is not None and (worst is None or last < worst[1]):
            worst = (f["shelf"], last)
    if worst:
        recs.append(
            {
                "area": "send_to_phone",
                "finding": f"Only {worst[1]:.1%} of detail views on the {worst[0]} shelf end in a link sent to a phone.",
                "recommendation": "Make the last step easier from the remote, and give more slots to the shelf "
                "that converts better.",
                "evidence": {f["shelf"]: f["step_rates"] for f in funnels},
                "confidence": "medium",
            }
        )
    return recs
