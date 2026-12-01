"""Serialized host proof. Preparation is separate; run only after a host grant."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys

d = Path(__file__).resolve().parent
f = d.parent / 'fmac-native-source'
rev = 'e21542a9626c6d1c564fac52948190feb90ffe9d'
out = d / 'host-verification-01'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
baseline_only = '--baseline-only' in sys.argv
assert set(sys.argv[1:]) <= {'--baseline-only'}
assert sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=f, text=True).strip() == rev
identities = json.loads((d / 'identities.json').read_text())
for name in ['base/s1c.c', 'candidate/s1c.c', 'exercise.c', 'shared-cases.inc', 'check.py', 'factory.pack']:
    assert sha(d / name) == identities['files'][name]['sha256'], name
out.mkdir(exist_ok=True)
receipt = out / ('baseline-receipt.json' if baseline_only else 'host-receipt.json')
assert not receipt.exists(), 'Preserve the existing receipt; choose a new verification directory for a changed run'
prior = json.loads((f / 'docs/sound/synthone-idle-20261130/host-final/engine-candidate-command.json').read_text())
flags = [x for x in prior if x.startswith('-D') and not x.startswith('-DORIGINAL_USE_SOFT_FMA')]
common = ['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-ffunction-sections',
          '-fdata-sections', '-Werror=implicit-function-declaration', '-Ifirmware/src',
          '-Ifirmware/src/dsp/s1c', '-Iexperiments/original_synth', '-include', 'firmware/src/dsp/s1c/s1c_config.h']
deps = ['firmware/src/dsp/s1c/s1u.c', 'firmware/src/dsp/s1c/s1c_front.c', 'firmware/src/dsp/s1pack/s1pack.c',
        'firmware/src/app/s1c_part.c', 'firmware/src/dsp/dnbx_s1_envelope.c']
r = {'status': 'IN_PROGRESS', 'base_commit': rev, 'cwd': str(f), 'steps': [],
     'inputs': {name: sha(d / name) for name in identities['files']}, 'outputs': {}}


def save():
    receipt.write_text(json.dumps(r, indent=2) + '\n')


def step(name, cmd, expected=0, message=None):
    result = sp.run(cmd, cwd=f, capture_output=True, text=True)
    log = out / (name + '.log')
    log.write_text(result.stdout + result.stderr)
    r['steps'].append({'name': name, 'argv': list(map(str, cmd)), 'exit_code': result.returncode,
                       'stdout': result.stdout, 'stderr': result.stderr, 'log_sha256': sha(log)})
    save()
    print(name, result.returncode, result.stdout, result.stderr, flush=True)
    assert result.returncode == expected, (name, result.returncode, expected)
    if message:
        assert message in result.stdout + result.stderr, (name, 'wrong failure reason')


def function_bounds(text, marker):
    start = text.index('{', text.index(marker))
    depth = 1
    end = start + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return start, end


def private_source(name, source, mutant=None):
    text = source.read_text()
    mark = '    (void)prepared;\n    v->kc = S1C_KR;'
    assert text.count(mark) == 1
    text = text.replace(mark, '    if (test_scope_active) test_scope_record((int)(v-s->v),v->kc,mono,ft,v->fenv,prepared);\n' + mark)
    capture = '    int ft = prepared ? 0 : (int)P(FTYPE);'
    assert text.count(capture) == 1
    text = text.replace(capture, capture + '\n    if (test_capture_flip) { s->t[MONO] = -.5f; s->t[FTYPE] = 2.f; test_capture_flip = 0; ++test_capture_flips; }')
    if mutant == 'early-threshold':
        old = 'if (--v->kc <= 0 && !steady_edge) {'
        assert text.count(old) == 1
        text = text.replace(old, 'if (--v->kc <= 1 && !steady_edge) {')
    elif mutant == 'prepared-as-generic':
        old = 'voice_update_controls(s, v, 1, 0, 0);'
        assert text.count(old) == 1
        text = text.replace(old, 'voice_update_controls(s, v, 0, 0, 0);')
    elif mutant == 'mono-truncate':
        old = 'int mono = prepared ? 0 : P(MONO) > 0.0f;'
        assert text.count(old) == 1
        text = text.replace(old, 'int mono = prepared ? 0 : (int)P(MONO) > 0;')
    elif mutant == 'pre-envelope':
        start = text.index('#if DNBOX_DIAG_S1_STEADY_EDGE\n    if (--v->kc <= 0 && !steady_edge) {')
        end = text.index('    int bl = P(BLE) > 0.0f;', start)
        block = text[start:end]
        text = text[:start] + text[end:]
        point = text.index('    /* Held attack and decay use the same recurrence as the generic envelope.')
        text = text[:point] + block + text[point:]
    elif mutant == 'postlude-first':
        a, b = function_bounds(text, 'void voice_update_prepared_controls(s1c *s, s1c_voice *v)')
        body = text[a:b]
        call = '    voice_update_controls(s, v, 1, 0, 0);\n'
        assert body.count(call) == 1
        body = body.replace(call, '')
        body = body[:-1] + call + '}'
        text = text[:a] + body + text[b:]
    elif mutant is not None:
        raise AssertionError(mutant)
    path = out / (name + '.c')
    path.write_text(text)
    return path


def compile_engine(name, source, mutant=None, outline_off=False):
    private = private_source(name, source, mutant)
    exe = out / (name + '.exe')
    selected = list(flags)
    if outline_off:
        disabled = ('DNBOX_DIAG_S1_OUTLINE_KR', 'DNBOX_DIAG_S1_LATE_FOLD', 'DNBOX_DIAG_S1_KR16')
        selected = [v for v in selected if not any(v.startswith('-D' + key + '=') for key in disabled)]
        selected += ['-D' + key + '=0' for key in disabled]
    cmd = [*common, *selected, '-DTEST_ENGINE_SOURCE="' + str(private) + '"', str(d / 'exercise.c'),
           *deps, '-Wl,--gc-sections', '-lm', '-o', str(exe)]
    step(name + '-compile', cmd)
    return exe


def run_engine(name, exe, selection=None, expected=0, message=None):
    result = out / (name + '.bin')
    cmd = [str(exe), str(d / 'factory.pack'), str(result)]
    if selection:
        cmd.append(selection)
    step(name, cmd, expected, message)
    if expected == 0:
        r['outputs'][name] = {'path': str(result), 'bytes': result.stat().st_size, 'sha256': sha(result)}
        save()
    return result


def equal_outputs(name, left, right):
    assert left.read_bytes() == right.read_bytes(), name + ' bit/state/arena mismatch'
    r['outputs'][name] = {'bytes': left.stat().st_size, 'sha256': sha(left), 'bit_exact': True}
    save()


try:
    if baseline_only:
        base = compile_engine('base', d / 'base/s1c.c')
        run_engine('base-scope', base, '--scope')
        run_engine('base-shared', base, '--shared')
        negatives = [
            ('early-threshold', '--scope', 14, 'wrong mixed control schedule'),
            ('mono-truncate', '--shared', 15, 'raw MONO must use original positive comparison'),
            ('prepared-as-generic', '--shared', 15, 'control received pre-envelope captured arguments'),
            ('pre-envelope', '--shared', 15, 'controls observed advanced filter envelope'),
            ('postlude-first', '--shared', 16, 'late-fold follows fresh coefficients and envelope'),
        ]
        for mutation, selection, code, message in negatives:
            exe = compile_engine(mutation, d / 'base/s1c.c', mutation)
            run_engine(mutation, exe, selection, code, message)
        run_engine('base-trace', base)
        r['status'] = 'BASELINE_PASS_ALL_NAMED_MUTANTS_REJECTED'
    else:
        baseline_path = out / 'baseline-receipt.json'
        baseline = json.loads(baseline_path.read_text())
        assert baseline['status'] == 'BASELINE_PASS_ALL_NAMED_MUTANTS_REJECTED'
        assert baseline['inputs'] == r['inputs']
        for output in baseline['outputs'].values():
            if 'path' in output:
                assert sha(output['path']) == output['sha256']
        r['baseline_receipt_sha256'] = sha(baseline_path)
        candidate = compile_engine('candidate', d / 'candidate/s1c.c')
        for case, selection in [('scope', '--scope'), ('shared', '--shared'), ('trace', None)]:
            candidate_output = run_engine('candidate-' + case, candidate, selection)
            equal_outputs(case, out / ('base-' + case + '.bin'), candidate_output)
        for name in ['base', 'candidate']:
            exe = compile_engine(name + '-outline-off', d / name / 's1c.c', outline_off=True)
            run_engine(name + '-outline-off-shared', exe, '--shared')
        equal_outputs('outline-off-shared', out / 'base-outline-off-shared.bin', out / 'candidate-outline-off-shared.bin')
        r['status'] = 'HOST_PASS_NATIVE_UNTESTED'
except Exception as error:
    r['status'] = 'FAILED'
    r['failure'] = repr(error)
    save()
    raise
save()
print(r['status'], flush=True)
