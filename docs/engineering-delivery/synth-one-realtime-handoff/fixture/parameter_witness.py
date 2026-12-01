"""Verify all 150 Synth One target words against the independent host loader."""

import hashlib
import re
import struct

PARAMETERS = 150
PREFIX = "AUTHORED_PARAMS_U32"


def parse_authored_parameters(output):
    rows = [line.split()[1:] for line in output.splitlines()
            if line.startswith(PREFIX + " ")]
    if len(rows) != 1 or len(rows[0]) != PARAMETERS:
        raise ValueError("Expected exactly one complete 150-target witness")
    if any(re.fullmatch(r"[0-9a-fA-F]{8}", value) is None for value in rows[0]):
        raise ValueError("Malformed binary32 target word")
    return [int(value, 16) for value in rows[0]]


def verify_authored_parameters(ram, offset, expected):
    if (not isinstance(expected, list) or len(expected) != PARAMETERS or
            any(type(value) is not int or not 0 <= value <= 0xffffffff
                for value in expected)):
        raise ValueError("Missing or malformed authored target witness")
    if not isinstance(offset, int) or not 0 <= offset <= len(ram) - 4 * PARAMETERS:
        raise ValueError("Target witness lies outside guest RAM")
    actual = list(struct.unpack_from("<150I", ram, offset))
    mismatch = [i for i, (a, b) in enumerate(zip(actual, expected)) if a != b]
    return {
        "authored_parameter_count": PARAMETERS,
        "authored_parameters_verified": not mismatch,
        "mismatched_parameter_ids": mismatch,
        "authored_parameters_sha256": hashlib.sha256(struct.pack("<150I", *expected)).hexdigest(),
        "guest_parameters_sha256": hashlib.sha256(struct.pack("<150I", *actual)).hexdigest(),
    }
