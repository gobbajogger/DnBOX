#!/usr/bin/env python3
"""Compare normalized same-music replay receipts. Does not score raw DMA traces."""
import argparse
import json
from pathlib import Path

BANK_BYTES = 4096
MATCH_KEYS = ("pair_key", "logical_callback", "event_anchor")


def _integer(value, label, minimum=None, maximum=None):
    if (type(value) is not int or (minimum is not None and value < minimum)
            or (maximum is not None and value > maximum)):
        raise ValueError(f"invalid {label}: {value!r}")
    return value


def _validate(row):
    if not isinstance(row, dict):
        raise ValueError("receipt must be an object")
    for key in ("pair_key", "event_anchor"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"missing {key}")
    _integer(row.get("logical_callback"), "logical_callback", 0)
    _integer(row.get("physical_edge"), "physical_edge", 0)
    for key in ("capture_complete", "guard"):
        if type(row.get(key)) is not bool:
            raise ValueError(f"invalid {key}")
    if row["capture_complete"]:
        _integer(row.get("coverage_at_flip_bytes"), "coverage_at_flip_bytes", 0, BANK_BYTES)
        if type(row.get("active_bank_write")) is not bool:
            raise ValueError("invalid active_bank_write")
        for key in ("late_refill", "active_bank_modified"):
            if key in row and type(row[key]) is not bool:
                raise ValueError(f"invalid {key}")
    stages = row.get("stages_ns_from_flip")
    if not isinstance(stages, dict):
        raise ValueError("missing stages_ns_from_flip object")
    for stage, timestamp in stages.items():
        if not isinstance(stage, str) or not stage.strip():
            raise ValueError("invalid stage name")
        _integer(timestamp, f"stage {stage} timestamp")


def _observation(row):
    if not row["capture_complete"]:
        return "insufficient_evidence", None
    missing = BANK_BYTES - row["coverage_at_flip_bytes"]
    if row["active_bank_write"]:
        return ("incomplete_then_active_write" if missing else "active_bank_write"), missing
    if row.get("active_bank_modified"):
        return ("incomplete_then_active_modification" if missing else "active_bank_modified"), missing
    if missing:
        return "incomplete", missing
    if row.get("late_refill"):
        return "late_refill", missing
    return "complete_no_active_write", missing


def compare(control, candidate):
    """Join by accepted workload and callback, never by physical flip number."""
    for row in (control, candidate):
        _validate(row)
    for key in MATCH_KEYS:
        if control[key] != candidate[key]:
            raise ValueError(f"unmatched {key}")
    left, right = (row["stages_ns_from_flip"] for row in (control, candidate))
    observation, missing = _observation(candidate)
    control_observation, control_missing = _observation(control)
    # Relative timestamps compare the reported flip margins; this does not
    # attribute elapsed time to a core, stall, IRQ, or preceding wait.
    return {
        "logical_callback": control["logical_callback"],
        "event_anchor": control["event_anchor"],
        "physical_edges": [control["physical_edge"], candidate["physical_edge"]],
        "control_observation": control_observation,
        "control_missing_bytes": control_missing,
        "observation": observation,
        "candidate_missing_bytes": missing,
        "guard": {"control": control["guard"], "candidate": candidate["guard"]},
        "late_refill": {key: row.get("late_refill") if row["capture_complete"] else None
                        for key, row in (("control", control), ("candidate", candidate))},
        "active_bank_modified": {key: row.get("active_bank_modified") if row["capture_complete"] else None
                                 for key, row in (("control", control), ("candidate", candidate))},
        "stage_delta_ns": {key: right[key] - left[key] for key in sorted(left.keys() & right.keys())},
        "unpaired_stages": sorted(left.keys() ^ right.keys()),
        "cause": "not established",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="JSON object with control and candidate receipts")
    args = parser.parse_args()
    try:
        pair = json.loads(args.pair.read_text())
        result = compare(pair["control"], pair["candidate"])
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
