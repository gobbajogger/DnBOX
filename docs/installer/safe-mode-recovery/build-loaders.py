#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Build the two recovery-only RAM updaters with the original JieLi recipe.

No application, immutable bootloader, package, or device is written here.
The caller supplies the already authenticated Synth One bank and toolchain.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--bank', type=Path, required=True)
    parser.add_argument('--record', type=Path, required=True)
    args = parser.parse_args()
    bank = args.bank.resolve()
    if bank.stat().st_size != 85380 or sha(bank) != 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43':
        raise SystemExit('Expected the authenticated 906-preset bank')
    os.environ['JIELI_TOOLCHAIN'] = str(args.toolchain.resolve())
    os.environ['DNBOX_LOCAL_S1_906_PACK'] = str(bank)
    import build

    build.BOARD = 'smk37'
    build.CFLAGS += ['-DDNBOX_DIAG_S1_906_SPLIT=1', '-DDNBOX_SAFE_MODE_RECOVERY=1']
    sources = sorted({*ROOT.joinpath('firmware/loader').glob('*.[ch]'),
                      *ROOT.joinpath('firmware/loader').glob('*.S'),
                      *ROOT.joinpath('firmware/loader').glob('*.ld'),
                      *ROOT.joinpath('firmware/hal').glob('*.[ch]'),
                      ROOT / 'firmware/src/ota.c', ROOT / 'firmware/src/usb.c',
                      ROOT / 'tools/build.py'})
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    record = {
        'schema': 1,
        'profile': 'dnbox-safe-mode-recovery-v1',
        'build_scope': 'RAM update loader only; application and all other package payloads unchanged',
        'compiler_defines': ['BOARD_SMK37=1', 'DNBOX_DIAG_S1_906_SPLIT=1',
                             'DNBOX_INSTALL_S1_906=1', 'DNBOX_SAFE_MODE_RECOVERY=1'],
        'sources_sha256': hashes,
        'models': [],
        'hardware_access': False,
    }
    baseline = {
        'elite': ('2d81d004abf315fc9e97c977b6db6c80f7be54f1d4c7595e235738b3e133a534', 8542),
        'pro': ('2345ebc14d5005a9300cad8019c7b98afd0fdeb4427b49bd95a1fe53390e2d87', 8539),
    }
    for model in ('elite', 'pro'):
        build.MODEL = model
        build.BOARD_DEFS['smk37'] = ['-DBOARD_SMK37=1', f'-DSMK_MODEL="SMK-37 {model.title()}"']
        build.LDR = build.OUT / 'safe-mode-recovery-loader' / model
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            build.build_loader()
        lines = output.getvalue().splitlines()
        bss = re.search(r'bss end (0x[0-9a-f]+)', output.getvalue())
        if not bss or int(bss[1], 16) > build.LOADER_LOAD + 0x14000:
            raise SystemExit('Recovery loader exceeds the RAM allocation')
        ota, loader = build.LDR / 'ota.bin', build.LDR / 'loader.bin'
        record['models'].append({
            'model': model, 'baseline_source': 'd42b93372037b3e7735ce94f38ac7d5494b563ac',
            'baseline_ota_sha256': baseline[model][0], 'baseline_ota_bytes': baseline[model][1],
            'candidate_ota_sha256': sha(ota), 'candidate_ota_bytes': ota.stat().st_size,
            'candidate_loader_sha256': sha(loader), 'candidate_loader_bytes': loader.stat().st_size,
            'loader_ram_start': build.LOADER_LOAD, 'loader_bss_end': int(bss[1], 16),
            'loader_ram_limit': build.LOADER_LOAD + 0x14000,
            'compiler_output': lines,
        })
        print(model + ': ' + '; '.join(lines))
    if hashes != {str(p.relative_to(ROOT)): sha(p) for p in sources}:
        raise SystemExit('Native source changed during the build; discard these outputs')
    args.record.parent.mkdir(parents=True, exist_ok=True)
    args.record.write_text(json.dumps(record, indent=2) + '\n')
    print(args.record)


if __name__ == '__main__':
    main()
