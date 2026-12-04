#!/usr/bin/env python3
"""Create private DnBOX replay directories and advisory disk reservations."""
import argparse
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
from shutil import disk_usage
import stat

from replay_space import SpaceError, check


_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_DIRECTORIES = ("kits", "cache", "runs", "receipts")
_MARKER = ".replay-layout.json"
_VERSION = 1
_MAX_JSON_BYTES = 1 << 20
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_OUTCOMES = ("finished", "blocked", "aborted")
_RECEIPT_BINDINGS = (
    "schema", "run_id", "owner", "kit_sha256", "reserved_utc",
    "estimated_output_bytes", "reserve_bytes",
)


class LayoutError(ValueError):
    """Invalid or unsafe replay layout."""


@contextmanager
def _directory(name, parent=None, *, same_device=False):
    fd = os.open(name, _DIR_FLAGS, dir_fd=parent)
    try:
        if same_device and os.fstat(fd).st_dev != os.fstat(parent).st_dev:
            raise LayoutError(f"{name}: mount boundary inside replay root")
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _root(root, *, create=False):
    root = Path(root)
    if ".." in root.parts or root.anchor == "//":
        raise LayoutError("root must not contain parent traversal")
    root = root.absolute()
    if root == Path("/"):
        raise LayoutError("the filesystem root is not a replay root")
    with ExitStack() as stack:
        fd = stack.enter_context(_directory("/"))
        for part in root.parts[1:-1]:
            child = stack.enter_context(_directory(part, fd))
            fd = child
        if create:
            try:
                os.mkdir(root.name, mode=0o700, dir_fd=fd)
            except FileExistsError:
                pass
        root_fd = stack.enter_context(_directory(root.name, fd))
        info = os.fstat(root_fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise LayoutError("replay root must be owned by this account and private (0700)")
        fcntl.flock(root_fd, fcntl.LOCK_EX)
        yield root, root_fd


def _read_bytes(fd, name):
    with os.fdopen(os.open(name, _FILE_FLAGS, dir_fd=fd), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_JSON_BYTES:
            raise LayoutError(f"{name}: expected a regular file of at most 1 MiB")
        data = stream.read(_MAX_JSON_BYTES + 1)
        if len(data) > _MAX_JSON_BYTES:
            raise LayoutError(f"{name}: file grew past 1 MiB")
        return data


def _read_json(fd, name):
    try:
        result = json.loads(_read_bytes(fd, name))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise LayoutError(f"{name}: invalid JSON") from exc
    if not isinstance(result, dict) or type(result.get("schema")) is not int or result["schema"] != _VERSION:
        raise LayoutError(f"{name}: unsupported schema")
    return result


def _write_new_json(fd, name, data):
    payload = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    out = os.open(name, flags, mode=0o600, dir_fd=fd)
    try:
        with os.fdopen(out, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(fd)
    except BaseException:
        # Only a newly created metadata file, never output or old evidence.
        os.unlink(name, dir_fd=fd)
        raise


@contextmanager
def _layout(root_fd):
    if _read_json(root_fd, _MARKER) != {"schema": _VERSION}:
        raise LayoutError("invalid layout marker")
    with ExitStack() as stack:
        yield {name: stack.enter_context(_directory(name, root_fd, same_device=True))
               for name in _DIRECTORIES}


def init(root):
    with _root(root, create=True) as (path, fd):
        entries = os.listdir(fd)
        if _MARKER in entries:
            with _layout(fd):
                pass
        elif entries:
            raise LayoutError("refusing to initialize a nonempty unmanaged directory")
        else:
            created = []
            try:
                for dirname in _DIRECTORIES:
                    os.mkdir(dirname, mode=0o700, dir_fd=fd)
                    created.append(dirname)
                _write_new_json(fd, _MARKER, {"schema": _VERSION})
            except BaseException:
                for dirname in reversed(created):
                    os.rmdir(dirname, dir_fd=fd)
                raise
        return {"schema": _VERSION, "root": str(path)}


def _name(value, label):
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise LayoutError(f"{label}: use 1–128 letters, digits, dots, underscores or hyphens; start with alphanumeric")


def _positive_size(value, label):
    if type(value) is not int or value <= 0:
        raise LayoutError(f"{label} must be a positive integer")


def _stamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _read_reservation(run_fd, run_id):
    manifest = _read_json(run_fd, "reservation.json")
    if (manifest.get("run_id") != run_id or
            not isinstance(manifest.get("kit_sha256"), str) or
            not _SHA.fullmatch(manifest["kit_sha256"]) or
            not isinstance(manifest.get("reserved_utc"), str)):
        raise LayoutError(f"{run_id}: invalid reservation")
    _name(manifest.get("owner"), "owner")
    _positive_size(manifest.get("estimated_output_bytes"), "estimated_output_bytes")
    _positive_size(manifest.get("reserve_bytes"), "reserve_bytes")
    return manifest


def _receipt_if_closed(receipts_fd, manifest):
    try:
        receipt = _read_json(receipts_fd, manifest["run_id"] + ".json")
    except FileNotFoundError:
        return False
    if (set(receipt) != set(_RECEIPT_BINDINGS) | {"closed_utc", "outcome"}
            or any(type(receipt[key]) is not type(manifest[key]) or receipt[key] != manifest[key]
                   for key in _RECEIPT_BINDINGS)
            or not isinstance(receipt["closed_utc"], str) or not receipt["closed_utc"]
            or receipt["outcome"] not in _OUTCOMES):
        raise LayoutError(f"{manifest['run_id']}: closure receipt does not match reservation")
    return True


def _active_budget(layout, run_id, reserve_bytes):
    outstanding, floor = 0, reserve_bytes
    for name in os.listdir(layout["runs"]):
        if name == run_id:
            raise LayoutError(f"{run_id}: run already exists")
        _name(name, "existing run ID")
        with _directory(name, layout["runs"], same_device=True) as run_fd:
            manifest = _read_reservation(run_fd, name)
        if not _receipt_if_closed(layout["receipts"], manifest):
            outstanding += manifest["estimated_output_bytes"]
            floor = max(floor, manifest["reserve_bytes"])
    return outstanding, floor


def reserve(root, run_id, owner, kit_sha256, estimated_output_bytes, reserve_bytes):
    _name(run_id, "run ID")
    _name(owner, "owner")
    if not isinstance(kit_sha256, str) or not _SHA.fullmatch(kit_sha256):
        raise LayoutError("kit SHA-256 must be 64 lowercase hexadecimal digits")
    _positive_size(estimated_output_bytes, "estimated_output_bytes")
    _positive_size(reserve_bytes, "reserve_bytes")

    with _root(root) as (path, root_fd), _layout(root_fd) as layout:
        with _directory(kit_sha256, layout["kits"], same_device=True) as kit:
            if hashlib.sha256(_read_bytes(kit, "manifest.json")).hexdigest() != kit_sha256:
                raise LayoutError("kit manifest SHA-256 mismatch")
        receipt_name = run_id + ".json"
        if receipt_name in os.listdir(layout["receipts"]):
            raise LayoutError(f"{run_id}: receipt already exists")
        outstanding, floor = _active_budget(layout, run_id, reserve_bytes)
        runs = layout["runs"]
        capacity = check(path / "runs", estimated_output_bytes + outstanding, 1, floor,
                         usage=lambda _: disk_usage(runs))
        manifest = {
            "schema": _VERSION,
            "run_id": run_id,
            "owner": owner,
            "reserved_utc": _stamp(),
            "kit_sha256": kit_sha256,
            "kit_manifest": f"kits/{kit_sha256}/manifest.json",
            "estimated_output_bytes": estimated_output_bytes,
            "reserve_bytes": reserve_bytes,
            "outstanding_bytes": outstanding,
            "capacity": capacity,
            "raw_dir": f"runs/{run_id}/raw",
            "log_dir": f"runs/{run_id}/logs",
        }
        os.mkdir(run_id, mode=0o700, dir_fd=runs)
        try:
            with _directory(run_id, runs, same_device=True) as run_fd:
                created = []
                try:
                    for dirname in ("raw", "logs"):
                        os.mkdir(dirname, mode=0o700, dir_fd=run_fd)
                        created.append(dirname)
                    # Last operation creating content. Validation failures above do
                    # not create a run; failure here unwinds only new empty paths.
                    _write_new_json(run_fd, "reservation.json", manifest)
                except BaseException:
                    for dirname in reversed(created):
                        os.rmdir(dirname, dir_fd=run_fd)
                    raise
        except BaseException:
            os.rmdir(run_id, dir_fd=runs)
            raise
        os.fsync(runs)
        return manifest


def close(root, run_id, owner, outcome):
    """Record that the owner has stopped all writers; leave all output alone."""
    _name(run_id, "run ID")
    _name(owner, "owner")
    if outcome not in _OUTCOMES:
        raise LayoutError("unknown outcome")
    with _root(root) as (_, root_fd), _layout(root_fd) as layout:
        with _directory(run_id, layout["runs"], same_device=True) as run_fd:
            manifest = _read_reservation(run_fd, run_id)
        if manifest["owner"] != owner:
            raise LayoutError("only the named run owner may close the reservation")
        receipt = {key: manifest[key] for key in _RECEIPT_BINDINGS}
        receipt.update(closed_utc=_stamp(), outcome=outcome)
        _write_new_json(layout["receipts"], run_id + ".json", receipt)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    new = commands.add_parser("reserve")
    end = commands.add_parser("close", help="declare writers stopped; preserve all evidence")
    for command in (new, end):
        command.add_argument("--run-id", required=True)
        command.add_argument("--owner", required=True)
    new.add_argument("--kit-sha256", required=True)
    new.add_argument("--estimated-output-bytes", type=int, required=True)
    new.add_argument("--reserve-bytes", type=int, required=True)
    end.add_argument("--outcome", choices=_OUTCOMES, required=True)
    args = vars(parser.parse_args())
    command = args.pop("command")
    try:
        result = {"init": init, "reserve": reserve, "close": close}[command](**args)
    except (OSError, LayoutError, SpaceError) as exc:
        parser.exit(2, f"replay layout blocked: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
