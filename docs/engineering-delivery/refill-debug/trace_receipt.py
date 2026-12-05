#!/usr/bin/env python3
"""Bridge legacy scored DMA and route captures to the refill comparison report."""
import argparse
import hashlib
import json
from pathlib import Path

from refill_report import _integer, _validate

ALNK_CYCLES_24MHZ = 512 * 544


def _checked_bytes(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name} digest does not match the scoring receipt")
    return data


def _stage_ticks(raw, symbols_file, start_tick, job_arg):
    symbols = {}
    for line in symbols_file.read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[-1] in ("eng_job_arg", "eng_stage"):
            symbols[fields[-1]] = int(fields[0], 16)
    job, stage = symbols["eng_job_arg"], symbols["eng_stage"]
    if job == stage:
        raise ValueError("ambiguous job/stage symbols")

    previous_tick, starts, values, active = -1, 0, [], False
    for line in raw.decode().splitlines():
        t, addr, width, val = line.split()
        t, addr, width, val = int(t), int(addr, 16), int(width), int(val, 16)
        if t < previous_tick:
            raise ValueError("route trace timestamp reversed")
        previous_tick = t
        if addr == job:
            active = t == start_tick
            if active:
                starts += 1
                if width != 4 or val != job_arg:
                    raise ValueError("job marker does not match selected span")
        elif addr == stage and active:
            if width != 1:
                raise ValueError("invalid mix-stage store width")
            values.append((val, t))
    if starts != 1 or [val for val, _ in values] != list(range(5)):
        raise ValueError("missing or ambiguous complete job marker sequence")
    return values


def _edge_pair(rows, arm_tick, seq):
    if len(rows) < 4:
        raise ValueError("missing DMA witness header or footer")
    hz = _integer(rows[0].get("hz"), "trace clock", 24_000_000)
    if hz % 24_000_000:
        raise ValueError("unsupported tick scaling")
    period = ALNK_CYCLES_24MHZ * (hz // 24_000_000)
    arms = [row for row in rows if row.get("event") == "dma_epoch"]
    if not arms or arms[-1].get("reason") != "arm" or arms[-1].get("tick") != arm_tick:
        raise ValueError("scoring receipt does not identify final arm")
    arm = arms[-1]
    by_seq = {}
    for row in rows[rows.index(arm)+1:-1]:
        if row.get("event") != "dma_edge" or row.get("epoch") != arm["epoch"]:
            raise ValueError("unexpected event in final DMA epoch")
        k = _integer(row.get("seq"), "edge sequence", 1)
        if k != len(by_seq) + 1 or row.get("scheduled_tick") != arm_tick + k * period:
            raise ValueError("edge sequence or cadence gap")
        by_seq[k] = row
    if seq not in by_seq or seq + 1 not in by_seq:
        raise ValueError("missing activating or retirement edge")
    e, retirement = by_seq[seq], by_seq[seq+1]
    for row in (e, retirement):
        if row.get("trace_gap") is not False or row.get("geometry_ok") is not True:
            raise ValueError("trace gap or invalid DMA geometry")
        if row.get("priming") is not False:
            raise ValueError("priming edge is not a refill witness")
    half = _integer(e.get("active_half"), "activated DMA half", 0, 1)
    if retirement.get("retired_half") != half or retirement.get("active_half") != 1 - half:
        raise ValueError("retirement does not describe the previously active half")
    footer = rows[-1]
    if (footer.get("next_scheduled_tick") != arm_tick + (len(by_seq)+1)*period
            or not by_seq[len(by_seq)]["scheduled_tick"] <= footer.get("tick", -1) < footer["next_scheduled_tick"]):
        raise ValueError("final DMA footer inconsistent with cadence")
    return hz, e, retirement


def capture(directory, score_path, match):
    """Create one receipt from a scored capture plus an explicit callback mapping."""
    score = json.loads(score_path.read_text())
    raw = _checked_bytes(directory / "dma.jsonl", score["raw_dma_sha256"])
    route = _checked_bytes(directory / "route.trace", score["trace_sha256"])
    arm = _integer(score.get("arm_tick"), "arm tick", 0)
    seq = _integer(match.get("physical_edge"), "physical edge", 1)
    hz, edge, retirement = _edge_pair([json.loads(line) for line in raw.splitlines()], arm, seq)
    start = _integer(match.get("job_start_tick"), "job start", arm)
    arg = _integer(match.get("job_arg"), "job argument", 0)
    markers = _stage_ticks(route, directory / "symbols", start, arg)
    flip = edge["scheduled_tick"]
    coverage = _integer(edge.get("covered_bytes"), "DMA coverage", 0, 4096)
    flag = retirement.get("retired_active_write")
    if type(flag) is not bool or edge.get("active_fingerprint") is None or retirement.get("retired_fingerprint") is None:
        raise ValueError("missing active-bank retirement evidence")
    late = False
    if coverage:
        observed = _integer(edge.get("observed_tick"), "observed DMA tick", flip)
        last = _integer(edge.get("last_write_tick"), "last refill write", arm, observed)
        late = last >= flip
    receipt = {
        "pair_key": match.get("pair_key"),
        "event_anchor": match.get("event_anchor"),
        "logical_callback": match.get("logical_callback"),
        "physical_edge": seq,
        "capture_complete": True,
        "coverage_at_flip_bytes": coverage,
        "active_bank_write": flag,
        "active_bank_modified": flag or retirement["retired_fingerprint"] != edge["active_fingerprint"],
        "late_refill": late,
        "guard": match.get("guard_at_callback"),
        "stages_ns_from_flip": {
            name: round((tick - flip) * 10**9 / hz)
            for name, tick in [("subspan_start", start), ("mix_complete", markers[-1][1])]
        },
    }
    _validate(receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("score", type=Path)
    parser.add_argument("match", type=Path)
    args = parser.parse_args()
    try:
        result = capture(args.directory, args.score, json.loads(args.match.read_text()))
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
