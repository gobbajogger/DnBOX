"""Build one pinned public baseline model; retain evidence and perform no replay."""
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
SOURCE = R.parent / "native-baseline-source"
HEAD = "a75116c5f96cbd975feb18aff89a18f3b29e4041"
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
        raise ValueError("Baseline source is not exact and clean: " + json.dumps(value))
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=["elite", "pro"])
    args = parser.parse_args()
    before = source_identity()
    assert sha(R / "nightly-direct-flags.txt") == FLAGS_SHA
    spec = importlib.util.spec_from_file_location(
        "recovery_native_probe", SOURCE / "tools/native_nightly_build_probe.py")
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    verified = probe.verify_inputs(R / "jieli-linux-toolchains-20260730.1",
                                  R / "fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13")
    profile = "recovery-baseline-" + args.model
    out = R / "baseline-native" / args.model
    if (SOURCE / "build" / profile).exists():
        raise ValueError("Build profile already exists; refusing old artifact reuse")
    out.mkdir(parents=True, exist_ok=False)
    flags = out / "flags.txt"
    settings = out / "direct-settings.json"
    shutil.copy2(R / "nightly-direct-flags.txt", flags)
    shutil.copy2(SOURCE / DSP / "realtime-playback/direct-settings.json", settings)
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
               "scope": "Native build and layout audit of current public baseline; no timing qualification",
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
                                 DSP + "/build-diagnostic.py", DSP + "/../fixture/cold-units.txt",
                                 DSP + "/realtime-playback/audit-layout.py"]}}
    receipt_path = out / "receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    command = [sys.executable, "-B", str(R / "native_link_map.py"), str(out / "native.map"),
               DSP + "/build-diagnostic.py", args.model, "--profile", profile,
               "--flags", str(flags), "--settings", str(settings), "--nightly-version", "0.0.31"]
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
                 str(model_dir / "x0x.elf"), str(objdump), str(decoder), "--direct"]
        receipt["audit_decoder"] = artifact(decoder)
        receipt["audit_objdump"] = artifact(objdump)
        receipt["audit"] = run_logged(audit, out / "audit.log", env)
        nm = subprocess.run(["nm", "-nS", str(model_dir / "x0x.elf")],
                            text=True, capture_output=True, check=True)
        (out / "symbols.txt").write_text(nm.stdout)
        receipt["symbols"] = artifact(out / "symbols.txt")
        receipt["status"] = "PASS" if receipt["audit"]["returncode"] == 0 else "AUDIT_FAIL"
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
