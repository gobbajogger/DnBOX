"""Shared identity checks for local exact-candidate package/emulator evidence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from run_native import HERE, describe, sha, source_files, verify_source, write_json

MODELS = ("elite", "pro")
VERSION = "0.0.31"
ARCHIVE = HERE / "fixtures/package-archive"
FIXTURES = HERE / "fixtures/emulator-fixtures"
EMULATOR = HERE / "fixtures/emulator"
EMU_SHA = "ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9"
PUBLISHED = {
    "elite": "e1234af807acd0c8720197359b4c469db00bc07cf1afb1b7210f83c45f93e840",
    "pro": "c4c6d240e0526d6173c972d71263d9f0b2256027ab69a4ea2d994503fc1a120f",
}
SEEDS = {
    "elite": ("stage", "cc558aaa37c3610a78cecdff0473c31e5b0fec2a9edb764a90ecefe8f2716afb"),
    "pro": ("stage-pro", "2414682cc3dfcf7f466d928744da8cc5c104d13cac60742054ac220bf303dd48"),
}
CONTROLLER_SHA = "a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984"
CONTROLLER_BYTES = 61552
SCORERS = "docs/engineering-delivery/synth-one-realtime-handoff/fixture"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def local_output(path):
    path = Path(path).resolve()
    require(HERE in path.parents, "Output must remain inside the new validation directory")
    return path


def checked_file(record, root=None):
    path = Path(record["path"]).resolve(strict=True)
    if root:
        require(Path(root).resolve() in path.parents, "Artifact is outside its candidate run: " + str(path))
    actual = describe(path)
    require(actual["bytes"] == record["bytes"] and actual["sha256"] == record["sha256"],
            "Artifact identity changed: " + str(path))
    return path


def external_inputs(archive=ARCHIVE, fixtures=FIXTURES, emulator=EMULATOR):
    result = {"packages": {}, "seeds": {}, "emulator": describe(emulator)}
    require(result["emulator"]["sha256"] == EMU_SHA, "Emulator does not match the retained pin")
    for model in MODELS:
        path = Path(archive) / PUBLISHED[model] / f"DnBOX-{VERSION}-SMK37-{model.title()}.fwsc"
        record = describe(path)
        require(record["sha256"] == PUBLISHED[model], "Published package pin mismatch: " + model)
        result["packages"][model] = record
        stage, expected = SEEDS[model]
        record = describe(Path(fixtures) / stage / "seed.bin")
        require(record["bytes"] == 0x100000 and record["sha256"] == expected,
                "Playback seed pin mismatch: " + model)
        result["seeds"][model] = record
    return result


def load_run(path, commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit) is not None,
            "Supply the exact full lowercase candidate commit")
    out = local_output(path)
    manifest_path = out / "native-build.json"
    native = json.loads(manifest_path.read_text())
    require(native["source"]["commit"] == commit, "Native receipt belongs to another commit")
    require(native["status"] == "PASS" and set(native["models"]) == set(MODELS)
            and all(native["models"][m]["native_pass"] for m in MODELS),
            "Both native models must pass before candidate composition/emulation")
    require(native["version"] == VERSION, "Unexpected native version convention")
    require(native.get("source_inputs_unchanged") and native.get("shared_inputs_unchanged"),
            "Native run has no final input-preservation proof")
    source = Path(native["source_checkout"]).resolve(strict=True)
    require(source == out / "source", "Native source checkout is outside this run")
    verify_source(source, commit, native["source"]["tree"])
    closure_path = checked_file(native["source_files_manifest"], out)
    require(source_files(source) == json.loads(closure_path.read_text()),
            "Materialized source no longer matches the native source closure")
    for model in MODELS:
        for record in native["models"][model]["artifacts"].values():
            checked_file(record, out)
    for record in native["verified_inputs"]["payloads"].values():
        checked_file(record)
    checked_file(native["verified_inputs"]["tools"]["nm"])
    return out, source, native
