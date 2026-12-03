#!/usr/bin/env python3
"""Conservative availability screen; not a performance result for a new binary."""
import argparse
import json

HZ = 2_880_000_000
THRESHOLD = HZ * 600 // 1_000_000
PIN = "a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a"
MARKERS = {
    "ready": {"0200b8c8", "0200b8f4", "0200b932"},
    "end": {"0200b8cc", "0200b8f8", "0200b936"},
    "ack": {"01c00f9e"}, "idle": {"01c00f52"}, "submit": {"0200a0fa"},
    "consumer": {"02020162", "0202016c", "0200d2b6", "0200d2c8"},
    "return": {"0200b98c"},
    "wait_start": {"0200a07c"}, "wait_success": {"0200a0c6"},
}


def number(n):
    if type(n) is not int or n < 0:
        raise ValueError("expected nonnegative integer")
    return n


def bounds(e, callback, kind):
    if e["edge"] != callback["edge"] or e["kind"] != kind:
        raise ValueError("wrong event/half")
    cycle = number(e["tick"])
    if type(e["core"]) is not int:
        raise ValueError("invalid core")
    if e["core"] == 0:
        lo = hi = cycle
    elif e["core"] == 1:
        # Signed offsets relative to the reported global slice clock. Explicit
        # bracket must incorporate budget, debt and observation-point ambiguity.
        a, b = e["offset"]
        if type(a) is not int or type(b) is not int or a > b:
            raise ValueError("invalid core-1 timing bracket")
        lo, hi = cycle + a, cycle + b
    else:
        raise ValueError("unknown core")
    if not callback["start"] <= lo <= hi <= callback["end"]:
        raise ValueError("marker outside callback")
    if kind in MARKERS and e.get("pc") not in MARKERS[kind]:
        raise ValueError("wrong pinned PC")
    return lo, hi


def score(doc, nearby=20):
    if doc.get("elf_sha256") != PIN or doc.get("hz") != HZ or doc.get("parity") != {
            "dma": True, "pcm": True, "nor": True, "ram": True}:
        raise ValueError("ELF, tick clock or strict baseline comparison missing")
    rows = doc["callbacks"]
    seen = set()
    for row in rows:
        seq, start, end = map(number, (row["edge"], row["start"], row["end"]))
        if seq in seen or end <= start:
            raise ValueError("invalid callback inventory")
        seen.add(seq)
    if not rows or doc.get("callback_inventory_complete") is not True:
        raise ValueError("missing complete callback inventory")
    rows = sorted(rows, key=lambda r: (-(r["end"] - r["start"]), r["edge"]))
    if len(rows) < nearby + 1:
        raise ValueError("not enough callbacks")
    result = []
    for cb in rows[:nearby + 1]:
        result.append({"edge": cb["edge"], "credit_ticks": half(cb)})
    return {"threshold_ticks": THRESHOLD, "qualifies_for_probe": all(
        r["credit_ticks"] >= THRESHOLD for r in result), "callbacks": result}


def half(cb):
    # One observed free timeline. Never sum overlapping capacity across cores.
    if cb["markers_complete"] is not True or cb["critical_core"] not in (0, 1):
        raise ValueError("missing proof for critical lane geometry")
    intervals = []
    for w in cb["peer_windows"]:
        ack = w["ack"]
        a = bounds(ack, cb, "ack")
        if ack["core"] != 1 or ack["job"] != ack["done"] or ack["bad"] != 0:
            raise ValueError("invalid ACK")
        if cb["critical_core"] == 1:
            # Destination C0: a real wait for THIS job, not a modeled
            # vacancy obtained from total CPU charge or stage time.
            enter, leave = w["wait_start"], w["wait_success"]
            if any(e["core"] != 0 or e["job"] != ack["job"] for e in (enter, leave)):
                raise ValueError("wrong C0 wait actors/job")
            lo = bounds(enter, cb, "wait_start")[1]
            hi = min(a[0], bounds(leave, cb, "wait_success")[0])
        else:
            # Destination C1: same ACK and observed no-poll idle branch,
            # closing on the exact next published job.
            idle, submit = w["idle"], w["submit"]
            if (idle["core"], submit["core"]) != (1, 0):
                raise ValueError("wrong mailbox actors")
            if len({ack["job"], idle["job"], idle["done"]}) != 1 or any(
                x[k] != 0 for x in (ack, idle) for k in ("bad", "poll", "park")):
                raise ValueError("peer not proven idle")
            if submit["job"] != ((ack["job"] + 1) & 0xFFFFFFFF):
                raise ValueError("next submit must close this window")
            lo = max(a[1], bounds(idle, cb, "idle")[1])
            hi = bounds(submit, cb, "submit")[0]
        if hi > lo:
            intervals.append((lo, hi))
    intervals.sort()
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        raise ValueError("overlapping or duplicate peer windows")
    if not cb["tiles"]:
        raise ValueError("missing critical Room observations")
    previous = {}
    previous_end = 0
    ready_to_end = {"0200b8c8": "0200b8cc", "0200b8f4": "0200b8f8", "0200b932": "0200b936"}
    cursor = 0
    credit = 0
    for tile in cb["tiles"]:
        keys = ("ready", "end", "return", "consumer")
        if any(tile[k]["core"] != cb["critical_core"] for k in ("ready", "end", "return")):
            raise ValueError("tile not owned by critical core")
        ready, end, joined, read = (bounds(tile[k], cb, k) for k in keys)
        if ready_to_end[tile["ready"]["pc"]] != tile["end"]["pc"] or ready[0] < previous_end:
            raise ValueError("mismatched callsite or overlapping original Room work")
        previous_end = end[1]
        first, count = map(number, (tile["first"], tile["count"]))
        span = number(tile["span"])
        if count == 0 or first + count > 256 or first != previous.get(span, 0):
            raise ValueError("incomplete or duplicate ordered tile")
        if tile["ready"]["pc"] == "0200b8f4" and count != 1:
            raise ValueError("singleton call has non-singleton count")
        if tile["ready"]["pc"] == "0200b8c8" and count > 8:
            raise ValueError("eight-frame tile exceeds its size")
        previous[span] = first + count
        if not ready[1] < end[0] <= end[1] <= min(joined[0], read[0]):
            raise ValueError("inconsistent Room execution or consumer")
        # Only base tile cost attributable to Room, no estimates for unknown
        # gaps; use upper execution bound for feasibility and lower for credit.
        lower, upper = end[0] - ready[1], end[1] - ready[0]
        overhead = number(tile["handoff_upper_ticks"])
        if overhead == 0:
            raise ValueError("missing bounded transfer/ACK cost")
        duration = upper + overhead
        # Finish by the original synth return / first lane consumer. Debit
        # any delay beyond the earliest original completion from the credit.
        for lo, hi in intervals:
            start = max(lo, cursor, ready[1])
            if start + duration <= min(hi, joined[0], read[0]):
                cursor = start + duration
                credit += max(0, lower - overhead - max(0, cursor - end[0]))
                break
    if previous != {int(k): number(v) for k, v in cb["span_lengths"].items()}:
        raise ValueError("span coverage incomplete")
    return credit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=argparse.FileType())
    p.add_argument("--nearby", type=int, default=20, help="additional worst-ranked callbacks")
    a = p.parse_args()
    try:
        result = score(json.load(a.capture), number(a.nearby))
    except (ValueError, KeyError, TypeError) as e:
        p.exit(2, f"unscorable: {e}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["qualifies_for_probe"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
