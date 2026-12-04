#!/usr/bin/env python3
"""Bind the archive, immutable test kit, and short-replay minute gate."""
import argparse
import hashlib
import json
from pathlib import Path

from replay_kit import KitError, _unique_keys, digest, verify


class GateError(ValueError):
    """Insufficient or mismatched evidence to move to the next step."""


def prepare(kit_path, artifact_root, source_root, patch, brief, *,
            kit_check=verify, archive_check=None):
    kit = kit_check(kit_path, artifact_root)
    if archive_check is None:
        from optimization_preflight import preflight as archive_check
    brief_data = json.loads(Path(brief).read_bytes(), object_pairs_hook=_unique_keys)
    raw_patch = Path(patch).read_bytes()
    review = archive_check(raw_patch.decode("utf-8"), brief_data, source_root)
    return {
        "ready_for_review": review["decision"] == "ready_for_review",
        "kit": kit,
        "patch_sha256": hashlib.sha256(raw_patch).hexdigest(),
        "archive_preflight": review,
        "authorize_minute": False,
    }


def _capture_through(path, *, shot_ms, edge):
    """Check actual guest duration and required physical edge, not requested options."""
    with (path / "dma.jsonl").open("r", encoding="utf-8") as stream:
        header = json.loads(stream.readline(), object_pairs_hook=_unique_keys)
        hz = header.get("hz")
        if header.get("event") != "dma_witness" or type(hz) != int or hz <= 0:
            raise GateError("invalid short DMA clock")
        found = 0
        last = None
        for count, line in enumerate(stream, 1):
            if count > 5000:
                raise GateError("short trace exceeds maximum record count")
            last = json.loads(line, object_pairs_hook=_unique_keys)
            if last.get("event") == "dma_edge" and last.get("seq") == edge:
                found += 1
        if found != 1:
            raise GateError("short capture missing unique target edge")
        end = last.get("tick") if last and last.get("event") == "dma_end" else None
        if type(end) != int or abs(end * 1000 - shot_ms * hz) > hz:
            raise GateError("short capture shot duration differs from pinned kit")


def qualify_minute(kit_path, artifact_root, replay_manifest, *,
                   kit_check=verify, verdict_check=None):
    kit = kit_check(kit_path, artifact_root)
    replay_manifest = Path(replay_manifest)
    m = json.loads(replay_manifest.read_bytes(), object_pairs_hook=_unique_keys)
    try:
        if m["model"] != kit["model"] or (
            m["effective_pins"]["kit_manifest_sha256"] != kit["manifest_sha256"]
        ):
            raise GateError("short comparison is not bound to the verified kit")
        if set(m["orders"]) != {"forward", "mirror"}:
            raise GateError("short comparison must include both placements")
        artifacts = kit["short"]["artifacts"]
        for order in ("forward", "mirror"):
            row = m["orders"][order]
            if (
                row["project_sha256"] != artifacts[order + "_project"]
                or row["tapes_sha256"]["midi"] != artifacts[order + "_midi"]
                or row["tapes_sha256"]["transport"] != kit["common"]["transport"]
            ):
                raise GateError(f"{order} input mismatch against pinned kit")
            baseline = artifacts.get(order + "_staged_firmware", kit["common"]["firmware"])
            if m["firmware"]["baseline"] != baseline:
                raise GateError(f"{order} baseline firmware mismatch against pinned kit")
            for arm in ("baseline", "candidate"):
                capture = replay_manifest.parent / row[arm]["run"]
                _capture_through(capture, shot_ms=kit["short"]["shot_ms"],
                                 edge=kit["short"]["through_edge"])
    except (KeyError, TypeError) as exc:
        raise GateError("missing pinned short-comparison fields") from exc
    if verdict_check is None:
        from fast_replay_verdict import evaluate as verdict_check
    receipt = verdict_check(replay_manifest)
    return {
        "kit_manifest_sha256": kit["manifest_sha256"],
        "short_replay_manifest_sha256": digest(replay_manifest),
        "short_verdict": receipt,
        "authorize_minute": receipt.get("status") == "pass" and receipt.get("authorize_minute") is True,
        "zero_dropout_release": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    phases = parser.add_subparsers(dest="phase", required=True)
    for name in ("prepare", "minute"):
        step = phases.add_parser(name)
        step.add_argument("--kit", type=Path, required=True)
        step.add_argument("--inputs", type=Path, required=True)
        if name == "prepare":
            for key in ("source-root", "patch", "brief"):
                step.add_argument("--" + key, type=Path, required=True)
        else:
            step.add_argument("--replay-manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.phase == "prepare":
            result = prepare(args.kit, args.inputs, args.source_root, args.patch, args.brief)
            ok = result["ready_for_review"]
        else:
            result = qualify_minute(args.kit, args.inputs, args.replay_manifest)
            ok = result["authorize_minute"]
    except (GateError, KitError, ValueError, OSError, ImportError) as exc:
        print(json.dumps({"status":"blocked", "reason": str(exc), "authorize_minute":False}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
