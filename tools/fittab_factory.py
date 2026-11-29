"""Exact, build-local placement of five cold factory arrays in the SMK FITTAB sector."""
import re
import struct
import zlib

import gen_chicago_factory_col

HEADER = 0x580
DATA = 0x590
MAGIC = 0x31525446
LENGTH = 2441
REGION = 4096
ARRAYS = (
    ('chi_factory_cols', 'uint16_t', 22),
    ('chi_factory_grid', 'uint32_t', 37),
    ('chi_factory_raw', 'uint32_t', 67),
    ('chi_factory_codes', 'uint8_t', 1501),
    ('compact_miami_factory_codes', 'uint8_t', 480),
)


def expected_payload(synth):
    cols, codes, grid, raw, _ = gen_chicago_factory_col.pack((synth / 'chicago_program_private.h').read_text())
    source = (synth / 'program_values_compact.h').read_text()
    match = re.search(r'compact_miami_factory_codes\[480\]\s*=\s*\{([^}]+)\}', source)
    if not match:
        raise ValueError('Miami factory code array missing')
    miami = bytes(int(x.strip(), 0) for x in match[1].split(',') if x.strip())
    arrays = [struct.pack('<22H', *cols), bytes(grid), struct.pack('<67I', *raw), bytes(codes), miami]
    if list(map(len, arrays)) != [44, 148, 268, 1501, 480]:
        raise ValueError('factory array dimensions changed')
    return b''.join(arrays)


def write_declarations(gen):
    # The original definitions inherit the uniquely named ELF input section.
    # The declarations contain no private coefficient bytes.
    for unit, arrays in [('chicago_program', ARRAYS[:4]), ('miami_program', ARRAYS[4:])]:
        lines = ['#include <stdint.h>']
        for name, ctype, n in arrays:
            alignment = {"uint8_t": 1, "uint16_t": 2, "uint32_t": 4}[ctype]
            lines.append(f'static const {ctype} {name}[{n}] __attribute__((section(".fittab_const.{name}"), aligned({alignment})));')
        (gen / (unit + '_placement.h')).write_text('\n'.join(lines) + '\n')


def extend(region, payload):
    if len(region) != REGION or len(payload) != LENGTH or any(x != 255 for x in region[1404:]):
        raise ValueError('invalid size or occupied FITTAB sector tail')
    crc = zlib.crc32(payload)
    end = DATA + LENGTH
    return region[:HEADER] + struct.pack('<4I', MAGIC, LENGTH, crc, crc) + payload + region[end:]


def matches(region, payload):
    if len(region) != REGION or len(payload) != LENGTH:
        return False
    crc = zlib.crc32(payload)
    return (region[1404:HEADER] == b'\xff' * (HEADER - 1404)
            and region[HEADER:DATA] == struct.pack('<4I', MAGIC, LENGTH, crc, crc)
            and region[DATA:DATA+LENGTH] == payload
            and region[DATA+LENGTH:] == b'\xff' * (REGION-DATA-LENGTH))
