#!/usr/bin/env python3
"""Run a pinned, short diagnostic inside one owned reservation.

The caller supplies a trusted local phase plan; never accept it from trace output,
an external comment or a candidate's stdout. Use runner as the guest executable
token; this module resolves it only to the hash-verified kit runner. A successful
run is an admitted capture, not permission to run a minute or publish firmware.
"""
import argparse
import contextlib
import json
from pathlib import Path

from fast_screen import _capture_through
from replay_kit import _unique_keys, verify
from replay_layout import reserve, close
from replay_walltime import run_phases


class JobError(ValueError):
    pass


def _runner(kit_dir):
    data = json.loads((kit_dir/"manifest.json").read_text(), object_pairs_hook=_unique_keys)
    return kit_dir / data["common"]["runner"]["name"]


def _verify_artifacts(raw, kit):
    from strict_sram_gate import check_run
    _capture_through(raw, shot_ms=kit["short"]["shot_ms"], edge=kit["short"]["through_edge"])
    for name in ("pcm.raw", "ram"):
        if not (raw/name).is_file() or not (raw/name).stat().st_size:
            raise JobError(f"missing nonempty required output: {name}")
    return check_run(raw, "voice_run_generic")


def _flag(argv, flag):
    values = [arg for arg in argv if arg.startswith(flag + "=")]
    if values:
        raise JobError(f"use {flag} with one separate value")
    if argv.count(flag) != 1 or argv.index(flag) + 1 >= len(argv):
        raise JobError(f"expected one {flag} value")
    return argv[argv.index(flag) + 1]


def execute(root, run_id, owner, kit_sha256, plan_file, output_bytes, reserve_bytes, *,
            kit_check=verify, reserve_run=reserve, close_run=close, phase_runner=run_phases,
            runner_path=_runner, artifact_check=_verify_artifacts):
    root = Path(root)
    if len(kit_sha256) != 64 or any(c not in "0123456789abcdef" for c in kit_sha256):
        raise JobError("kit hash must be a lowercase SHA-256")
    kit_dir = root/"kits"/kit_sha256
    kit = kit_check(kit_dir/"manifest.json", kit_dir)
    if kit.get("manifest_sha256") != kit_sha256:
        raise JobError("kit manifest hash differs from reservation")
    steps = json.loads(Path(plan_file).read_text(), object_pairs_hook=_unique_keys)
    if not isinstance(steps, list) or not steps or any(not isinstance(x, dict) for x in steps):
        raise JobError("plan must be a nonempty list of phase steps")
    guests = [item for item in steps if "guest_playback" in item.get("phases", [])]
    if len(guests) != 1 or steps[-1].get("phases") != ["verification"]:
        raise JobError("one guest stage and a final verification stage are required")
    for step in steps:
        if "cwd" in step or not isinstance(step.get("argv"), list) or not step["argv"]:
            raise JobError("each phase needs argv; the reserved working directory is automatic")
        if type(step.get("timeout")) not in (int, float) or not 0 < step["timeout"] <= 600:
            raise JobError("each phase must have a positive timeout of at most 600 seconds")
    guest = guests[0]
    args = guest["argv"]
    if args[0] != "runner" or not all(isinstance(v,str) for v in args):
        raise JobError("guest phase executable must use the verified runner token")
    if _flag(args, "--shot") != str(kit["short"]["shot_ms"]):
        raise JobError("guest --shot must match the kit's bounded short run")
    if _flag(args, "--mhz") != str(kit["clock_mhz"]):
        raise JobError("guest clock differs from the verified kit")
    guest["argv"] = [str(runner_path(kit_dir)), *args[1:]]
    booking = reserve_run(root, run_id, owner, kit_sha256, output_bytes, reserve_bytes)
    outcome = "blocked"
    try:
        raw = root/booking["raw_dir"]
        logs = root/booking["log_dir"]
        for step in steps:
            step["cwd"] = str(raw)
        guest["env"] = {
            **guest.get("env", {}),
            "FM1_STRICT": "1", "FM1_NO_SKIP": "1",
            "FM1_DNBOX_DMA_TRACE": str(raw/"dma.jsonl"),
            "FM1_DNBOX_PCM": str(raw/"pcm.raw"),
            "FM1_DUMPRAM": str(raw/"ram"),
        }
        with (raw/"run.log").open("x") as log, contextlib.redirect_stderr(log):
            result = phase_runner(steps)
        with (logs/"walltime.json").open("x") as f:
            json.dump(result, f, indent=2)
        if not result["ok"]:
            return {"ok":False,"timing":result,"run_id":run_id}
        admission = artifact_check(raw, kit)
        with (raw/"sram-admission.json").open("x") as f:
            json.dump(admission, f, indent=2)
        outcome = "finished"
        return {"ok":True,"timing":result,"admission":admission,"run_id":run_id}
    finally:
        close_run(root, run_id, owner, outcome)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    for key in ("run-id","owner","kit-sha256"):
        p.add_argument("--" + key, required=True)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--output-bytes",type=int,required=True)
    p.add_argument("--reserve-bytes",type=int,required=True)
    a=p.parse_args()
    try:
        r=execute(a.root.resolve(),a.run_id,a.owner,a.kit_sha256,a.plan,a.output_bytes,a.reserve_bytes)
    except (OSError,ValueError,KeyError,TypeError,ImportError) as exc:
        p.exit(2,f"short replay blocked: {exc}\n")
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0 if r["ok"] else 2


if __name__=="__main__":
    raise SystemExit(main())
