#!/usr/bin/env python3
"""Fail closed on any missing/duplicate/stale/failing DnBOX case receipt."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

DIRECT_WITNESS_CLOCK_HZ = 2_880_000_000  # 360 MHz, 8 witness ticks per cycle

def key(row):
    return row["case"], row["model"]

LOAD_CASES = {
    "p827-827-idle-b": "s1-twin-selected-idle-b",
    "p627-wet-chi": "s1-627-wet-chicago",
    "held-827-827": "s1-twin-held-827",
    "held-827-827-long-phase5": "s1-twin-held-827",
}


def profiled_load_ok(evidence, profile, programs):
    if not isinstance(evidence, dict) or evidence.get("load_verified") is not True:
        return False
    lanes = evidence.get("lanes")
    if not isinstance(lanes, list) or len(lanes) != 2:
        return False
    idle_b = profile == "s1-twin-selected-idle-b"
    dual = profile == "s1-twin-held-827"
    if not (idle_b or dual or profile == "s1-627-wet-chicago"):
        return False
    for i, lane in enumerate(lanes):
        if not isinstance(lane, dict):
            return False
        if i == 1 and not (idle_b or dual):
            if type(lane.get("kind")) is not int or lane["kind"] != 0:
                return False
            if type(lane.get("status")) is not int or lane["status"] != 1:
                return False
            continue
        roots = [48,52,55,59,62,65] if i == 0 or dual else []
        if lane.get("roots") != roots:
            return False
        for field, want in (("kind",2),("status",1),("program",programs[i]),
                            ("arp_on",0),("active_voices",len(roots))):
            if type(lane.get(field)) is not int or lane[field] != want:
                return False
        for field in ("room_on","room_mix","delay_on","delay_mix","pool_bytes"):
            value = lane.get(field)
            if type(value) not in (int, float) or not (0 < value <= 2147483647):
                return False
    peaks = evidence.get("peak_909_808_A_B_BREAK")
    if not isinstance(peaks, list) or len(peaks) != 5 or any(type(x) is not int or x < 0 for x in peaks):
        return False
    return (all(peaks[i] > 0 for i in (0,1,2,4)) and (peaks[3] == 0 if idle_b else peaks[3] > 0)
            and evidence.get("triggered_909_808") == [11,11] and evidence.get("loops") == 5)

def audit(cases, pins, data):
    expected = {key(row): row for row in cases}
    if len(cases) != len(expected):
        raise ValueError("duplicate workload in manifest")
    seen = Counter(key(r) for r in data)
    rejected = []
    for k in sorted(expected.keys() - seen.keys()):
        rejected.append((*k,"missing"))
    for k in sorted(seen.keys() - expected.keys()):
        rejected.append((*k,"not in manifest"))
    for row in data:
        k = key(row)
        want = expected.get(k)
        if not want:
            continue
        problems = []
        if seen[k] != 1:
            problems.append("duplicate")
        for field in ("duration_ms","phase_ms"):
            if row.get(field) != want[field]:
                problems.append(field)
        checks = {
            "elf_sha256": pins["elf_sha256_by_model"].get(k[1]),
            "runner_sha256": pins["runner_sha256"],
            "fixture_sha256": pins["fixture_sha256_by_case"].get(k[0]),
        }
        for field, value in checks.items():
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) or row.get(field) != value:
                problems.append(field)
        hz, end = row.get("witness_clock_hz"), row.get("witness_end_tick")
        if type(hz) is not int or hz != DIRECT_WITNESS_CLOCK_HZ or type(end) is not int or 1000*end < want["duration_ms"]*hz:
            problems.append("truncated witness")
        if row.get("load_verified") is not True:
            problems.append("load")
        profile = want.get("load_profile", LOAD_CASES.get(want["case"]))
        if profile and not profiled_load_ok(row.get("load_evidence"), profile, want["programs"]):
            problems.append(profile + " load evidence")
        if row.get("dma_refill_verified") is not True:
            problems.append("dma verification")
        if type(row.get("dma_scored_halves")) is not int or row["dma_scored_halves"] < want["min_dma_scored_halves"]:
            problems.append("dma coverage")
        for field in ("dma_failed_edge_count","firmware_xruns","guard_activations"):
            if type(row.get(field)) is not int or row[field] != 0:
                problems.append(field)
        if type(row.get("peak_us")) is not int or not 0 < row["peak_us"] <= 10809:
            problems.append("peak_us")
        if problems:
            rejected.append((*k, ", ".join(problems)))
    return sorted(set(rejected))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("pins",type=Path)
    p.add_argument("receipts",type=Path)
    p.add_argument("--audio-pins", type=Path, help="trusted per-case/model native references for release evaluation")
    a = p.parse_args()
    b = a.manifest.read_bytes()
    cases = json.loads(b)
    pins = json.loads(a.pins.read_text())
    if hashlib.sha256(b).hexdigest() != pins["manifest_sha256"]:
        raise SystemExit("pins refer to a different workload manifest")
    rows = [json.loads(l) for l in a.receipts.read_text().splitlines() if l]
    failed = audit(cases,pins,rows)
    mode = "performance-only"
    if a.audio_pins:
        from audio_parity import release_audio_failures
        audio_pins = json.loads(a.audio_pins.read_text())
        if audio_pins.get("manifest_sha256") != pins["manifest_sha256"]:
            raise SystemExit("audio pins refer to a different workload manifest")
        mode = "performance-plus-audio-receipts"
        failed = sorted(set(failed + release_audio_failures(cases, rows, audio_pins.get("references"))))
    print(json.dumps(dict(mode=mode,expected=len(cases),received=len(rows),problems=failed),indent=2))
    raise SystemExit(bool(failed))
