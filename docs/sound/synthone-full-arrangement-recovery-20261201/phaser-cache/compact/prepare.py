#!/usr/bin/env python3
"""Admission-only revision; preserve the original cache sources and receipts."""
from pathlib import Path
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / 'phaser-cache-recovery'
PHASE = HERE.parent / 'phase-floor-native-source'
REL = Path('firmware/src/dsp/s1c')
prior = json.loads((ORIGINAL / 'identities.json').read_text())
assert prior['patch_sha256'] == 'ee3258e2cc3eee35562d58ce777cf70dfafea512b2a8790a9f111ac17f3cf7c8'
for name in ('receipt.json',):
    interval = HERE / 'interval-shared-base-verification-01' / name
    assert json.loads(interval.read_text())['status'] == 'INTEGER_INTERVAL_IDENTITY_PASS'
source = {}
base = {}
for name, hashes in prior['files'].items():
    source[name] = (ORIGINAL / 'candidate' / name).read_text()
    base[name] = (PHASE / REL / name).read_text()
    assert hashlib.sha256(source[name].encode()).hexdigest() == hashes['candidate']
    assert hashlib.sha256(base[name].encode()).hexdigest() == hashes['reference']

candidate = dict(source)
old = '''#if DNBOX_DIAG_S1_FIXED_WET_COEFFS
static inline __attribute__((always_inline)) int phaser_output_disjoint(const s1c *s, const float *out, unsigned n)
{
    /* Called only for 1..256 valid output frames. Unsigned distances avoid
     * overflowing endpoint additions or comparing unrelated pointers. */
    const uintptr_t at = (uintptr_t)out, state = (uintptr_t)s;
    return at - state >= sizeof *s && state - at >= n * sizeof *out;
}
#endif

'''
assert candidate['s1c.c'].count(old) == 1
candidate['s1c.c'] = candidate['s1c.c'].replace(old, '')
old = '''    float phaser_coefficients[2] = {-1.0f, 0.0f};
    float *phaser_cache = wet_coeffs_fixed && n - 1u < 256u && P(PHMIX) != 0.0f &&
        phaser_output_disjoint(s, outl, n) && phaser_output_disjoint(s, outr, n)
        ? phaser_coefficients : 0;'''
new = '''    float phaser_coefficients[2];
    phaser_coefficients[0] = -1.0f; /* A miss writes both before any hit. */
    /* Shift the two overlap intervals into one unsigned range. The frame
     * gate bounds pad and span; a mix bypass never reads the local cache. */
    const uintptr_t phaser_pad = n * sizeof *outl - 1u;
    const uintptr_t phaser_base = (uintptr_t)s - phaser_pad;
    const uintptr_t phaser_bound = sizeof *s + phaser_pad;
    float *phaser_cache = wet_coeffs_fixed && n - 1u < 256u &&
        (uintptr_t)outl - phaser_base >= phaser_bound &&
        (uintptr_t)outr - phaser_base >= phaser_bound
        ? phaser_coefficients : 0;'''
assert candidate['s1c.c'].count(old) == 1
candidate['s1c.c'] = candidate['s1c.c'].replace(old, new)

patch = revision = ''
ids = {'status': 'SOURCE_REVISION_HOST_PROOF_PENDING',
       'reference_commit': '271f496044bbb7162da0dc0b20111c51a4375a7c',
       'original_cache_commit': 'f56bcc68de82700a6140bea8c577ab2138b62cca',
       'original_cache_patch_sha256': prior['patch_sha256'], 'files': {},
       'unchanged_shared_unit': True}
for name in ('s1c.c', 's1u.c', 's1u.h'):
    for mode, data in (('base', base[name]), ('original', source[name]), ('candidate', candidate[name])):
        p = HERE / mode / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(data)
    path = str(REL / name)
    patch += f'diff --git a/{path} b/{path}\n'
    patch += ''.join(difflib.unified_diff(base[name].splitlines(True), candidate[name].splitlines(True),
                                        fromfile='a/' + path, tofile='b/' + path))
    if source[name] != candidate[name]:
        revision += f'diff --git a/{path} b/{path}\n'
        revision += ''.join(difflib.unified_diff(source[name].splitlines(True), candidate[name].splitlines(True),
                                               fromfile='a/' + path, tofile='b/' + path))
    ids['files'][name] = {'reference': hashlib.sha256(base[name].encode()).hexdigest(),
                         'original_cache': hashlib.sha256(source[name].encode()).hexdigest(),
                         'candidate': hashlib.sha256(candidate[name].encode()).hexdigest()}
header = (PHASE / REL / 's1c.h').read_bytes()
ids['unchanged_s1c_h_sha256'] = hashlib.sha256(header).hexdigest()
for mode in ('base', 'original', 'candidate'): (HERE / mode / 's1c.h').write_bytes(header)
(HERE / 'candidate.patch').write_text(patch)
(HERE / 'revision.patch').write_text(revision)
ids['patch_sha256'] = hashlib.sha256(patch.encode()).hexdigest()
ids['revision_sha256'] = hashlib.sha256(revision.encode()).hexdigest()
(HERE / 'identities.json').write_text(json.dumps(ids, indent=2) + '\n')
print(json.dumps(ids, indent=2))
