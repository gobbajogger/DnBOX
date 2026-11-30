#!/usr/bin/env python3
"""Offline, source-pinned reproduction of loader request 27; never talks to hardware."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_blob(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("firmware_root", type=Path, help="DnBOX repository root at the pinned source commit")
    parser.add_argument("old_package", type=Path, help="Exact 0.0.26 .fwsc for the selected model")
    parser.add_argument("new_package", type=Path, help="Exact 0.0.28 .fwsc for the same model")
    parser.add_argument("--output", type=Path, help="Optional path for the complete successful replay log")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    manifest = json.loads((here / "manifest.json").read_text())
    source = args.firmware_root.resolve()
    old, new = args.old_package.resolve(), args.new_package.resolve()
    for relative, expected in manifest["source_blobs"].items():
        actual = git_blob(source / relative)
        if actual != expected:
            parser.error(f"Source blob differs from {manifest['source_commit']}: {relative} ({actual})")
    old_sha, new_sha = digest(old), digest(new)
    matches = [model for model, pair in manifest["package_pairs"].items()
               if pair["old"]["sha256"] == old_sha and pair["new"]["sha256"] == new_sha]
    if len(matches) != 1:
        parser.error("Package pair is not the pinned same-model 0.0.26 -> 0.0.28 assets")
    model = matches[0]
    for path, role in ((old, "old"), (new, "new")):
        if path.stat().st_size != manifest["package_pairs"][model][role]["size"]:
            parser.error(f"Wrong package size: {path}")
    # The include is a quoted C string in a single argv element; no shell is used.
    include = "-DDNBOX_LDR_TEST_SOURCE=" + json.dumps(str(source / "tests/ldr_test.c"))
    with tempfile.TemporaryDirectory(prefix="dnbox-request27-") as temporary:
        binary = Path(temporary) / "replay"
        command = [os.environ.get("CC", "cc"), "-std=c11", "-O1", "-g",
                   "-DBOARD_SMK37=1", "-DDNBOX_INSTALL_S1_906=1", include,
                   "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                   "-fno-omit-frame-pointer", str(here / "replay.c"), "-o", str(binary)]
        subprocess.run(command, check=True)
        environment = os.environ.copy()
        # LSan cannot run under this environment's ptrace. ASan and UBSan remain on.
        environment["ASAN_OPTIONS"] = "detect_leaks=0"
        result = subprocess.run([str(binary), str(old), str(new)], env=environment,
                                check=True, text=True, capture_output=True)
    metadata = {"source_commit": manifest["source_commit"], "source_blobs": "all matched",
                "model": model, "old_sha256": old_sha, "new_sha256": new_sha,
                "sanitizers": "AddressSanitizer + UndefinedBehaviorSanitizer",
                "hardware_access": False}
    report = json.dumps(metadata, indent=2) + "\n" + result.stdout + result.stderr
    if args.output:
        args.output.write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
