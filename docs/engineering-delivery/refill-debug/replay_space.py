#!/usr/bin/env python3
"""Fail before a replay batch if its uncompressed output will crowd scratch."""
import argparse
import json
import shutil
from pathlib import Path


class SpaceError(ValueError):
    """The measured scratch capacity cannot support the requested batch."""


def check(output_dir, per_pass_bytes, concurrent_passes, reserve_bytes, *,
          usage=shutil.disk_usage):
    for name, value in (("per_pass_bytes", per_pass_bytes),
                        ("concurrent_passes", concurrent_passes),
                        ("reserve_bytes", reserve_bytes)):
        if type(value) is not int or value <= 0:
            raise SpaceError(f"{name} must be a positive integer")
    if not Path(output_dir).is_dir():
        raise SpaceError("output directory must exist on the target filesystem")
    free = usage(output_dir).free
    minimum = per_pass_bytes * concurrent_passes + reserve_bytes
    if free < minimum:
        raise SpaceError(f"short by {minimum-free} bytes; reduce capture scope or free scratch")
    return {"free_bytes":free, "minimum_free_bytes":minimum, "headroom_bytes":free-minimum,
            "per_pass_bytes":per_pass_bytes, "concurrent_passes":concurrent_passes,
            "reserve_bytes":reserve_bytes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output_dir", type=Path)
    p.add_argument("--per-pass-mib", type=int, required=True,
                   help="upper estimate for all uncompressed outputs per pass")
    p.add_argument("--concurrency", type=int, required=True)
    p.add_argument("--reserve-mib", type=int, default=128)
    a = p.parse_args()
    try:
        result = check(a.output_dir, a.per_pass_mib * 1024**2, a.concurrency, a.reserve_mib * 1024**2)
    except (OSError, SpaceError) as exc:
        p.exit(2, f"replay storage blocked: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__=="__main__":
    main()
