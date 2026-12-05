#!/usr/bin/env python3
"""Fail-closed short replay gate. Usage: fast_replay_verdict.py MANIFEST.json.

Field contract (schema 1; all paths relative to the manifest, or absolute):
  model: nonempty string; effective_pins: nonempty observed configuration object;
  firmware: {baseline: SHA256, candidate: SHA256}; observer_sha256: SHA256;
  expected_entry: voice_run_generic; window: {start_frame: 0, stop_frame: N};
  orders: exactly forward and mirror, each containing:
    project_sha256, tapes_sha256: {midi: SHA256, transport: SHA256},
    baseline/candidate: {run: saved capture directory, receipt: FILE},
    audio: FILE, callbacks: FILE. FILE is {path: JSON path, sha256: SHA256}.

Scored receipt: {identity: {orientation, model, effective_pins, firmware_sha256,
  observer_sha256, project_sha256, tapes_sha256, window}, score: the unchanged
  score_sram_baseline.score(run) result, artifacts: {name: SHA256}}.
Required artifacts: ram, symbols, dma.jsonl, pcm.raw, run.log,
  sram-admission.json, inputs.sha, replay-identity.json. Every inputs.sha entry is
  rehashed too and must include firmware, observer, project and both tapes.
  replay-identity.json is a retained native effective identity record equal to
  identity, including orientation (forward or mirror). Its digest is required.
  Both orientations must use distinct projects/MIDI and four distinct captures.
The identity is the native observer's effective identity, not requested settings.
The caller must retain that native evidence; this gate does not infer hardware
identity from PCM. Hashes establish artifact binding, not witness authenticity.

Audio witness: {schema: 1, window, pcm_sha256: [baseline, candidate],
  method: "native-waveform-v1", equivalent: bool,
  clean_frame_ranges: [[start, stop], ...]}.
This is a structured native waveform verdict over the exact full window;
exporter exit status is never used. Clean ranges are independently checked for
bit-exact, non-silent stereo s16 PCM, and must precede either run's first miss.

Callback witness: {schema: 1, window, pcm_sha256: [baseline, candidate], rows:
  [{logical_callback: nonnegative int, event_anchor: accepted workload identity,
    frame: int, baseline: {service_ns: int, coverage_bytes: int},
    candidate: {service_ns: int, coverage_bytes: int}}]}
  Each role also requires entry_line, exit_line (1-based run.log lines) and
  physical_edge. Only native diag core2_xip/core2_xip_ret on Core 1 is supported;
  service_ns and coverage_bytes are independently recomputed. event_anchor is
  SHA256 of the entry sequence-state snapshot (diag field 18, zero-based).
  Every recorded Core1 worker entry and return must appear exactly once. For
  coverage-based gain each role also needs refill_span: {entry_line, exit_line}
  selecting the enclosing native Core0 sub_xip/sub_xip_ret callback. All DMA
  writes must occur inside that callback and finish before its mapped deadline.
  Edge coverage alone earns no causal credit.
logical_callback must equal native frame//256. Rows are native matched callback
witnesses: service_ns is measured callback service duration (not global tick delta); event_anchor binds accepted event
index/time/payload and workload state. Only callbacks before the first failed
DMA edge in either run earn speed credit. Physical flip IDs or changed IDs
following a miss never earn credit. This reports callback evidence, not a CPU
root-cause claim. Coverage must be witnessed at that callback's retiring edge.

Neutral orders are allowed; a verified service improvement plus lower peak, or
verified coverage improvement plus fewer misses, is required in at least one
order. Every count, peak, and matched callback must avoid regression in both.
A short pass authorizes a minute test only. zero_dropout_release is always false:
release requires a separate full-duration gate, not this short screening tool.

Dependencies: existing score_sram_baseline, strict_sram_gate and dma_score on
PYTHONPATH (or installed alongside this file). Standard library only. No replay,
subprocess, firmware writes, or emulator launch. Exit 0 pass, 1 valid failure,
2 missing/inconsistent proof. No filenames or raw capture contents in output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

ARTIFACTS = {"ram", "symbols", "dma.jsonl", "pcm.raw", "run.log", "sram-admission.json", "inputs.sha", "replay-identity.json"}
PROOF_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, ImportError,
                struct.error, AttributeError, OverflowError, StopIteration)
COUNTS = ("xruns", "load_guard", "dma_incomplete_refills", "dma_late_refills", "dma_modified_active_banks", "dma_failed_edge_count")


class MissingProof(ValueError):
    """A diagnostic that contains only public-safe fixed text."""


def require(condition, message):
    if not condition:
        raise MissingProof(message)


def integer(value, minimum=0):
    require(type(value) is int and value >= minimum, "invalid integer evidence")
    return value


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "invalid SHA256")
    return value


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(), object_pairs_hook=no_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON value")))


def resolve(root, value):
    require(isinstance(value, str) and bool(value.strip()), "missing artifact path")
    return root / value


def witness(root, spec):
    path = resolve(root, spec["path"])
    require(digest(path) == sha(spec["sha256"]), "witness digest mismatch")
    return read_json(path)


def scored(root, spec, identity, entry):
    # Lazy import keeps malformed/legacy manifests reportable without dependencies.
    from score_sram_baseline import score
    from strict_sram_gate import check_run
    run = resolve(root, spec["run"])
    receipt = witness(root, spec["receipt"])
    require(json.dumps(receipt["identity"], sort_keys=True) == json.dumps(identity, sort_keys=True), "effective replay identity mismatch")
    require(isinstance(receipt["artifacts"], dict), "invalid captured artifact bindings")
    require(ARTIFACTS <= receipt["artifacts"].keys(), "missing captured artifact binding")
    observed = read_json(run/"replay-identity.json")
    require(json.dumps(observed, sort_keys=True) == json.dumps(identity, sort_keys=True),
            "effective native identity mismatch")
    for name in ARTIFACTS:
        require(digest(run/name) == sha(receipt["artifacts"][name]), "capture digest mismatch")
    input_hashes = set()
    for line in (run/"inputs.sha").read_text().splitlines():
        wanted, name = line.split(maxsplit=1)
        require(digest(run/name) == sha(wanted), "input digest mismatch")
        input_hashes.add(wanted)
    require({identity["firmware_sha256"], identity["observer_sha256"], identity["project_sha256"],
             *identity["tapes_sha256"].values()} <= input_hashes, "replay identities not bound to captured inputs")
    require(check_run(run, entry) == receipt["score"]["admission"], "expected path admission mismatch")
    live = score(run)
    require(live == receipt["score"], "stale scored receipt")
    for key in ("peak_us", "xruns", "load_guard"):
        integer(live[key])
    for key in COUNTS[2:]:
        integer(live["dma"][key])
    pcm = (run/"pcm.raw").read_bytes()
    return live, pcm, run


def bound_witness(root, spec, window, hashes):
    data = witness(root, spec)
    require(type(data["schema"]) is int and data["schema"] == 1, "unsupported witness schema")
    require(data["window"] == window and data["pcm_sha256"] == hashes, "witness window or PCM mismatch")
    return data


def callback_span(run, spec, anchor, frame):
    """Recheck native Core 1 subcallback entry/return and service counters."""
    lines = (run/"run.log").read_text().splitlines()
    start, stop = integer(spec["entry_line"], 1), integer(spec["exit_line"], 1)
    require(start < stop <= len(lines), "incomplete native callback span")
    entry, end = (lines[n-1].split() for n in (start, stop))
    require(len(entry) >= 19 and len(end) >= 19 and entry[:2] == ["diag", "core2_xip"]
            and end[:2] == ["diag", "core2_xip_ret"] and entry[3] == end[3] == "1",
            "not a measured Core 1 subcallback")
    require(entry[6] == end[6] and entry[5] == end[4], "unmatched callback return")
    # Nested/multiple subcallback entries cannot be paired by selecting endpoints.
    require(not any(l.startswith("diag core2_xip ") or l.startswith("diag core2_xip_ret ")
                    for l in lines[start:stop-1]), "ambiguous native callback span")
    raw = bytes.fromhex(entry[14])
    raw_end = bytes.fromhex(end[14])
    require(len(raw) == len(raw_end) == 4 and struct.unpack("<I", raw)[0] == frame,
            "callback frame mismatch")
    require(hashlib.sha256(bytes.fromhex(entry[18])).hexdigest() == anchor,
            "accepted workload state does not match callback anchor")
    ticks = (int(end[11]) + int(end[13])) - (int(entry[11]) + int(entry[13]))
    require(ticks > 0 and int(end[2]) >= int(entry[2]), "invalid native callback duration")
    dma = [json.loads(l) for l in (run/"dma.jsonl").read_text().splitlines()]
    hz = integer(dma[0]["hz"], 1)
    edge = integer(spec["physical_edge"], 1)
    found = [e for e in dma if e.get("event") == "dma_edge" and e["seq"] == edge]
    require(len(found) == 1 and not found[0]["priming"], "callback lacks scored DMA edge")
    prior = [e for e in dma if e.get("event") == "dma_edge" and e["seq"] == edge-1]
    require(len(prior) == 1 and prior[0]["observed_tick"] <= int(entry[2]) < found[0]["scheduled_tick"],
            "callback mapped to wrong DMA deadline")
    return round(ticks * 1_000_000_000 / hz), integer(found[0]["covered_bytes"]), struct.unpack("<I", raw_end)[0]


def refill_attribution(run, spec, anchor, frame):
    """Require the full Core0 audio subcallback to contain every refill write."""
    if "refill_span" not in spec:
        return False
    lines = (run/"run.log").read_text().splitlines()
    span = spec["refill_span"]
    start, stop = integer(span["entry_line"], 1), integer(span["exit_line"], 1)
    require(start < stop <= len(lines), "incomplete native refill callback")
    entry, end = (lines[n-1].split() for n in (start, stop))
    require(len(entry) >= 19 and len(end) >= 19 and entry[:2] == ["diag", "sub_xip"]
            and end[:2] == ["diag", "sub_xip_ret"] and entry[3] == end[3] == "0"
            and entry[6] == end[6] and entry[5] == end[4], "unmatched native refill callback")
    require(not any(l.startswith("diag sub_xip ") or l.startswith("diag sub_xip_ret ")
                    for l in lines[start:stop-1]), "ambiguous native refill callback")
    require(struct.unpack("<I", bytes.fromhex(entry[14]))[0] == frame
            and hashlib.sha256(bytes.fromhex(entry[18])).hexdigest() == anchor,
            "refill callback workload mismatch")
    require(start < spec["entry_line"] < spec["exit_line"] < stop,
            "refill callback does not enclose measured worker")
    dma = [json.loads(l) for l in (run/"dma.jsonl").read_text().splitlines()]
    edge = next(e for e in dma if e.get("event") == "dma_edge" and e["seq"] == spec["physical_edge"])
    # Edge-wide coverage alone is not callback causality. The native full audio
    # callback must enclose the entire observed write interval and meet its flip.
    require(edge["covered_bytes"] > 0 and int(entry[2]) <= edge["first_write_tick"]
            <= edge["last_write_tick"] <= int(end[2]) <= edge["scheduled_tick"],
            "DMA writes not contained in native refill callback")
    return True


def require_complete_callbacks(paths, rows):
    """Do not allow a witness to omit recorded regressions or dangling spans."""
    for role, path in zip(("baseline", "candidate"), paths):
        lines = (path/"run.log").read_text().splitlines()
        entries = {n for n,l in enumerate(lines,1) if l.startswith("diag core2_xip ")}
        exits = {n for n,l in enumerate(lines,1) if l.startswith("diag core2_xip_ret ")}
        selected_entries = [integer(row[role]["entry_line"],1) for row in rows]
        selected_exits = [integer(row[role]["exit_line"],1) for row in rows]
        require(len(set(selected_entries)) == len(rows) == len(set(selected_exits))
                and set(selected_entries) == entries and set(selected_exits) == exits,
                "callback witness does not cover every recorded native worker span")


def compare_order(root, manifest, pair, orientation):
    identity = {key: manifest[key] for key in ("model", "effective_pins", "observer_sha256", "window")}
    identity.update(orientation=orientation, project_sha256=sha(pair["project_sha256"]), tapes_sha256=pair["tapes_sha256"])
    require(set(pair["tapes_sha256"]) == {"midi", "transport"}, "missing tape identity")
    for value in pair["tapes_sha256"].values():
        sha(value)
    runs = []
    paths = []
    pcms = []
    for role in ("baseline", "candidate"):
        expected = dict(identity, firmware_sha256=sha(manifest["firmware"][role]))
        run, pcm, capture_path = scored(root, pair[role], expected, manifest["expected_entry"])
        require(len(pcm)//4 == manifest["window"]["stop_frame"], "capture does not match exact window")
        runs.append(run)
        paths.append(capture_path)
        pcms.append(pcm)
    hashes = [hashlib.sha256(p).hexdigest() for p in pcms]
    first_miss = min([(r["dma"]["dma_first_failed_edge"]-1)*512 for r in runs
                      if r["dma"]["dma_first_failed_edge"] is not None] + [manifest["window"]["stop_frame"]])
    audio = bound_witness(root, pair["audio"], manifest["window"], hashes)
    require(type(audio["equivalent"]) is bool and audio["method"] == "native-waveform-v1", "missing native audio equivalence verdict")
    ranges = audio["clean_frame_ranges"]
    require(isinstance(ranges, list) and ranges, "no clean PCM evidence")
    clean = True
    previous = -1
    for bounds in ranges:
        require(isinstance(bounds, list) and len(bounds) == 2, "invalid clean PCM range")
        start, stop = [integer(x) for x in bounds]
        require(previous <= start < stop <= first_miss, "clean PCM outside pre-miss window")
        previous = stop
        left, right = [p[start*4:stop*4] for p in pcms]
        require(any(left) and any(right), "silent clean PCM cannot establish equivalence")
        clean &= left == right
    callbacks = bound_witness(root, pair["callbacks"], manifest["window"], hashes)
    require(isinstance(callbacks["rows"], list) and callbacks["rows"], "missing matched callback evidence")
    require_complete_callbacks(paths, callbacks["rows"])
    speed_gain = coverage_gain = False
    regression = False
    seen = set()
    deltas = []
    eligible = 0
    for row in callbacks["rows"]:
        logical = integer(row["logical_callback"])
        require(logical not in seen, "duplicate matched callback")
        seen.add(logical)
        require(isinstance(row["event_anchor"], str) and bool(row["event_anchor"].strip()), "missing accepted callback anchor")
        frame = integer(row["frame"])
        require(frame % 256 == 0 and logical == frame//256, "logical callback does not match native frame")
        require(frame < manifest["window"]["stop_frame"], "callback outside window")
        values = []
        native = []
        attributed = []
        for role, capture_path in zip(("baseline", "candidate"), paths):
            native.append(callback_span(capture_path, row[role], row["event_anchor"], frame))
            attributed.append(refill_attribution(capture_path, row[role], row["event_anchor"], frame))
            service = integer(row[role]["service_ns"], 1)
            coverage = integer(row[role]["coverage_bytes"])
            require(coverage <= 4096, "invalid callback coverage")
            require((service, coverage) == native[-1][:2], "callback assertion differs from native witness")
            values.append((service, coverage))
        service_delta = values[1][0]-values[0][0]
        coverage_delta = values[1][1]-values[0][1]
        regression |= service_delta > 0 or coverage_delta < 0
        pre_miss = frame < first_miss and all(n[2] <= first_miss for n in native)
        if pre_miss:
            eligible += 1
            speed_gain |= service_delta < 0
            coverage_gain |= coverage_delta > 0 and all(attributed)
        deltas.append({"logical_callback": logical, "pre_miss": pre_miss,
                       "service_ns": service_delta, "coverage_bytes": coverage_delta, "refill_attributed":all(attributed)})
    require(eligible, "no pre-miss matched callback evidence; post-miss IDs earn no credit")
    metrics = []
    for run in runs:
        metrics.append(dict(peak_us=run["peak_us"], xruns=run["xruns"], load_guard=run["load_guard"],
                            **{k:run["dma"][k] for k in COUNTS[2:]}))
    delta = {k:metrics[1][k]-metrics[0][k] for k in metrics[0]}
    regression |= any(v > 0 for v in delta.values())
    gain = (delta["peak_us"] < 0 and speed_gain) or (delta["dma_failed_edge_count"] < 0 and coverage_gain)
    require(not (delta["dma_failed_edge_count"] < 0 and not coverage_gain and not gain),
            "missed-refill gain lacks native causal proof")
    failures = []
    if regression:
        failures.append("credible regression")
    if not audio["equivalent"] or not clean:
        failures.append("audio equivalence failed")
    return {"deltas":delta, "clean_pcm":"exact" if clean else "different",
            "audio_equivalent":audio["equivalent"], "callback_deltas":deltas,
            "callback_causality":"matched pre-miss service/coverage witness; CPU root cause not established",
            "verified_gain":bool(gain), "failures":failures,
            "candidate_zero_dropout":all(metrics[1][k] == 0 for k in COUNTS) and metrics[1]["peak_us"] <= 10809}


def evaluate(path):
    """Return a public-safe verdict; missing proof dominates authorization."""
    result = {"status":"missing_proof", "authorize_minute":False, "zero_dropout_release":False,
              "orders":{}, "missing_proof":[], "failures":[]}
    try:
        path = Path(path)
        m = read_json(path)
        require(type(m["schema"]) is int and m["schema"] == 1, "unsupported manifest schema")
        require(isinstance(m["model"], str) and bool(m["model"].strip()), "missing model")
        require(isinstance(m["effective_pins"], dict) and bool(m["effective_pins"]), "missing effective pins")
        sha(m["observer_sha256"])
        require(set(m["firmware"]) == {"baseline", "candidate"}, "missing firmware identity")
        require(m["expected_entry"] == "voice_run_generic", "unsupported expected path admission")
        require(set(m["window"]) == {"start_frame", "stop_frame"} and type(m["window"]["start_frame"]) is int
                and m["window"]["start_frame"] == 0, "window must start at captured frame zero")
        integer(m["window"]["stop_frame"], 1)
        require(set(m["orders"]) == {"forward", "mirror"}, "both orientations required")
        forward, mirror = (m["orders"][o] for o in ("forward", "mirror"))
        require(forward["project_sha256"] != mirror["project_sha256"]
                and forward["tapes_sha256"]["midi"] != mirror["tapes_sha256"]["midi"],
                "orientations must have distinct native project and MIDI identities")
        capture_paths = [resolve(path.parent, m["orders"][o][r]["run"]).resolve()
                         for o in ("forward", "mirror") for r in ("baseline", "candidate")]
        require(len(set(capture_paths)) == 4, "reused paired capture")
        for order in ("forward", "mirror"):
            try:
                result["orders"][order] = compare_order(path.parent, m, m["orders"][order], order)
            except PROOF_ERRORS as exc:
                # Avoid publishing paths, capture data or untrusted exception text.
                result["missing_proof"].append(order + ": " + safe_reason(exc))
        for order, row in result["orders"].items():
            result["failures"].extend(order + ": " + x for x in row["failures"])
        if not result["missing_proof"]:
            result["status"] = "fail" if result["failures"] else "pass"
            if not any(row["verified_gain"] for row in result["orders"].values()):
                result["status"] = "fail"
                result["failures"].append("no verified speed or missed-refill gain")
            result["authorize_minute"] = result["status"] == "pass"
    except PROOF_ERRORS as exc:
        result["missing_proof"].append("manifest: " + safe_reason(exc))
    return result


def safe_reason(exc):
    # ValueErrors raised here/scorers carry diagnostics, but may embed symbols or
    # paths from external files. A stable category preserves the public boundary.
    if isinstance(exc, MissingProof):
        return str(exc)
    return {OSError:"artifact unavailable", KeyError:"required field absent", TypeError:"invalid field type",
            IndexError:"incomplete evidence", ImportError:"scorer dependency unavailable"}.get(type(exc), "invalid or inconsistent evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    result = evaluate(args.manifest)
    print(json.dumps(result, indent=2, sort_keys=True))
    return {"pass":0,"fail":1,"missing_proof":2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
