#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Host-only refusal check for the proposed 906-entry flash layout."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

NEW = ((0xC2000, 64 * 1024), (0xD6000, 52 * 1024), (0xB3000, 32 * 1024))


def preflight(x0x_slots, archived, expected_sha256):
    digest = hashlib.sha256(archived).hexdigest()
    if expected_sha256 != digest:
        raise ValueError('verified backup does not match the supplied digest')
    meta, images = x0x_slots.read_archive(archived)
    if len(images) != len(NEW):
        raise ValueError('need a backup of all three SMK sample slots')
    sizes = []
    for i, (slot, img, (address, max_size)) in enumerate(zip(meta['slots'], images, NEW), 1):
        if slot.get('flash') != address or type(slot.get('size')) is not int:
            raise ValueError(f'slot {i}: unknown source flash location')
        n = len(img) if img is not None else 0
        if n > slot['size']:
            raise ValueError(f'slot {i}: inconsistent backup')
        if n > max_size:
            raise ValueError(f'slot {i}: {n} bytes does not fit in {max_size}; do not write firmware')
        sizes.append(n)
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    sys.path.insert(0, str(args.source / 'tools'))
    import x0x_slots
    try:
        dims = preflight(x0x_slots, args.archive.read_bytes(), args.sha256)
    except (ValueError, OSError, x0x_slots.SlotError) as e:
        parser.error(str(e))
    print(json.dumps({'dry_run': True, 'slot_bytes': dims,
                      'proposed_slot_limits': [b for a, b in NEW], 'flash_writes': 0}))


if __name__ == '__main__':
    main()
