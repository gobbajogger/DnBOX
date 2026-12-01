"""Combined shared-control/batch proof. Execute only in root's host window."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys

d = Path(__file__).resolve().parent
f = d.parent / 'fmac-native-source'
out = d / 'host-verification-01'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
baseline_only = '--baseline-only' in sys.argv
assert set(sys.argv[1:]) <= {'--baseline-only'}
assert sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=f, text=True).strip() == 'e21542a9626c6d1c564fac52948190feb90ffe9d'
identities = json.loads((d / 'identities.json').read_text())
for name, value in identities['files'].items():
    assert sha(d / name) == value['sha256'], name
out.mkdir(exist_ok=True)
receipt = out / ('baseline-receipt.json' if baseline_only else 'host-receipt.json')
assert not receipt.exists(), 'Preserve previous receipts; use a fresh directory after any changed attempt'
prior = json.loads((f / 'docs/sound/synthone-idle-20261130/host-final/engine-candidate-command.json').read_text())
flags = [x for x in prior if x.startswith('-D') and not x.startswith('-DORIGINAL_USE_SOFT_FMA')]
common = ['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-ffunction-sections',
          '-fdata-sections', '-Werror=implicit-function-declaration', '-Ifirmware/src',
          '-Ifirmware/src/dsp/s1c', '-Iexperiments/original_synth', '-include', 'firmware/src/dsp/s1c/s1c_config.h']
deps = ['firmware/src/dsp/s1c/s1u.c', 'firmware/src/dsp/s1c/s1c_front.c', 'firmware/src/dsp/s1pack/s1pack.c',
        'firmware/src/app/s1c_part.c', 'firmware/src/dsp/dnbx_s1_envelope.c']
r = {'status': 'IN_PROGRESS', 'cwd': str(f), 'steps': [],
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


def private_source(name, source):
    text = source.read_text()
    mark = 'static __attribute__((noinline)) S1_GENERIC_CODE(voice_run_generic) float voice_run_generic('
    assert text.count(mark) == 1
    at = text.index('{', text.index(mark)) + 1
    text = text[:at] + '\n    ++test_generic_entries;' + text[at:]
    mark = 'static inline __attribute__((always_inline)) float voice_run_kernel_mode('
    assert text.count(mark) == 1
    at = text.index('{', text.index(mark)) + 1
    text = text[:at] + '\n    if (test_visit_active && !prepared) { unsigned j=(unsigned)(v-s->v); if(j>=6)abort(); ++test_kernel_visits[j]; }' + text[at:]
    mark = '    (void)prepared;\n    v->kc = S1C_KR;'
    assert text.count(mark) == 1
    text = text.replace(mark, '    if (test_scope_active) test_scope_record((int)(v-s->v),v->kc,mono,ft,v->fenv,prepared);\n' + mark)
    capture = '    int ft = prepared ? 0 : (int)P(FTYPE);'
    assert text.count(capture) == 1
    text = text.replace(capture, capture + '\n    if (test_capture_flip) { s->t[MONO] = -.5f; s->t[FTYPE] = 2.f; test_capture_flip = 0; ++test_capture_flips; }')
    path = out / (name + '.c')
    path.write_text(text)
    return path


def compile_engine(name):
    source = private_source(name, d / name / 's1c.c')
    exe = out / (name + '.exe')
    cmd = [*common, *flags, '-DCANDIDATE_BATCH=' + str(int(name == 'candidate')),
           '-DTEST_ENGINE_SOURCE="' + str(source) + '"', str(d / 'exercise.c'),
           *deps, '-Wl,--gc-sections', '-lm', '-o', str(exe)]
    step(name + '-compile', cmd)
    return exe


def run_engine(name, exe, selection=None, expected=0, message=None):
    result = out / (name + '.bin')
    cmd = [str(exe), str(d / 'factory.pack'), str(result)]
    if selection:
        cmd.append(selection)
    step(name, cmd, expected, message)
    r['outputs'][name] = {'path': str(result), 'bytes': result.stat().st_size, 'sha256': sha(result)}
    save()
    return result


def equal_outputs(name, left, right):
    assert left.read_bytes() == right.read_bytes(), name + ' bit/state/arena mismatch'
    r['outputs'][name] = {'bytes': left.stat().st_size, 'sha256': sha(left), 'bit_exact': True}
    save()


try:
    base_text = (d / 'base/s1c.c').read_text()
    candidate_text = (d / 'candidate/s1c.c').read_text()
    prefix = '\n#if DNBOX_DIAG_S1_INLINE_DISPATCH\n'
    assert base_text.split(prefix, 1)[0] == candidate_text.split(prefix, 1)[0], 'math/control prefix changed'
    def interval(text, start, end):
        a = text.index(start)
        return text[a:text.index(end, a)]
    assert interval(base_text, '            if(k==7u) S1CT_HOOK', '#else\n#if DNBOX_S1_VOICE_MAJOR') == interval(candidate_text, '            if(k==7u) S1CT_HOOK', '#else\n#if DNBOX_S1_VOICE_MAJOR'), 'worker publication suffix changed'
    assert interval(base_text, '                lower_term[k]=term;', '        if(!consumed) {') == interval(candidate_text, '                lower_term[k]=term;', '        if(!consumed) {'), 'worker recovery protocol changed'
    r['unchanged_source_regions'] = ['complete math/control prefix', 'worker publication suffix', 'worker recovery protocol']
    if baseline_only:
        exe = compile_engine('base')
        for case, selection in [('ranges', '--ranges'), ('scope', '--scope'), ('shared', '--shared'), ('trace', None)]:
            run_engine('base-' + case, exe, selection)
        run_engine('base-cost', exe, '--cost', 10, 'six-voice one-frame generic body entries=6')
        r['status'] = 'BASELINE_SEMANTICS_PASS_EXPECTED_SIX_ENTRY_COST_FAILURE'
    else:
        baseline_path = out / 'baseline-receipt.json'
        baseline = json.loads(baseline_path.read_text())
        assert baseline['status'] == 'BASELINE_SEMANTICS_PASS_EXPECTED_SIX_ENTRY_COST_FAILURE'
        assert baseline['inputs'] == r['inputs']
        for value in baseline['outputs'].values():
            assert sha(value['path']) == value['sha256']
        r['baseline_receipt_sha256'] = sha(baseline_path)
        exe = compile_engine('candidate')
        for case, selection in [('ranges', '--ranges'), ('scope', '--scope'), ('shared', '--shared'), ('trace', None), ('cost', '--cost')]:
            result = run_engine('candidate-' + case, exe, selection,
                                message='six-voice one-frame generic body entries=1' if case == 'cost' else None)
            equal_outputs(case, out / ('base-' + case + '.bin'), result)
        r['status'] = 'HOST_PASS_NATIVE_UNTESTED'
except Exception as error:
    r['status'] = 'FAILED'
    r['failure'] = repr(error)
    save()
    raise
save()
print(r['status'], flush=True)
