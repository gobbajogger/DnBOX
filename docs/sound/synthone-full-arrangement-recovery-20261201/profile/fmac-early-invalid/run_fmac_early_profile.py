"""One standalone, non-qualifying public TPROF shot of the frozen FMAC660 scene."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

R = Path(__file__).resolve().parent
ROOT = R.parent
BENCH = R / "baseline-benchmark"
STAGE = BENCH / "stage-fmac-elite-p660-owner-b"
CANONICAL = BENCH / "fmac-elite-p660-owner-b-8s"
OUTPUT = R / "diagnostics/fmac-p660-owner-b-4400-4500ms-8s"


def identity(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def main():
    assert not OUTPUT.exists()
    stage_receipt = BENCH / (STAGE.name + "-receipt.json")
    frozen = json.loads(stage_receipt.read_text())
    assert frozen["status"] == "FROZEN_READY"
    assert all(identity(STAGE / key) == value for key, value in frozen["stage_files"].items())
    canonical_receipt = BENCH / (CANONICAL.name + "-execution.json")
    canonical = json.loads(canonical_receipt.read_text())
    assert canonical["result"]["load_verified"] and canonical["result"]["authored_parameters_verified"]
    assert canonical["native_source"]["commit"] == "e21542a9626c6d1c564fac52948190feb90ffe9d"
    source = ROOT / "fmac-native-source"
    assert subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip() == canonical["native_source"]["commit"]
    assert subprocess.check_output(["git", "-C", str(source), "status", "--porcelain", "--untracked-files=no"], text=True).strip() == ""
    elf = Path(canonical["elf"]["path"])
    assert identity(elf) == canonical["elf"]
    emulator = R / "public-build/release/fm1-live"
    assert identity(emulator)["sha256"] == "cc5d6787ecded77cf8551643c056a3b09da550c97e648939d7c39981292c7ed9"
    out = OUTPUT / "shift0"
    (out / "work").mkdir(parents=True)
    (out / "flash.bin").write_bytes((STAGE / "seed.bin").read_bytes())
    (out / "scene.keys").write_bytes((CANONICAL / "shift0/scene.keys").read_bytes())
    (OUTPUT / "usb-send.txt").write_text(canonical["usb_script"] + "\n")
    env = {key: value for key, value in os.environ.items() if not key.startswith("FM1_")}
    env.update(FM1_STRICT="1", FM1_NO_SKIP="1", FM1_BENCH_KEYS="@" + str(out / "scene.keys"),
               FM1_DUMPRAM=str(out / "ram.bin"), FM1_DNBOX_PCM=str(out / "stereo.s16le"),
               FM1_USB_SEND=canonical["usb_script"], FM1_TPROF=str(out / "weights.txt") + ",4400,4500")
    assert "FM1_DNBOX_DMA_TRACE" not in env and "FM1_DNBOX_ABUF" not in env
    command = [str(emulator), "--fwsc", str(STAGE / "bench.fwsc"), "--mhz", "360", "--shot", "8000",
               "--flash", str(out / "flash.bin"), "--usb"]
    receipt = {"status": "RUNNING", "scope": "Diagnostic hotspot attribution only; TPROF changes stepping and may perturb timing",
               "qualification_credit": False, "normal_dma_verdict": None, "dma_witness": False,
               "guard_onset_time": "Unknown; requested interval covers first observed DMA failure in canonical capture, not a measured guard onset",
               "started_utc": now(), "command": command, "cwd": str(out),
               "environment_overrides": {key: value for key, value in env.items() if key.startswith("FM1_")},
               "configured_clock_mhz": 360, "cycle_ticks": 8, "profile_weight_ticks": 64,
               "physical_cycles_per_weight": 8, "requested_profile_window_ms": [4400, 4500],
               "shot_ms": 8000, "exact_observed_start_end": "Not emitted by the unmodified profiler; actual sample duration is derived from weights",
               "native_source": canonical["native_source"], "elf": identity(elf), "emulator": identity(emulator),
               "emulator_main_source": identity(R / "public-emu/crates/fm1-live/src/main.rs"),
               "stage_receipt": identity(stage_receipt), "stage_files": frozen["stage_files"],
               "canonical_execution": identity(canonical_receipt), "scene_keys": identity(out / "scene.keys"),
               "usb_script": identity(OUTPUT / "usb-send.txt"), "driver": identity(__file__)}
    receipt_path = OUTPUT / "execution.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"status": "STARTING_DIAGNOSTIC", "output": str(OUTPUT), "command": command}), flush=True)
    start = time.monotonic()
    with (out / "run.log").open("w") as log:
        process = subprocess.Popen(command, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT)
        receipt["pid"] = process.pid
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        code = process.wait()
    receipt.update(returncode=code, wall_seconds=round(time.monotonic() - start, 3), ended_utc=now())
    receipt["artifacts"] = {name: identity(out / name) for name in
                            ("run.log", "weights.txt", "ram.bin", "stereo.s16le", "flash.bin", "scene.keys", "work/panel.ppm")
                            if (out / name).exists()}
    receipt["stage_inputs_unchanged"] = all(identity(STAGE / key) == value for key, value in frozen["stage_files"].items())
    receipt["status"] = "DIAGNOSTIC_PROCESS_EXITED" if code == 0 else "DIAGNOSTIC_EXECUTION_FAILED"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    if code == 0:
        assert len((out / "ram.bin").read_bytes()) == 0x100000
        assert (out / "flash.bin").read_bytes() == (STAGE / "seed.bin").read_bytes()
        totals = {}
        for line in (out / "weights.txt").read_text().splitlines():
            tag, pc, count = line.split()
            assert tag in ("0", "1", "m0", "m1")
            int(pc, 16)
            totals[tag] = totals.get(tag, 0) + int(count)
        assert totals.get("0", 0) > 0 and totals.get("1", 0) > 0
        receipt.update(status="DIAGNOSTIC_CAPTURE_COMPLETE", weights=totals,
                       sampled_milliseconds={core: totals[core] * 64 / 2880000 for core in ("0", "1")},
                       seed_intact=True, complete_ram=True)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"status": receipt["status"], "receipt": identity(receipt_path),
                      "wall_seconds": receipt["wall_seconds"], "sampled_milliseconds": receipt.get("sampled_milliseconds")}), flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
