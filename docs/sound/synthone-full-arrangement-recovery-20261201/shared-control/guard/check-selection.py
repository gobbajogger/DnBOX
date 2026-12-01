"""Focused source-selection proof. Run only after root grants execution."""
from pathlib import Path
import hashlib
import itertools
import json
import re
import shlex
import subprocess as sp

d = Path(__file__).resolve().parent
out = d / 'selection-verification-01'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
flags_sha = '033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
flags_path = d.parent / 'recovery-runtime/nightly-direct-flags.txt'
identities = json.loads((d / 'identities.json').read_text())
for name, value in identities['files'].items():
    assert sha(d / name) == value['sha256'], name
assert sha(flags_path) == flags_sha
out.mkdir(exist_ok=True)
receipt = out / 'receipt.json'
assert not receipt.exists(), 'Preserve the existing run; use a new directory for any changed attempt'
r = {'status': 'IN_PROGRESS', 'flags_sha256': flags_sha,
     'inputs': {name: value['sha256'] for name, value in identities['files'].items()},
     'steps': [], 'negative_controls': [], 'matrix': []}


def save():
    receipt.write_text(json.dumps(r, indent=2) + '\n')


def run(name, arguments, cwd=None):
    result = sp.run(arguments, cwd=cwd, capture_output=True, text=True)
    (out / (name + '.stdout')).write_text(result.stdout)
    (out / (name + '.stderr')).write_text(result.stderr)
    r['steps'].append({'name': name, 'argv': arguments, 'cwd': str(cwd) if cwd else None, 'exit_code': result.returncode,
                       'stdout_sha256': sha(out / (name + '.stdout')),
                       'stderr_sha256': sha(out / (name + '.stderr'))})
    save()
    assert result.returncode == 0, (name, result.returncode, result.stderr)
    return result.stdout


def source_parts(text):
    anchor = '#define S1C_EDGE_FENCE(y) ((void)0)\n#endif\n\n'
    assert text.count(anchor) == 1
    declaration_start = text.index(anchor) + len(anchor)
    declaration_end = text.index('    (void)prepared;', declaration_start)
    wrapper_start = text.index('#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE\n/* Keep control-rate')
    wrapper_call_end = text.index('#if DNBOX_DIAG_S1_LATE_FOLD', wrapper_start)
    dispatch_start = text.index('#if DNBOX_DIAG_S1_OUTLINE_KR && DNBOX_DIAG_STEADY_VOICE\n        if (prepared)')
    dispatch_end = text.index('    }\n    int bl = P(BLE)', dispatch_start)
    return (text[declaration_start:declaration_end],
            text[wrapper_start:wrapper_call_end], text[dispatch_start:dispatch_end])


def fragment(text):
    declaration, wrapper, dispatch = source_parts(text)
    h = (d / 'reference/s1u.h').read_text()
    a = h.index('#if DNBOX_DIAG_S1_SETUP_SRAM && defined(__PI32V2__) && !defined(DNBOX_S1_GENERIC_XIP)')
    b = h.index('#endif', a) + len('#endif')
    return ('typedef struct { int unused; } s1c;\ntypedef struct { int unused; } s1c_voice;\n'
            + h[a:b] + '\n' + declaration
            + '    (void)s; (void)v; (void)prepared; (void)mono; (void)ft;\n}\n'
            + wrapper + '}\n#endif\n'
            + 'static void test_dispatch(s1c *s, s1c_voice *v, int prepared, int mono, int ft)\n{\n'
            + dispatch + '}\n')


def normalize(text):
    return re.sub(r'\s+', ' ', text).strip()


def preprocess(name, path, flags):
    return run(name, ['cc', '-std=c11', '-E', '-P', *flags, str(path)])


def selection(text, expected):
    actual = len(re.findall(r'\bvoice_update_shared_controls\s*\(', text))
    if actual != (3 if expected else 0):
        raise ValueError('shared helper selection mismatch: expected ' + str(expected) + ', occurrences=' + str(actual))


def case_flags(native, outline, steady, setup, inline, generic):
    result = ['-D' + name + '=' + str(value) for name, value in [
        ('DNBOX_DIAG_S1_OUTLINE_KR', outline), ('DNBOX_DIAG_STEADY_VOICE', steady),
        ('DNBOX_DIAG_S1_SETUP_SRAM', setup), ('DNBOX_DIAG_S1_INLINE_DISPATCH', inline)]]
    result += ['-D__PI32V2__=1'] if native else ['-U__PI32V2__']
    result += ['-UDNBOX_S1_GENERIC_XIP'] if generic is None else ['-DDNBOX_S1_GENERIC_XIP=' + str(generic)]
    return result


try:
    paths = {}
    for name in ['original', 'old', 'candidate']:
        source = (d / name / 's1c.c').read_text()
        path = out / (name + '-selection.c')
        path.write_text(fragment(source))
        paths[name] = path
    old = (d / 'old/s1c.c').read_text()
    candidate = (d / 'candidate/s1c.c').read_text()
    def arithmetic(text):
        a = text.index('    (void)prepared;\n    v->kc = S1C_KR;')
        b = text.index('\n}\n\n#if DNBOX_DIAG_S1_LATE_FOLD', a)
        return text[a:b]
    def postlude(text):
        a = text.index('void voice_update_prepared_controls(s1c *s, s1c_voice *v)')
        a = text.index('#if DNBOX_DIAG_S1_LATE_FOLD', a)
        b = text.index('\n}\n#endif\n\n#if DNBOX_DIAG_STEADY_VOICE', a)
        return text[a:b]
    def captures(text):
        a = text.index('    int mono = prepared ? 0 : P(MONO) > 0.0f;')
        b = text.index('    /* Held attack and decay use the same recurrence', a)
        return text[a:b]
    assert arithmetic(old) == arithmetic(candidate), 'control arithmetic changed'
    assert postlude(old) == postlude(candidate), 'prepared postlude changed'
    assert captures(old) == captures(candidate), 'caller mono/filter captures changed'
    r['unchanged_source_regions'] = ['control arithmetic', 'prepared late-fold/KR16 postlude', 'caller mono/filter captures']
    for label, setup, inline, generic in [('setup-off', 0, 1, None), ('inline-off', 1, 0, None),
                                          ('generic-defined-zero', 1, 1, 0), ('generic-defined-one', 1, 1, 1)]:
        text = preprocess('negative-' + label, paths['old'], case_flags(1, 1, 1, setup, inline, generic))
        try:
            selection(text, False)
        except ValueError as error:
            assert str(error) == 'shared helper selection mismatch: expected False, occurrences=3'
            r['negative_controls'].append({'case': label, 'named_rejection': str(error)})
        else:
            raise AssertionError('old unsafe candidate unexpectedly passed ' + label)
        save()
    for number, row in enumerate(itertools.product([0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [None, 0, 1])):
        native, outline, steady, setup, inline, generic = row
        expected = bool(outline and steady and (not native or (setup and generic is None and inline)))
        flags = case_flags(*row)
        name = 'matrix-' + str(number).zfill(2)
        selected = preprocess(name + '-candidate', paths['candidate'], flags)
        selection(selected, expected)
        if native and expected:
            assert 'section(".text.s1_generic_sram." "voice_update_shared_controls")' in selected
        run(name + '-syntax', ['cc', '-std=c11', '-fsyntax-only', '-Werror=implicit-function-declaration',
                               '-Wno-attributes', *flags, str(paths['candidate'])])
        reference = 'old' if expected else 'original'
        other = preprocess(name + '-' + reference, paths[reference], flags)
        assert normalize(selected) == normalize(other), (name, 'selected fallback/reference differs')
        r['matrix'].append({'native': native, 'outline': outline, 'steady': steady, 'setup': setup,
                            'inline_dispatch': inline, 'generic_xip': generic, 'shared': expected,
                            'reference': reference, 'selected_text_sha256': hashlib.sha256(selected.encode()).hexdigest()})
        save()
    production = shlex.split(flags_path.read_text()) + ['-D__PI32V2__=1']
    old_selected = preprocess('production-033e-old', paths['old'], production)
    new_selected = preprocess('production-033e-candidate', paths['candidate'], production)
    selection(new_selected, True)
    assert normalize(old_selected) == normalize(new_selected), 'production 033e selection changed'
    run('production-033e-syntax', ['cc', '-std=c11', '-fsyntax-only', '-Werror=implicit-function-declaration',
                                 '-Wno-attributes', *production, str(paths['candidate'])])
    r['production_033e_selection_identical'] = True
    # Preprocess the complete actual sources with a host preprocessor, using
    # pinned native -D/-I inputs and explicit PI32, then the previous host inputs.
    # This proves selected-token identity; it is not native object generation.
    native = json.loads((d / 'reference/native-command.json').read_text())
    assert all(flag in native['command'] for flag in shlex.split(flags_path.read_text()))
    def preprocessing_arguments(command):
        selected = []
        i = 1
        while i < len(command):
            arg = command[i]
            if arg in ('-include', '-idirafter', '-isystem'):
                selected.extend(command[i:i+2]); i += 2; continue
            if arg.startswith(('-D', '-U', '-I')):
                selected.append(arg)
            i += 1
        return selected
    native_cwd = Path(native['cwd'])
    native_flags = preprocessing_arguments(native['command']) + ['-D__PI32V2__=1',
        '-I' + str(native_cwd / 'firmware/src/dsp/s1c')]
    host_command = json.loads((d / 'reference/host-command.json').read_text())
    host_flags = [flag for flag in preprocessing_arguments(host_command) if not flag.startswith('-DORIGINAL_USE_SOFT_FMA')]
    host_flags += ['-U__PI32V2__', '-Ifirmware/src/dsp/s1c', '-include', 'firmware/src/dsp/s1c/s1c_config.h']
    for name, selected_flags, cwd in [('native-033e', native_flags, native_cwd),
                                      ('host-prior', host_flags, d.parent / 'fmac-native-source')]:
        selected_texts = []
        for version in ['old', 'candidate']:
            text = run('whole-' + name + '-' + version,
                       ['cc', '-std=c11', '-E', '-P', *selected_flags, str(d / version / 's1c.c')], cwd)
            selected_texts.append(normalize(text))
        assert selected_texts[0] == selected_texts[1], name + ' whole selected translation unit changed'
        r[name + '_whole_selected_tokens_sha256'] = hashlib.sha256(selected_texts[0].encode()).hexdigest()
        save()
    r['status'] = 'FOCUSED_SELECTION_PASS_NO_NATIVE_IMAGES_BUILT'
except Exception as error:
    r['status'] = 'FAILED'
    r['failure'] = repr(error)
    save()
    raise
save()
print(r['status'], 'matrix_rows=' + str(len(r['matrix'])), 'named_rejections=' + str(len(r['negative_controls'])))
