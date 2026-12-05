#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Record renderer invocations from keyboard edges and SMC dispatcher input."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

from PIL import Image

from run import exact_function, hook_once, native_clip_keys_source, verify_tree
from source_inventory import inventory, project_canvas


COMMON = ('X0X_BASS_PRESET_PREVIEW=1', 'X0X_BASS_TAGGED_SOUND=1', 'X0X_UI_SMALL_CANVAS=1')
PROFILES = {
    'production-tape': (*COMMON, 'X0X_SYNTHONE_PATCH=1', 'X0X_CANVAS_TAPE=1',
                        'X0X_CANVAS_TAPE_FINAL=1', 'DNBOX_UI_TAPE_THIN_RASTER=1',
                        'DNBOX_UI_TAPE_DMA_OVERLAY=1'),
    'alternate-striped': (*COMMON, 'X0X_SYNTHONE_PATCH=1'),
    'alternate-nonfinal-tape': (*COMMON, 'X0X_SYNTHONE_PATCH=1', 'X0X_CANVAS_TAPE=1'),
    'alternate-init-selector': (*COMMON, 'X0X_SYNTHONE_PATCH=0'),
}


def prepare(work, renderers):
    offsets = defaultdict(list)
    for index, row in enumerate(renderers):
        offsets[row['path']].append((row['opening'] + 1, index))
    for path, edits in offsets.items():
        path = work / path
        source = path.read_text()
        for offset, index in sorted(edits, reverse=True):
            source = source[:offset] + f' f1_route_seen[{index}] = 1; ' + source[offset:]
        path.write_text(source)
    gfx = work / 'firmware/src/gfx.c'
    source = gfx.read_text()
    cut = source.index('\nstatic ')
    gfx.write_text(source[:cut] +
                   f'\nstatic unsigned char f1_route_seen[{len(renderers)}];\n' +
                   source[cut:])
    ui = work / 'firmware/src/app/ui.c'
    marker = 'UI_DRAW void ui_frame(void)\n{'
    ui.write_text(hook_once(ui.read_text(), marker,
                            marker + '\n    memset(f1_route_seen, 0, sizeof f1_route_seen);'))
    host_tests = work / 'tests/host'
    source = (host_tests / 'smc_ui_test.c').read_text()
    # Reuse the real input setup and dispatcher helpers. Their unrelated full-canvas
    # test cases call APIs that the small production canvas omits.
    helpers = source[:source.index('static uint16_t before_fb[')]
    for stub in ('uint8_t smk_clip_lcd_draw(uint32_t w, uint32_t h)',
                 'uint8_t smk_ck_panel(uint32_t *p, uint32_t f)',
                 'uint8_t smk_ck_knobs_owned(void)'):
        helpers = hook_once(helpers, exact_function(helpers, stub), '')
    helpers += exact_function(source, 'static void audio_block(void)')
    (host_tests / 'inventory_smc_helpers.inc').write_text(helpers)
    main = project_canvas((work / 'firmware/src/app/main_fm1.c').read_text(), True)
    start = main.index('#define SMK_CLIP_BAND_ROWS')
    signature = 'uint8_t smk_clip_lcd_draw(uint32_t w, uint32_t h)'
    end = main.index(signature, start)
    banded_grid = main[start:end] + exact_function(main, signature)
    (host_tests / 'inventory_banded_clip_grid.inc').write_text(banded_grid)
    clip_keys = exact_function(main, 'uint8_t smk_ck_knobs_owned(void)') + native_clip_keys_source(main)
    (host_tests / 'inventory_banded_clip_keys.inc').write_text(clip_keys)


def profile(work, output, name, flags, renderers):
    output.mkdir()
    env = {key: value for key, value in os.environ.items() if not key.startswith(('X0X_', 'SMC_'))}
    patch = dict(flag.split('=') for flag in flags)['X0X_SYNTHONE_PATCH']
    env.update(X0X_S1C='1', X0X_SYNTHONE_PATCH=patch, X0X_HOST_LOAD='0',
               X0X_HOST_DEFS=' '.join('-D' + flag for flag in flags), SMC_UI_OUT=str(output),
               SMC_UI_TEST_FILE='tests/ui_inventory/production_routes.c')
    log_path = output / 'run.log'
    with log_path.open('x') as log:
        subprocess.run(['sh', 'tests/host/smc_ui_test.sh'], cwd=work, env=env,
                       stdout=log, stderr=subprocess.STDOUT, timeout=360, check=True)
    frames = {}
    for line in log_path.read_text().splitlines():
        if not line.startswith('PRODUCTION_ROUTE '):
            continue
        kind, route, *raw_indices = line.removeprefix('PRODUCTION_ROUTE ').split()
        indices = [int(index) for index in raw_indices]
        if (kind not in {'host-input', 'fixture-ram'} or route in frames or
                not indices or indices != sorted(set(indices)) or
                indices[0] < 0 or indices[-1] >= len(renderers)):
            raise ValueError('invalid route receipt: ' + route)
        path = output / (route + '.png')
        with Image.open(path) as image:
            rgb = image.convert('RGB')
            if image.format != 'PNG' or image.size != (240, 240) or all(a == b for a, b in rgb.getextrema()):
                raise ValueError('invalid physical-route framebuffer: ' + route)
            frames[route] = {'evidenceKind': kind, 'pixelsSha256': hashlib.sha256(rgb.tobytes()).hexdigest(),
                             'renderers': [renderers[index]['id'] for index in indices]}
    if not frames or set(frames) != {path.stem for path in output.glob('*.png')}:
        raise ValueError('incomplete physical-route receipts for ' + name)
    return {'flags': ['X0X_S1C=1', *flags], 'frames': frames,
            'observed': {kind: sorted({renderer for frame in frames.values()
                                       if frame['evidenceKind'] == kind for renderer in frame['renderers']})
                         for kind in ('host-input', 'fixture-ram')}}


def run(source, output, profiles):
    if output.exists() or output.is_relative_to(source):
        raise ValueError('new output outside source required')
    tree = verify_tree(source)
    manifest = inventory(source)
    work = output / 'source'
    shutil.copytree(source, work, symlinks=True,
                    ignore=shutil.ignore_patterns('.git', 'build', '__pycache__', 'node_modules', '.output'))
    fixture = Path(__file__).with_suffix('.c')
    shutil.copyfile(fixture, work / 'tests/ui_inventory/production_routes.c')
    prepare(work, manifest['renderers'])
    results = {name: profile(work, output / name, name, PROFILES[name], manifest['renderers'])
               for name in profiles}
    if verify_tree(source) != tree or inventory(source)['sources'] != manifest['sources']:
        raise ValueError('source changed during replay')
    report = {'status': 'PASS', 'tree': tree, 'sourceSha256': manifest['sources'],
              'runnerSha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'fixtureSha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
              'scope': 'Production keyboard and SMC input dispatch against simulated hardware and LCD. '
                       'Renderer invocation only. Alternate builds do not qualify the production profile.',
              'profiles': results, 'visualApproval': False}
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    for name, result in results.items():
        print(f"{name}: {len(result['frames'])} frames, "
              f"{len(result['observed']['host-input'])} input-driven renderer IDs, "
              f"{len(result['observed']['fixture-ram'])} fixture-RAM renderer IDs")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--profile', action='append', choices=PROFILES)
    args = parser.parse_args()
    run(args.source.resolve(), args.output.resolve(), args.profile or PROFILES)
