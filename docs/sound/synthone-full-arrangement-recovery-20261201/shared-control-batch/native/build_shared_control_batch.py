"""Prepare/build the pinned permanent-S1 experiment; no guest launch.

--prepare-only records an immutable command plan without invoking the compiler.
Run a build only after the coordinator releases the exclusive native window.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

R = Path(__file__).resolve().parent
SOURCE = R.parent / "shared-control-batch-native-source"
BASE = "65658f6c24946fa7a64aa8882e9b87694a348eb2"
HEAD = None
FLAGS_SHA = "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"
DSP = "docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def artifact(path):
    path = Path(path)
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def git(*args):
    return subprocess.check_output(["git", "-C", str(SOURCE), *args], text=True).strip()


def source_identity():
    value = {"commit": git("rev-parse", "HEAD"),
             "tree": git("rev-parse", "HEAD^{tree}"),
             "status": git("status", "--porcelain", "--untracked-files=normal")}
    if value["commit"] != HEAD or value["status"]:
        raise ValueError("Candidate source is not exact and clean: " + json.dumps(value))
    if git("merge-base", BASE, HEAD) != BASE:
        raise ValueError("Candidate does not descend from the exact 65658f6c guarded shared-control baseline")
    allowed = {"firmware/src/dsp/s1c/s1c.c"}
    changed = set(git("diff", "--name-only", BASE, HEAD).splitlines())
    if not changed <= allowed:
        raise ValueError("Candidate contains unrelated changes: " + repr(sorted(changed - allowed)))
    assert changed == allowed
    assert sha(SOURCE / "firmware/src/dsp/fastmath.h") == "33a89cae468154c60292de7dc377e48432b290a7b4a028de51e900b221c38d01"
    assert sha(SOURCE / "firmware/src/dsp/s1c/s1c.c") == "c2e1516b4bf6f121027217477583f202b286a47c8fb92971b75d0f6be2736e74"
    assert sha(SOURCE / "firmware/src/dsp/s1c/s1u.c") == "8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f"
    value["changed_from_base"] = sorted(changed)
    value["subtrees"] = {path: git("rev-parse", "HEAD:" + path) for path in
                         ["firmware", "tools", "assets", "ble",
                          "experiments/original_synth", "experiments/wobble"]}
    return value


def run_logged(command, log, env):
    started = time.monotonic()
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=SOURCE, env=env,
                                stdout=stream, stderr=subprocess.STDOUT)
    return {"command": command, "cwd": str(SOURCE), "returncode": result.returncode,
            "seconds": round(time.monotonic() - started, 3), "log": artifact(log),
            "summary": [line for line in log.read_text(errors="replace").splitlines()
                        if any(marker in line for marker in
                               ("XIP free:", "pool ", "RAM .data", "XDATA:", "FITTAB:",
                                "app      ", "package  ", "loader:", "error:", "ERROR",
                                "overflow", "Permanent code", "Pool margin"))]}


def main():
    global HEAD
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=["elite", "pro"])
    parser.add_argument("--commit", required=True, help="exact clean candidate commit")
    parser.add_argument("--profile", help="fresh dedicated profile; default recovery-shared-control-batch-MODEL")
    parser.add_argument("--prepare-only", action="store_true", help="write command/input plan without compilation")
    args = parser.parse_args()
    HEAD = args.commit
    before = source_identity()
    assert sha(R / "nightly-direct-flags.txt") == FLAGS_SHA
    spec = importlib.util.spec_from_file_location(
        "recovery_native_probe", SOURCE / "tools/native_nightly_build_probe.py")
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    verified = None if args.prepare_only else probe.verify_inputs(
        R / "jieli-linux-toolchains-20260730.1",
        R / "fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13")
    profile = args.profile or "recovery-shared-control-batch-" + args.model
    if not profile.startswith("recovery-shared-control-batch-") or "/" in profile or ".." in profile:
        raise ValueError("Use a dedicated recovery-shared-control-batch-* profile name")
    out = R / "shared-control-batch-native" / profile
    if (SOURCE / "build" / profile).exists():
        raise ValueError("Build profile already exists; refusing old artifact reuse")
    if (out / "receipt.json").exists() or (out / "build.log").exists():
        raise ValueError("Native receipt already exists; use a fresh profile")
    out.mkdir(parents=True, exist_ok=True)
    flags = out / "flags.txt"
    settings = out / "direct-settings.json"
    shutil.copy2(R / "nightly-direct-flags.txt", flags)
    shutil.copy2(SOURCE / DSP / "realtime-playback/direct-settings.json", settings)
    assert sha(settings) == "1f33f5a4a7ce5a691b11c0c61b308d54c2baf4bcf958ee6321209f9e7001f02f"
    env = dict(os.environ)
    for name in list(env):
        if name.startswith(("X0X_", "DNBOX_", "JIELI_", "FM1_")) or name in (
                "BOARD", "MODEL", "AC79_SDK", "SDK_LOCAL"):
            env.pop(name)
    env.update(JIELI_TOOLCHAIN=str(R / "jieli-linux-toolchains-20260730.1"),
               AC79_SDK=str(R / "fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13"),
               JIELI_DOCKER="0", X0X_S1C="1", X0X_SYNTHONE_PATCH="1", X0X_DEV_PADCAL="0",
               X0X_FITTAB_IN_APP="1", X0X_FITTAB_RODATA="1", X0X_JOBS="1",
               DNBOX_LOCAL_S1_906_PACK=str(R / "nightly-payloads/s1-906.pack"),
               DNBOX_LOCAL_FIVE_BREAKS=str(R / "nightly-payloads"),
               X0X_GEN_CACHE=str(R / "generated-cache"), PYTHONDONTWRITEBYTECODE="1")
    receipt = {"status": "RUNNING", "source_before": before,
               "source_checkout": str(SOURCE), "model": args.model, "profile": profile,
               "version_label": "0.0.31", "firmware_guests_launched": False,
               "scope": "Private five-argument generic batching with guarded shared controls on 65658f6c; no shared-floor/cache composition or native semantic/timing qualification",
               "base_commit": BASE, "build_requested": not args.prepare_only,
               "verified_toolchain_sdk": verified,
               "environment": {k: v for k, v in env.items()
                               if k.startswith(("X0X_", "DNBOX_", "JIELI_")) or
                               k in ("AC79_SDK", "PYTHONDONTWRITEBYTECODE")},
               "host": {"platform": platform.platform(), "python": sys.version},
               "flags": artifact(flags), "settings": artifact(settings),
               "wrapper": artifact(R / "native_link_map.py"),
               "driver": artifact(Path(__file__)),
               "inputs": {p: artifact(R / "nightly-payloads" / p) for p in
                          ["s1-906.pack", "slot1.img", "slot2.img", "published-controller.bin",
                           "elite-published-ota.bin", "pro-published-ota.bin"]},
               "source_files": {p: sha(SOURCE / p) for p in
                                ["tools/build.py", "tools/fm1pkg_make.py", "firmware/app.ld",
                                 "firmware/hal/fm_mac.h", "firmware/src/dsp/s1c/s1c.c",
                                 "firmware/src/dsp/s1c/s1u.c", "firmware/src/app/s1c_part.c",
                                 DSP + "/build-diagnostic.py", DSP + "/../fixture/cold-units.txt",
                                 DSP + "/realtime-playback/audit-layout.py"]}}
    receipt_path = out / "receipt.json"
    command = [sys.executable, "-B", str(R / "native_link_map.py"), str(out / "native.map"),
               DSP + "/build-diagnostic.py", args.model, "--profile", profile,
               "--flags", str(flags), "--settings", str(settings), "--nightly-version", "0.0.31"]
    receipt["planned_build_command"] = command
    if args.prepare_only:
        receipt["status"] = "PREPARED_BUILD_NOT_RUN"
        receipt["source_after"] = source_identity()
        plan = out / "plan.json"
        if plan.exists():
            raise ValueError("Preparation plan already exists; refusing overwrite")
        plan.write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps({"status": receipt["status"], "plan": str(plan), "profile": profile}))
        return 0
    plan = out / "plan.json"
    if plan.exists():
        prior = json.loads(plan.read_text())
        if prior["source_before"] != before or prior["flags"]["sha256"] != sha(flags):
            raise ValueError("Prepared source/flag identity changed")
        receipt["prepared_plan"] = artifact(plan)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    receipt["build"] = run_logged(command, out / "build.log", env)
    prefix = SOURCE / "build" / profile
    model_dir = prefix / ("smk37-elite" if args.model == "elite" else "smk37")
    paths = {"app": model_dir / "x0x.bin", "elf": model_dir / "x0x.elf",
             "app_tail": model_dir / "app-tail.bin", "xdata": model_dir / "xdata.img",
             "loader_elf": model_dir / "loader/loader.elf", "ota": model_dir / "loader/ota.bin",
             "loader": model_dir / "loader/loader.bin", "font_header": model_dir / "gen/felucca_font.h",
             "unbundled_package": prefix / ("x0x-smk37-elite.fwsc" if args.model == "elite" else "x0x-smk37.fwsc"),
             "map": out / "native.map", "link_argv": out / "native.argv.json",
             "subprocess_commands": out / "native.commands.jsonl"}
    receipt["artifacts"] = {name: artifact(path) for name, path in paths.items() if path.is_file()}
    if receipt["build"]["returncode"] == 0:
        decoder = R / "public-build/release/fm1-emu"
        objdump = R / "jieli-linux-toolchains-20260730.1/common/bin/objdump"
        audit = [sys.executable, "-B", str(SOURCE / DSP / "realtime-playback/audit-layout.py"),
                 str(model_dir / "x0x.elf"), str(objdump), str(decoder), "--direct",
                 "--s1-permanent", "--source", str(SOURCE)]
        receipt["audit_decoder"] = artifact(decoder)
        receipt["audit_objdump"] = artifact(objdump)
        receipt["audit"] = run_logged(audit, out / "audit.log", env)
        if receipt["audit"]["returncode"] != 0:
            receipt["status"] = "AUDIT_FAIL"
            receipt["source_after"] = source_identity()
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
            print(json.dumps({"model": args.model, "status": receipt["status"], "receipt": str(receipt_path), "audit": receipt["audit"]}), flush=True)
            return 1
        nm = subprocess.run(["nm", "-nS", str(model_dir / "x0x.elf")],
                            text=True, capture_output=True, check=True)
        (out / "symbols.txt").write_text(nm.stdout)
        receipt["symbols"] = artifact(out / "symbols.txt")
        idle_audit = [sys.executable, "-B", str(SOURCE / "tests/host/s1c_idle_native_audit.py"),
                      str(model_dir / "x0x.elf"), "--toolchain", str(R / "jieli-linux-toolchains-20260730.1"),
                      "--json", str(out / "idle-audit.json")]
        receipt["idle_audit"] = run_logged(idle_audit, out / "idle-audit.log", env)
        if (out / "idle-audit.json").exists():
            receipt["idle_audit_json"] = artifact(out / "idle-audit.json")
        receipt["status"] = "PASS" if receipt["audit"]["returncode"] == 0 and receipt["idle_audit"]["returncode"] == 0 else "AUDIT_FAIL"
    else:
        receipt["status"] = "BUILD_FAIL"
    receipt["source_after"] = source_identity()
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"model": args.model, "status": receipt["status"],
                      "receipt": str(receipt_path), "build": receipt["build"],
                      "audit": receipt.get("audit")}), flush=True)
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
