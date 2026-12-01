#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Verify immutable source bindings and run the actual preset import/render test."""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('routes', ROOT / 'tools/gen-synthone-mod-routes.py')
routes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(routes)
spec = importlib.util.spec_from_file_location('pack', ROOT / 'tools/pack_synthone_factory.py')
packer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packer)


def check(binary, out, banks, manifest, pack):
    out.mkdir(parents=True, exist_ok=True)
    rows, receipt = routes.verified_routes(banks, manifest, pack, out)
    expected = out / 'routes.txt'
    expected.write_text(''.join(f'{r["program"]} {r["route"]}\n' for r in rows))
    (out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    subprocess.run([str(binary), str(pack), str(expected)], check=True)
    print(f'Verified {receipt["ordered_native_commands"]} immutable native writes', flush=True)
    return rows, receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    legacy = a.out / 'legacy.pack'
    subprocess.run([sys.executable, str(ROOT / 'tools/pack_synthone_factory.py'), str(legacy)], check=True)
    legacy_rows, _ = check(a.binary, a.out / 'legacy', ROOT / 'assets/factory_banks/synthone',
                          ROOT / 'assets/factory_banks/synthone/MANIFEST.json', legacy)
    # A valid foreign pack with the same program count must not inherit stock
    # program-index metadata. Its absent app field defaults to cutoff.
    programs, banks, order = packer.load_programs(a.out / 'legacy/ORIGINAL-PRESET-COMMANDS.json')
    programs[0] = ('Foreign preset', programs[0][1])
    foreign = a.out / 'foreign.pack'
    foreign.write_bytes(packer.pack(programs, banks, order)[0])
    expected = a.out / 'foreign-routes.txt'
    expected.write_text(''.join(f'{i} 0\n' for i in range(len(programs))))
    subprocess.run([str(a.binary), str(foreign), str(expected)], check=True)
    stock_banks, stock_pack = os.environ.get('S1_MOD_STOCK_BANKS'), os.environ.get('S1_MOD_STOCK_PACK')
    if bool(stock_banks) != bool(stock_pack):
        p.error('S1_MOD_STOCK_BANKS and S1_MOD_STOCK_PACK must be supplied together')
    if stock_banks:
        stock_rows, receipt = check(a.binary, a.out / 'stock', Path(stock_banks),
                                   ROOT / 'tests/fixtures/synthone-modwheel/stock-manifest.json', Path(stock_pack))
        if routes.table(stock_rows) != (ROOT / 'firmware/src/app/s1_mod_routes.inc').read_text():
            raise ValueError('generated routing table differs from authenticated source')
        if receipt != json.loads((ROOT / 'tests/fixtures/synthone-modwheel/stock-routes.json').read_text()):
            raise ValueError('stock source receipt differs')
        if [r['route'] for r in legacy_rows] != [r['route'] for r in stock_rows[:694]]:
            raise ValueError('legacy/stock routing prefix differs')
    else:
        print('Stock906 source replay not run: set S1_MOD_STOCK_BANKS and S1_MOD_STOCK_PACK')


if __name__ == '__main__':
    main()
