#!/usr/bin/env python3
"""Offline-friendly replay timing and warm/cold evidence gate (no snapshot engine).

run PLAN.json: PLAN is a list of {phases: [...], argv: [...], cwd?: str,
 env?: {name: value}, timeout?: seconds}. Env overlays the current environment.
 Use phases build, boot_setup, guest_playback, export, verification. Wrap the
 existing run-sram-gated.sh as [boot_setup, guest_playback, export, verification]
 because it combines those operations; separate build/staging commands when
 available. Omitted phases are unknown; combined phase durations are unknown.
 stdout/stderr of children go to stderr so stdout remains a JSON receipt.
 Caller owns slot authorization, pins, sanitized argv and durable log capture.

hash FILES.json: mapping of labels to local nonempty artifact paths -> SHA256.
compare COLD.json WARM.json: see equivalence() for required evidence fields.
 Hash only the same absolute guest-tick window, with identical sample/event
 counts and extraction convention; never compare a warm suffix to a full cold
 capture. DMA means the authoritative strict DMA stream, not a host estimator.
 ordering includes transport/MIDI consumption order; witness includes admission,
 SRAM execution and reset/epoch evidence for that window. Canonical extraction
 must preserve event order, timing and reset/epoch history. Hashing doesn't prove
 those semantic claims: an independent verifier must produce/admit the receipts.

probe COVERAGE.json: explicit tool capability evidence, never inferred from RAM.
 Source inspection of recovered public fm1-live (d4afcda + witness/public-port
 patches): main.rs Opts/parse_args/make/shot expose flash restore and DUMPRAM,
 machine.rs restore_sectors restores flash only. shot creates Machine and local
 USB/event queues afresh. No full restore API was found for both cores, clocks,
 DMA/peripherals and input cursors. RAM and flash alone cannot qualify warm start.
 This assessment is source inspection, not a snapshot roundtrip experiment.

Decisive A/B, only after the emulator slot is free and full restore is supported:
 1. Measure repeated cold runs with pinned build/emulator/initial flash/settings
    and transport/MIDI tapes. Split build/setup/playback/export/verification at
    genuine runner boundaries; combined --shot cannot prove boot dominance.
 2. Establish boot/setup dominates measured end-to-end wall time enough to justify
    restore work; build caching alone is a separate optimization.
 3. Save a quiescent pre-play point with all RESTORE_COMPONENTS, including pending
    interrupts, clocks, cache/JIT timing state, DMA epoch, peripheral FIFOs and
    transport/MIDI cursors. Verify a full save/restore roundtrip first.
 4. A=cold boot to that point then replay [start_tick,stop_tick); B=restore that
    point then replay the identical remaining tape in absolute guest time.
    Require strict/no-skip/no timing overrides and independent verification.
    Compare audio, authoritative DMA, ordered events and execution/admission
    witness hashes plus pins, tick bounds and counts with compare. Any missing
    evidence or mismatch rejects equivalence. Repeat paired A/B with unchanged
    inputs; include restore and export in B's wall cost, report median/range and
    end-to-end saving. No warm speedup or equivalence is asserted by this module.
 Actual warm validation awaits both measured dominance and proven tool support.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

PHASES = ('build', 'boot_setup', 'guest_playback', 'export', 'verification')
RESTORE_COMPONENTS = ('core0', 'core1', 'ram', 'flash', 'timers', 'dma',
                      'peripherals', 'event_cursors', 'scheduler', 'timing_cache')
PINS = ('firmware', 'emulator', 'flash', 'transport_tape', 'midi_tape', 'settings')
HASHES = ('audio', 'dma', 'ordering', 'witness')
WINDOW = ('start_tick', 'stop_tick', 'pcm_frames', 'dma_events', 'ordering_events')


def _run_command(argv, *, cwd, env, timeout, check, stdout, stderr):
    # The supported strict replay host is POSIX. A separate session keeps group
    # cleanup scoped to this command, including shell runner descendants.
    if os.name != 'posix':
        raise OSError('replay runner requires POSIX process-group cleanup')
    with subprocess.Popen(argv, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                          start_new_session=True) as process:
        try:
            process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            raise
        return subprocess.CompletedProcess(argv, process.returncode)


def run_phases(plan, *, run=_run_command, clock=time.monotonic, before_step=None):
    """Run an explicit sequential plan; fail fast and retain command outcomes."""
    if not isinstance(plan, list) or not plan:
        raise ValueError('plan must be a nonempty list')
    seen = set()
    for step in plan:
        if not isinstance(step, dict):
            raise ValueError('step must be an object')
        phases, argv = step.get('phases'), step.get('argv')
        if (not isinstance(phases, list) or not phases
                or any(p not in PHASES for p in phases)
                or len(set(phases)) != len(phases) or seen.intersection(phases)):
            raise ValueError('phases must be known, nonempty and assigned once')
        seen.update(phases)
        if not isinstance(argv, list) or not argv or any(not isinstance(a, str) or not a for a in argv):
            raise ValueError('argv must be a nonempty list of strings')
        timeout = step.get('timeout')
        if timeout is not None and (type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0):
            raise ValueError('timeout must be finite and positive')
        env = step.get('env', {})
        if not isinstance(env, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in env.items()):
            raise ValueError('env must map strings to strings')
    report = {'ok': True, 'commands': [], 'phases': {
        p: {'status': 'unknown', 'wall_seconds': None} for p in PHASES}}
    for step in plan:
        record = {'argv': step['argv'], 'phases': step['phases'],
                  'status': 'skipped', 'wall_seconds': None, 'returncode': None}
        if report['ok']:
            if before_step is not None:
                before_step(step)
            start = clock()
            try:
                result = run(step['argv'], cwd=step.get('cwd'),
                             env={**os.environ, **step.get('env', {})},
                             timeout=step.get('timeout'), check=False,
                             stdout=sys.stderr, stderr=sys.stderr)
                record.update(returncode=result.returncode,
                              status='passed' if result.returncode == 0 else 'failed')
            except subprocess.TimeoutExpired:
                record['status'] = 'timeout'
            except OSError as error:
                record.update(status='spawn_error', error=str(error))
            finally:
                record['wall_seconds'] = clock() - start
            report['ok'] = record['status'] == 'passed'
        report['commands'].append(record)
        for phase in step['phases']:
            report['phases'][phase] = {
                'status': 'combined' if len(step['phases']) > 1 else record['status'],
                'execution_status': record['status'],
                'wall_seconds': record['wall_seconds'] if len(step['phases']) == 1 else None}
    return report


def hash_files(paths):
    """Hash actual bytes without publishing paths or contents; reject empty evidence."""
    result = {}
    for name, path in paths.items():
        digest, size = hashlib.sha256(), 0
        with Path(path).open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
                size += len(block)
        if not size:
            raise ValueError(f'empty evidence: {name}')
        result[name] = digest.hexdigest()
    return result


def equivalence(cold, warm):
    """Compare independently verified SHA256 receipts; absent evidence fails closed.

    Each receipt requires mode=cold/warm, pins PINS, hashes HASHES, window WINDOW,
    strict=true, no_skip=true, timing_overrides=false, authoritative_dma=true,
    verification_status=passed. Fields describe the same absolute guest window.
    This is a receipt gate, not a substitute for artifact extraction/admission.
    """
    problems = []
    for label, receipt in (('cold', cold), ('warm', warm)):
        if not isinstance(receipt, dict):
            problems.append(f'{label}: receipt must be an object')
            continue
        for key, expected in (('mode', label), ('strict', True), ('no_skip', True),
                              ('timing_overrides', False), ('authoritative_dma', True),
                              ('verification_status', 'passed')):
            if type(receipt.get(key)) is not type(expected) or receipt.get(key) != expected:
                problems.append(f'{label}: invalid/missing {key}')
        for group, keys in (('pins', PINS), ('hashes', HASHES)):
            fields = receipt.get(group)
            for key in keys:
                value = fields.get(key) if isinstance(fields, dict) else None
                if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
                    problems.append(f'{label}: invalid/missing {group}.{key}')
        window = receipt.get('window')
        if not isinstance(window, dict):
            window = {}
        for key in WINDOW:
            value = window.get(key)
            if type(value) is not int or value < (0 if key == 'start_tick' else 1):
                problems.append(f'{label}: invalid/missing window.{key}')
        if type(window.get('start_tick')) is int and type(window.get('stop_tick')) is int:
            if window['stop_tick'] <= window['start_tick']:
                problems.append(f'{label}: empty/reversed window')
    if not problems:
        for group, keys in (('pins', PINS), ('hashes', HASHES), ('window', WINDOW)):
            for key in keys:
                if cold[group][key] != warm[group][key]:
                    problems.append(f'mismatch: {group}.{key}')
    return {'equivalent': not problems, 'problems': problems}


def restore_probe(coverage, *, roundtrip_verified=False):
    """Assess documented capability coverage; never launch or invent a snapshot."""
    missing = [name for name in RESTORE_COMPONENTS if coverage.get(name) is not True]
    return {'supported': not missing and roundtrip_verified is True,
            'missing': missing, 'roundtrip_verified': roundtrip_verified is True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('run', 'hash', 'probe'):
        sub.add_parser(command).add_argument('input', type=Path)
    compare = sub.add_parser('compare')
    compare.add_argument('cold', type=Path)
    compare.add_argument('warm', type=Path)
    args = parser.parse_args()
    def read(path):
        return json.loads(path.read_text())
    try:
        if args.command == 'run':
            result = run_phases(read(args.input)); ok = result['ok']
        elif args.command == 'hash':
            result = hash_files(read(args.input)); ok = True
        elif args.command == 'compare':
            result = equivalence(read(args.cold), read(args.warm)); ok = result['equivalent']
        else:
            data = read(args.input)
            result = restore_probe(data['coverage'], roundtrip_verified=data.get('roundtrip_verified', False))
            ok = result['supported']
        print(json.dumps(result, indent=2))
        return 0 if ok else 1
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    sys.exit(main())
