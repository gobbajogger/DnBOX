#!/usr/bin/env python3
"""Sequential host proof. Run only after the parent's compute grant."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess as sp
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / 'phase-floor-native-source'
REV = '271f496044bbb7162da0dc0b20111c51a4375a7c'
NATIVE = ROOT / 'recovery-runtime/phase-floor-native/recovery-phase-floor-elite'

def identity(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists(): raise ValueError('Use a fresh evidence directory')
    assert sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=SRC, text=True).strip() == REV
    assert not sp.check_output(['git', 'diff', 'HEAD', '--', 'firmware'], cwd=SRC)
    prepared = json.loads((HERE / 'identities.json').read_text())
    for name, hashes in prepared['files'].items():
        assert identity(SRC / 'firmware/src/dsp/s1c' / name)['sha256'] == hashes['reference']
        assert identity(HERE / 'base' / name)['sha256'] == hashes['reference']
        assert identity(HERE / 'candidate' / name)['sha256'] == hashes['candidate']
        assert identity(HERE / 'original' / name)['sha256'] == hashes['original_cache']
    for variant_name in ('base', 'original', 'candidate'):
        assert identity(HERE / variant_name / 's1c.h')['sha256'] == prepared['unchanged_s1c_h_sha256']
    assert identity(HERE / 'candidate.patch')['sha256'] == prepared['patch_sha256']
    prior = ROOT / 'phase-floor-recovery/host-verification-02/receipt.json'
    assert identity(prior)['sha256'] == 'e1515c8b3ec3dd3c43583830f9acd2ac196decfdf3fa9aea95726632749e205e'
    command = next(step['command'] for step in json.loads(prior.read_text())['steps']
                   if step['name'] == 'compile-on-engine-candidate')
    flags = [arg.replace(str(ROOT / 'placement-native-source'), str(SRC))
             for arg in command[:next(i for i, arg in enumerate(command) if arg.startswith('-DTEST_ENGINE_SOURCE'))]]
    assert '-ffp-contract=off' in flags and '-fno-fast-math' in flags
    flags += ['-Werror=implicit-function-declaration']
    native_commands = [json.loads(line)['command'] for line in (NATIVE / 'native.commands.jsonl').read_text().splitlines()]
    native = {}
    for unit in ('s1c', 's1u'):
        target = f'firmware/src/dsp/s1c/{unit}.c'
        matches = [cmd for cmd in native_commands if target in cmd]
        assert len(matches) == 1
        native[unit] = matches[0]
        definitions = [arg for arg in matches[0] if arg.startswith(('-DDNBOX_', '-DS1C_', '-DX0X_CORE_PLAN='))]
        assert all(arg in flags for arg in definitions), [arg for arg in definitions if arg not in flags]
    assert identity(NATIVE / 'flags.txt')['sha256'] == '033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
    driver = ROOT / 'dsp-recovery/exercise.c'
    pack = ROOT / 'dsp-recovery/factory.pack'
    oracle = ROOT / 'phaser-recovery/differential.c'
    assert identity(driver)['sha256'] == 'eeb72a9096e7068641bc8d3619b8ac1021c6b313947321916d953e6b7ac8003a'
    assert identity(pack)['sha256'] == 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
    common_sources = [SRC / name for name in ('firmware/src/dsp/s1c/s1c_front.c',
        'firmware/src/dsp/s1pack/s1pack.c', 'firmware/src/app/s1c_part.c', 'firmware/src/dsp/dnbx_s1_envelope.c')]
    inputs = [HERE / name for name in ('prepare.py', 'check.py', 'engine.c', 'cache-oracle.c',
        'unit-wrapper.c', 'TEST-PLAN.md', 'identities.json', 'candidate.patch')]
    inputs += [driver, pack, oracle, prior, NATIVE / 'native.commands.jsonl', NATIVE / 'flags.txt']
    inputs += [HERE / 'interval.c', HERE / 'interval_shared_base.c', HERE / 'check_interval.py', HERE / 'check_interval_shared_base.py', HERE / 'interval-verification-01/receipt.json', HERE / 'interval-shared-base-verification-01/receipt.json', HERE / 'revision.patch', ROOT / 'phaser-cache-recovery/host-verification-01/receipt.json']
    inputs += [SRC / name for name in ('firmware/src/dsp/s1c/s1c_config.h', 'firmware/src/dsp/s1c/s1c.h',
        'firmware/src/dsp/fastmath.h', 'firmware/hal/fm_mac.h')]
    out.mkdir(parents=True)
    receipt = {'status': 'RUNNING', 'reference_commit': REV, 'native_commands': native,
        'compiler': identity(flags[0]), 'compiler_version': sp.check_output([flags[0], '--version'], text=True).splitlines()[0],
        'flags': flags, 'inputs': [identity(p) for p in inputs], 'common_sources': [identity(p) for p in common_sources],
        'variants': {}, 'steps': [], 'native_builds': 0, 'native_probes': 0, 'full_guests': 0}

    def save(): (out / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')

    def step(name, cmd, expected=0):
        cmd = list(map(str, cmd)); start = time.monotonic()
        result = sp.run(cmd, cwd=SRC, text=True, capture_output=True)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr)
        receipt['steps'].append({'name': name, 'command': cmd, 'cwd': str(SRC),
            'returncode': result.returncode, 'expected_returncode': expected,
            'wall_seconds_diagnostic_only': time.monotonic() - start, 'log': identity(log)})
        save()
        if result.returncode != expected:
            receipt['status'] = 'FAILED'; save()
            raise RuntimeError((name, result.returncode, result.stdout[-1200:], result.stderr[-1200:]))
        return result

    def variant(name, source_variant, counted=True, mutate=None):
        directory = out / name; directory.mkdir()
        for file in ('s1c.c', 's1u.c', 's1u.h', 's1c.h'):
            data = (HERE / source_variant / file).read_text()
            if mutate and file == 's1c.c': data = mutate(data)
            if counted and file == 's1u.c':
                marker = '#define S1U_TWO_PI 6.28318530718f'
                assert data.count(marker) == 1
                data = data.replace(marker, marker + '\nuint64_t phaser_test_exp_calls;\n'
                    'static float phaser_test_exp(float x) { ++phaser_test_exp_calls; return expf(x); }\n')
                expression = 'expf(-3.14159f * width / sr)'
                assert data.count(expression) == 1
                data = data.replace(expression, 'phaser_test_exp(-3.14159f * width / sr)')
                if name == 'mutant-bypass':
                    early = '    if (pm == 0.0f) return;'
                    assert data.count(early) == 1
                    data = data.replace(early, '    if (pm == 0.0f) { (void)phaser_test_exp(-3.14159f * width / sr); return; }')
            (directory / file).write_text(data)
        receipt['variants'][name] = {'source_variant': source_variant, 'counter_only': counted and mutate is None and not name.startswith('mutant'),
            'files': [identity(directory / f) for f in ('s1c.c', 's1u.c', 's1u.h', 's1c.h')]}
        save(); return directory

    def engine(name, directory, candidate, extra=True):
        exe, trace = out / (name + '.exe'), out / (name + '.bin')
        extra_flags = [f'-DCACHE_CANDIDATE={int(candidate)}', f'-DENGINE_DRIVER="{driver}"'] if extra else []
        step(name + '-build', [flags[0], '-I' + str(directory), *flags[1:],
            f'-DTEST_ENGINE_SOURCE="{directory / "s1c.c"}"', *extra_flags,
            HERE / 'engine.c' if extra else driver, directory / 's1u.c', *common_sources,
            '-Wl,--gc-sections', '-lm', '-o', exe])
        return exe, trace

    # First create a real baseline that succeeds normally, then reject its
    # measured16-call cost against the requested one-call criterion.
    baseline = variant('reference-counted', 'base')
    base_exe, base_trace = engine('reference-counted', baseline, False)
    step('baseline-red-cost', [base_exe, pack, out / 'baseline-red.bin', 'witness'], expected=10)
    step('reference-counted', [base_exe, pack, base_trace])
    candidate = variant('candidate-counted', 'candidate')
    cand_exe, cand_trace = engine('candidate-counted', candidate, True)
    step('candidate-green-cost', [cand_exe, pack, out / 'candidate-green.bin', 'witness'])
    step('candidate-counted', [cand_exe, pack, cand_trace])
    original = variant('original-cache-counted', 'original')
    orig_exe, orig_trace = engine('original-cache-counted', original, True)
    step('original-cache-counted', [orig_exe, pack, orig_trace])
    assert base_trace.read_bytes() == cand_trace.read_bytes() == orig_trace.read_bytes(), 'actual engine/state/arena mismatch'
    old_receipt = ROOT / 'phaser-cache-recovery/host-verification-01/receipt.json'
    assert identity(old_receipt)['sha256'] == 'c6f0ad7bac0116e96424dbee93428c6ff7d2d6842555aab317ec6db7819610c2'
    assert identity(cand_trace)['sha256'] == 'c97871996fd088d39e426a191277c145cb78ead197c91d59696b22ee0e29ee19'
    receipt['extended_trace'] = {'reference': identity(base_trace), 'original_cache': identity(orig_trace), 'candidate': identity(cand_trace), 'equal': True}
    for name, mode, candidate_flag in (('reference-ordinary', 'base', False), ('candidate-ordinary', 'candidate', True)):
        plain = variant(name, mode, counted=False)
        exe, trace = engine(name, plain, candidate_flag, extra=False)
        step(name, [exe, pack, trace])
        data = trace.read_bytes()
        assert len(data) == 9116528
        assert hashlib.sha256(data).hexdigest() == '1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663'
        assert base_trace.read_bytes()[:len(data)] == data
        receipt[name] = identity(trace); save()

    def exact_replace(old, new):
        def mutate(data):
            assert data.count(old) == 1
            return data.replace(old, new)
        return mutate
    old_call = 's1u_phaser_run_cached(&s->ph, &L, &R, P(PHMIX), P(PHRATE), P(PHW), P(PHFB), s->sr, phaser_cache);'
    mutations = [
        ('mutant-target', exact_replace(old_call, old_call.replace('P(PHW)', '(phaser_cache ? s->t[PHW] : P(PHW))')), 0),
        ('mutant-moving', exact_replace('phaser_cache = wet_coeffs_fixed &&', 'phaser_cache ='), 10),
        ('mutant-alias', exact_replace('(uintptr_t)outl - phaser_base >= phaser_bound &&\n        (uintptr_t)outr - phaser_base >= phaser_bound', '1'), 10),
        ('mutant-bypass', None, 10),
    ]
    receipt['mutants'] = []
    for name, mutate, expected in mutations:
        unit = variant(name, 'candidate', mutate=mutate)
        exe, trace = engine(name, unit, True)
        result = step(name, [exe, pack, trace], expected=expected)
        good, bad = base_trace.read_bytes(), trace.read_bytes()
        first = next((i for i, (x, y) in enumerate(zip(good, bad)) if x != y), None)
        if name != 'mutant-bypass': assert first is not None, 'mutant did not alter observed DSP bytes'
        else: assert 'zero-mix-finite-width' in result.stdout, 'bypass mutation not rejected by defined zero-mix witness'
        receipt['mutants'].append({'name': name, 'first_mismatch_offset': first, 'trace': identity(trace),
            'normal_returncode': result.returncode}); save()

    for libm in (False, True):
        family = 'libm' if libm else 'fastmath'
        libraries = []
        for name, directory, selected in (('reference', baseline, False), ('candidate', candidate, True)):
            so = out / (family + '-' + name + '.so')
            step(f'{family}-{name}-build', [flags[0], '-I' + str(directory), *flags[1:],
                '-fPIC', '-shared', '-fvisibility=hidden', '-fsanitize=undefined,float-cast-overflow', '-fno-sanitize-recover=all',
                f'-DCACHE_CANDIDATE={int(selected)}', *(['-DLIBM_MODE=1'] if libm else []),
                f'-DTEST_UNIT_SOURCE="{directory / "s1u.c"}"', HERE / 'unit-wrapper.c', '-lm', '-o', so])
            libraries.append(so)
        exe = out / (family + '-oracle')
        step(f'{family}-oracle-build', [*flags, f'-DPUBLIC_ORACLE="{oracle}"', HERE / 'cache-oracle.c', '-ldl', '-lm', '-o', exe])
        step(f'{family}-public-and-cache', [exe, 'public', *libraries])
    receipt['status'] = 'HOST_EXACTNESS_PASS_NATIVE_UNMEASURED'; save()
    print(json.dumps({'status': receipt['status'], 'trace': receipt['extended_trace'], 'receipt': identity(out / 'receipt.json')}, indent=2))

if __name__ == '__main__': main()
