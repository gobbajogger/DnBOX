"""Offline contract tests; no emulator or firmware is executed."""
import importlib.util
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SPEC = importlib.util.spec_from_file_location('replay_walltime', Path(__file__).with_name('replay_walltime.py'))
if SPEC.origin and Path(SPEC.origin).exists():
    rw = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(rw)
else:
    rw = None


def evidence(mode):
    return {'mode': mode, 'pins': {k: 'a'*64 for k in
        ('firmware', 'emulator', 'flash', 'transport_tape', 'midi_tape', 'settings')},
        'window': {'start_tick': 100, 'stop_tick': 200, 'pcm_frames': 50,
                   'dma_events': 3, 'ordering_events': 4},
        'strict': True, 'no_skip': True, 'timing_overrides': False,
        'authoritative_dma': True, 'verification_status': 'passed',
        'hashes': {k: 'b'*64 for k in ('audio', 'dma', 'ordering', 'witness')}}


class WalltimeTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(rw, 'replay_walltime implementation is missing')

    def test_combined_process_is_not_reported_as_playback(self):
        ticks = iter([10., 17.])
        report = rw.run_phases([{'phases': ['boot_setup', 'guest_playback', 'export'],
                                 'argv': ['fake-emu']}],
            run=lambda *a, **k: subprocess.CompletedProcess(a[0], 0), clock=lambda: next(ticks))
        self.assertEqual(report['commands'][0]['wall_seconds'], 7.)
        self.assertEqual(report['commands'][0]['status'], 'passed')
        for name in ('boot_setup', 'guest_playback', 'export'):
            self.assertEqual(report['phases'][name], {'status': 'combined', 'execution_status': 'passed', 'wall_seconds': None})
        self.assertEqual(report['phases']['build']['status'], 'unknown')

    def test_combined_phase_preserves_failed_execution_status(self):
        ticks = iter([0., 2.])
        result = rw.run_phases([{'phases': ['boot_setup', 'guest_playback'], 'argv': ['x']}],
            run=lambda argv, **kw: subprocess.CompletedProcess(argv, 7), clock=lambda: next(ticks))
        self.assertEqual(result['phases']['guest_playback'].get('execution_status'), 'failed')
        self.assertIsNone(result['phases']['guest_playback']['wall_seconds'])

    def test_independent_phases_record_nonzero_failure_and_skip_later_commands(self):
        ticks = iter([1., 3., 3., 8.])
        results = iter([0, 9])
        report = rw.run_phases([
            {'phases': ['build'], 'argv': ['build']},
            {'phases': ['boot_setup'], 'argv': ['setup']},
            {'phases': ['guest_playback'], 'argv': ['emulator']}],
            run=lambda argv, **kw: subprocess.CompletedProcess(argv, next(results)),
            clock=lambda: next(ticks))
        self.assertEqual(report['phases']['build']['wall_seconds'], 2.)
        self.assertEqual(report['commands'][1]['returncode'], 9)
        self.assertEqual(report['commands'][1]['status'], 'failed')
        self.assertEqual(report['commands'][2]['status'], 'skipped')
        self.assertFalse(report['ok'])

    def test_timeout_and_spawn_error_have_status_and_duration(self):
        for error, status in [(subprocess.TimeoutExpired(['x'], 1), 'timeout'),
                              (FileNotFoundError('missing'), 'spawn_error')]:
            with self.subTest(status=status):
                def fail(*args, **kwargs):
                    raise error
                ticks = iter([0., 2.])
                result = rw.run_phases([{'phases': ['verification'], 'argv': ['x']}],
                                       run=fail, clock=lambda: next(ticks))
                self.assertEqual(result['commands'][0]['status'], status)
                self.assertEqual(result['commands'][0]['wall_seconds'], 2.)
                self.assertIsNone(result['commands'][0]['returncode'])

    def test_real_subprocess_cli_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp)/'plan.json'
            plan.write_text(json.dumps([{'phases': ['verification'],
                'argv': [sys.executable, '-c', 'raise SystemExit(6)']}]))
            p = subprocess.run([sys.executable, str(Path(SPEC.origin)), 'run', str(plan)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(json.loads(p.stdout)['commands'][0]['returncode'], 6)

    @unittest.skipUnless(Path('/proc').exists(), 'process-liveness check uses Linux procfs')
    def test_timeout_stops_descendants_of_shell_style_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp)/'child.pid'
            child = "import time; time.sleep(30)"
            parent = ("import subprocess,sys,time; from pathlib import Path; "
                      "p=subprocess.Popen([sys.executable,'-c',sys.argv[2]]); "
                      "Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(30)")
            pid = None
            try:
                result = rw.run_phases([{'phases': ['boot_setup', 'guest_playback'],
                    'argv': [sys.executable, '-c', parent, str(pidfile), child], 'timeout': 1}])
                self.assertEqual(result['commands'][0]['status'], 'timeout')
                pid = int(pidfile.read_text())
                status = Path(f'/proc/{pid}/stat')
                deadline = time.monotonic() + 1
                while status.exists() and status.read_text().split()[2] != 'Z':
                    if time.monotonic() >= deadline:
                        self.fail('timed out runner left a live descendant')
                    time.sleep(0.01)
            finally:
                if pidfile.exists():
                    pid = int(pidfile.read_text())
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass

    def test_bad_plan_rejected_before_any_command_runs(self):
        for plan in ([{'phases': ['gameplay'], 'argv': ['x']}],
                     [{'phases': ['build'], 'argv': []}],
                     [{'phases': ['build'], 'argv': ['x']}, {'phases': ['build'], 'argv': ['y']}],
                     [{'phases': ['build'], 'argv': 'shell string'}]):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                rw.run_phases(plan, run=lambda *a, **k: self.fail('invalid plan executed'))

    def test_equivalence_accepts_complete_matching_same_window_evidence(self):
        self.assertEqual(rw.equivalence(evidence('cold'), evidence('warm')),
                         {'equivalent': True, 'problems': []})

    def test_equivalence_rejects_each_changed_or_missing_pin_hash_and_window(self):
        for group in ('pins', 'hashes', 'window'):
            for key in evidence('warm')[group]:
                for missing in (False, True):
                    warm = evidence('warm')
                    if missing:
                        del warm[group][key]
                    else:
                        warm[group][key] = 999 if group == 'window' else 'c'*64
                    with self.subTest(group=group, key=key, missing=missing):
                        self.assertFalse(rw.equivalence(evidence('cold'), warm)['equivalent'])

    def test_equivalence_fails_closed_on_missing_invalid_or_unqualified_evidence(self):
        for key, value in [('strict', False), ('no_skip', False), ('timing_overrides', True),
                           ('authoritative_dma', False), ('verification_status', 'failed'),
                           ('mode', 'cold'), ('pins', {}), ('hashes', {}), ('window', {})]:
            warm = evidence('warm'); warm[key] = value
            with self.subTest(key=key):
                self.assertFalse(rw.equivalence(evidence('cold'), warm)['equivalent'])
        for mode in ('cold', 'warm'):
            cold, warm = evidence('cold'), evidence('warm')
            target = cold if mode == 'cold' else warm
            target['hashes']['audio'] = ''
            self.assertFalse(rw.equivalence(cold, warm)['equivalent'])
        cold, warm = evidence('cold'), evidence('warm')
        cold['window']['stop_tick'] = warm['window']['stop_tick'] = 99
        self.assertFalse(rw.equivalence(cold, warm)['equivalent'])

    def test_file_hashes_use_bytes_and_reject_empty_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp)/'artifact'
            artifact.write_bytes(b'abc')
            self.assertEqual(rw.hash_files({'audio': artifact}),
                {'audio': 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'})
            artifact.write_bytes(b'')
            with self.assertRaises(ValueError):
                rw.hash_files({'audio': artifact})

    def test_ram_and_flash_restore_do_not_prove_warm_restore(self):
        result = rw.restore_probe({'ram': True, 'flash': True})
        self.assertFalse(result['supported'])
        self.assertIn('core0', result['missing'])
        self.assertIn('event_cursors', result['missing'])
        coverage = {name: True for name in rw.RESTORE_COMPONENTS}
        self.assertFalse(rw.restore_probe(coverage)['supported'])
        self.assertTrue(rw.restore_probe(coverage, roundtrip_verified=True)['supported'])


if __name__ == '__main__':
    unittest.main()
