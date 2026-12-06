import ast, contextlib, io, re, subprocess, tempfile, types, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def build_check(symbols):
    node = next(n for n in ast.parse((ROOT/'tools/build.py').read_text()).body if isinstance(n, ast.FunctionDef) and n.name == 'check')
    ns = dict(re=re, APP_XIP=0x2000000, APP_CODE_MAX=100000, APP_SLOT=100000, LINE=re.compile('.'), rom_guard=types.SimpleNamespace(references=lambda _: []))
    exec(compile(ast.Module(body=[node], type_ignores=[]), 'actual-build-check', 'exec'), ns)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        errors, _ = ns['check'](bytes.fromhex('04818000'), symbols, '', '')
    return errors, out.getvalue()

def symbols(raw, reserve=0):
    return (f'02000000 T _start\n01c08000 B _bss_end\n01c20000 B _pool_start\n'
            f'{0x1c74000-raw:08x} B _pool_end\n{0x1c74000-reserve:08x} A _pool_limit\n')


def gate_functions():
    s = (ROOT/'tools/dnbox-gate.sh').read_text()
    parser = s[s.index('budget_from_log()'):s.index('fw_build()')]
    budget = s[s.index('budget()'):s.index('ui_defects()')]
    return parser + budget

class PoolBudget(unittest.TestCase):
    def test_normal_build_may_use_the_whole_pool(self):
        for raw in (0, 1, 511, 512, 8191, 8192, 8364):
            with self.subTest(raw=raw):
                errors, output = build_check(symbols(raw))
                self.assertFalse(errors)
                self.assertIn(f'pool margin: {raw} B\n', output)
                self.assertIn('pool reserve: 0 B\n', output)

    def test_only_canary_build_reserves_8k(self):
        for raw in (8191, 8192, 8193):
            with self.subTest(raw=raw):
                errors, output = build_check(symbols(raw, reserve=8192))
                self.assertEqual(bool(errors), raw < 8192)
                if raw >= 8192:
                    self.assertIn(f'pool margin: {raw - 8192} B\n', output)
                    self.assertIn('pool reserve: 8192 B\n', output)

    def test_real_linker_rejects_canary_overlap_and_pool_overflow(self):
        # Exercise the production linker declarations directly with only the
        # two relevant MEMORY banks and synthetic NOBITS input sections.
        script = (ROOT / 'firmware/app.ld').read_text()
        banks = '\n'.join(l for l in script.splitlines()
                          if re.match(r'^    (POOL|C1STK)\s', l))
        first = script.index('    .pool (NOLOAD)')
        rules = script[first:script.index('    .xpool (NOLOAD)', first)]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'pool.ld').write_text('MEMORY {\n' + banks + '\n}\nSECTIONS {\n' + rules + '}')
            for tail, canary, safe in ((0, 0, True), (-4, 0, False),
                                        (8192, 8192, True), (8188, 8192, False),
                                        (8192, 8188, False)):
                with self.subTest(tail=tail, canary=canary):
                    asm = f'.section .pool,"aw",@nobits\n.zero {0x20700 - tail}\n'
                    if canary:
                        asm += f'.section .pool_canary,"aw",@nobits\n.zero {canary}\n'
                    (d / 'pool.S').write_text(asm)
                    subprocess.run(['cc', '-c', 'pool.S', '-o', 'pool.o'], cwd=d, check=True)
                    r = subprocess.run(['ld', '-T', 'pool.ld', '-o', 'pool.elf', 'pool.o'],
                                       cwd=d, text=True, capture_output=True)
                    self.assertEqual(r.returncode == 0, safe, r.stderr)

    def test_invalid_pool_symbols_fail_closed(self):
        valid = symbols(8704)
        cases = [
            valid.replace('01c20000 B _pool_start\n',''),
            '\n'.join(l for l in valid.splitlines() if '_pool_end' not in l)+'\n',
            valid+'01c20000 B _pool_start\n',
            valid+valid.splitlines()[-1]+'\n',
            valid.replace('01c74000 A _pool_limit\n', ''),
            valid.replace('01c74000 A _pool_limit', '01c75000 A _pool_limit'),
            re.sub(r'^.* B _pool_end$', '01c1ffff B _pool_end', valid, flags=re.M),
            re.sub(r'^.* B _pool_end$', '01c74001 B _pool_end', valid, flags=re.M),
            valid.replace('01c20000 B _pool_start', '01c1ffff B _pool_start'),
        ]
        for case in cases:
            with self.subTest(symbols=case):
                errors, output = build_check(case)
                self.assertTrue(errors)
                self.assertNotRegex(output, r'pool margin:', 'invalid symbols must not emit a usable metric')

    def test_actual_build_output_through_both_model_gate(self):
        for bad_model in ('elite','pro'):
            for raw in (0, 511, 512, 8191):
                with self.subTest(model=bad_model, raw=raw), tempfile.TemporaryDirectory() as d:
                    p=Path(d)
                    for model in ('elite','pro'):
                        _, output=build_check(symbols(raw if model == bad_model else 512))
                        (p/f'{model}.log').write_text(output)
                    cmd=f'OUT={d};XIP_MIN=0;POOL_MIN=512;'+gate_functions()+'\nbudget_from_log "$OUT/elite.log" elite && budget_from_log "$OUT/pro.log" pro && budget'
                    result=subprocess.run(['bash','-c',cmd],capture_output=True,text=True)
                    self.assertEqual(result.returncode==0,raw>=512,result.stdout+result.stderr)

    def test_dev_validate_checks_physical_capacity(self):
        node = next(n for n in ast.parse((ROOT / 'tools/dev_validate.py').read_text()).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'budgets')
        ns = dict(re=re)
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'dev-validation', 'exec'), ns)
        prefix = 'app code area 1024 B, 10 B free\nRAM .data+.bss 20 B of 30\n'
        self.assertEqual(ns['budgets'](prefix + 'pool 100 B of 100\n')['pool_free'], 0)
        with self.assertRaises(ValueError):
            ns['budgets'](prefix + 'pool 101 B of 100\n')

    def test_missing_or_malformed_model_metrics_fail(self):
        for model in ('elite','pro'):
            for value in (None,'garbage','512\n512','999999999999999999999999'):
                with self.subTest(model=model,value=value), tempfile.TemporaryDirectory() as d:
                    p=Path(d)
                    for m in ('elite','pro'):
                        (p/f'{m}-xip.txt').write_text('0')
                        (p/f'{m}-pool.txt').write_text('512')
                    target=p/f'{model}-pool.txt'
                    if value is None: target.unlink()
                    else: target.write_text(value)
                    result=subprocess.run(['bash','-c',f'OUT={d};XIP_MIN=0;POOL_MIN=512;'+gate_functions()+'\nbudget'],capture_output=True,text=True)
                    self.assertNotEqual(result.returncode,0)

if __name__=='__main__': unittest.main()
