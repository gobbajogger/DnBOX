# SPDX-License-Identifier: GPL-3.0-only
"""Read-only prototype: bind every old factory program to exact downloadable data.

Slots 0 and 1 are the new factory pack and the legacy-only supplement.
No firmware, storage sector or project is modified by this tool.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import struct
from pathlib import Path


def signature(row):
    return (row['uid'], row['name'],
            b''.join(struct.pack('<If', i, v) for i, v in row['commands']),
            json.dumps(row['app_settings'], sort_keys=True))


def reconcile(legacy, library):
    index = defaultdict(list)
    for i, row in enumerate(library):
        index[signature(row)].append(i)
    aliases, supplement = [], []
    for row in legacy:
        matches = index.get(signature(row))
        if matches:
            i = min(matches, key=lambda i: (library[i]['bank'] != row['bank'], i))
            aliases.append((0, i))
        else:
            aliases.append((1, len(supplement)))
            supplement.append(row)
    return tuple(aliases), tuple(supplement)


def resolve(aliases, saved_program, packs):
    if saved_program == 0:  # Explicit INIT, not an error recovery path.
        return None
    if not 1 <= saved_program <= len(aliases):
        raise LookupError(f'invalid saved Synth One program {saved_program}')
    pack, index = aliases[saved_program - 1]
    try:
        return packs[pack][index]
    except (IndexError, KeyError) as err:
        raise LookupError(f'missing Synth One dependency: pack {pack}, program {index}') from err


def ordered(directory, compiled):
    directory = Path(directory)
    cases = {(r['bank'], r['preset_index']): r
             for r in json.loads(Path(compiled).read_bytes())['cases']}
    entries = json.loads((directory / 'MANIFEST.json').read_bytes())['files']
    result = []
    for entry in sorted(entries, key=lambda b: b['name']):
        bank = entry['name']
        raw = (directory / bank).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry['sha256']:
            raise ValueError(f'bank digest mismatch: {bank}')
        rows = sorted(enumerate(json.loads(raw)), key=lambda r: r[1]['position'])
        for i, row in rows:
            case = cases.pop((bank, i))
            if (case['uid'], case['name'], case['source_sha256']) != (
                row['uid'], row['name'], entry['sha256']
            ):
                raise ValueError(f'compiler input mismatch: {bank} row {i}')
            result.append(case)
    if cases:
        raise ValueError('compiled presets outside manifest')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('legacy_assets', 'legacy_commands', 'library_assets', 'library_commands'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    a = ordered(args.legacy_assets, args.legacy_commands)
    b = ordered(args.library_assets, args.library_commands)
    aliases, supplement = reconcile(a, b)
    packs = {0: b, 1: supplement}
    for i, row in enumerate(a, 1):
        if signature(resolve(aliases, i, packs)) != signature(row):
            raise SystemExit(f'Synth One legacy program {i} did not round-trip')
    print(json.dumps({'legacy': len(a), 'library': len(b), 'exact_matches': len(a) - len(supplement),
                      'legacy_only': len(supplement), 'alias_bytes_u16': 2 * len(aliases),
                      'aliases': aliases}, indent=2))


if __name__ == '__main__':
    main()
