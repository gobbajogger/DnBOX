#!/usr/bin/env python3
"""Verify an immutable DnBOX replay kit without building or booting firmware."""
import argparse
import hashlib
import json
import re
from pathlib import Path

_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
_COMMON = {"elf", "firmware", "runner", "effective_arguments", "transport"}
_PAIRED = {"forward_project", "mirror_project", "forward_midi", "mirror_midi"}


class KitError(ValueError):
    """The kit cannot safely be used as a pinned comparison input."""


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _unique_keys(items):
    out = {}
    for key, value in items:
        if key in out:
            raise KitError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def _bindings(rows, required, root, scope, seen):
    if not isinstance(rows, dict) or not required <= rows.keys():
        raise KitError(f"{scope}: missing required artifact roles")
    hashes = {}
    for role, binding in rows.items():
        if not _NAME.fullmatch(role) or not isinstance(binding, dict) or set(binding) != {"name", "sha256"}:
            raise KitError(f"{scope}.{role}: invalid binding")
        name, wanted = binding["name"], binding["sha256"]
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise KitError(f"{scope}.{role}: invalid artifact filename")
        if name in seen:
            raise KitError(f"{scope}.{role}: duplicate artifact filename {name}")
        seen.add(name)
        if not isinstance(wanted, str) or not _HEX64.fullmatch(wanted):
            raise KitError(f"{scope}.{role}: invalid SHA-256")
        path = root / name
        try:
            if not path.is_file():
                raise OSError("not a regular file")
            got = digest(path)
        except OSError as exc:
            raise KitError(f"{scope}.{role}: unreadable artifact {name}") from exc
        if got != wanted:
            raise KitError(f"{scope}.{role}: digest mismatch (expected {wanted}, got {got})")
        hashes[role] = got
    return hashes


def verify(manifest_path, artifacts_root):
    """Return a verified input receipt, not a timing or correctness verdict."""
    try:
        raw = Path(manifest_path).read_bytes()
        data = json.loads(raw, object_pairs_hook=_unique_keys)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise KitError(f"unreadable kit manifest: {exc}") from exc
    expected = {"schema", "source_commit", "model", "clock_mhz", "common", "short"}
    if not isinstance(data, dict) or set(data) != expected or type(data["schema"]) != int or data["schema"] != 1:
        raise KitError("unsupported kit manifest schema")
    commit = data["source_commit"]
    if not isinstance(commit, str) or not _HEX40.fullmatch(commit):
        raise KitError("invalid baseline source commit")
    model, clock = data["model"], data["clock_mhz"]
    if model not in ("pro", "elite") or type(clock) != int or clock != 360:
        raise KitError("unsupported board or clock for the strict Pro/Elite screen")
    short = data["short"]
    if not isinstance(short, dict) or set(short) != {"shot_ms", "through_edge", "artifacts"}:
        raise KitError("invalid short replay specification")
    shot, edge = short["shot_ms"], short["through_edge"]
    if type(shot) != int or not 0 < shot <= 15000 or type(edge) != int or edge < 1:
        raise KitError("short replay needs a positive <=15 s shot and exact target edge")
    if not isinstance(short["artifacts"], dict):
        raise KitError("short replay needs both placements' artifacts")
    for kind in ("project", "midi"):
        left = short["artifacts"].get("forward_" + kind)
        right = short["artifacts"].get("mirror_" + kind)
        if isinstance(left, dict) and isinstance(right, dict) and left.get("sha256") == right.get("sha256"):
            raise KitError(f"mirror {kind} was not exchanged")
    seen = set()
    root = Path(artifacts_root)
    common = _bindings(data["common"], _COMMON, root, "common", seen)
    fixtures = _bindings(short["artifacts"], _PAIRED, root, "short", seen)
    return {
        "schema": 1,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "source_commit": commit,
        "model": model,
        "clock_mhz": clock,
        "common": common,
        "short": {"shot_ms": shot, "through_edge": edge, "artifacts": fixtures},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("artifacts_root", type=Path)
    args = p.parse_args()
    try:
        result = verify(args.manifest, args.artifacts_root)
    except KitError as exc:
        p.exit(2, f"replay kit rejected: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
