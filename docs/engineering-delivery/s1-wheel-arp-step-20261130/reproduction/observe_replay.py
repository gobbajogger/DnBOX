#!/usr/bin/env python3
"""Run the unchanged serial replay while recording read-only host memory data."""
import argparse
import datetime
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run', type=Path, required=True)
parser.add_argument('--commit', required=True)
parser.add_argument('--driver-log', type=Path, required=True)
parser.add_argument('--resource-log', type=Path, required=True)
args = parser.parse_args()
for path in (args.driver_log, args.resource_log):
    if HERE not in path.resolve().parents or path.exists():
        parser.error('New log paths must stay inside this validation directory')
command = [sys.executable, '-B', str(HERE / 'run_emulator.py'), '--run', str(args.run),
           '--commit', args.commit, '--timeout', '900', '--workers', '1']
started = time.monotonic()
with args.driver_log.open('x') as output, args.resource_log.open('x') as resources:
    resources.write(json.dumps({'event': 'command', 'command': command,
                                'observer': str(Path(__file__).resolve()),
                                'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}) + '\n')
    resources.flush()
    process = subprocess.Popen(command, cwd=HERE, stdout=output, stderr=subprocess.STDOUT)
    while True:
        memory = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            name, value = line.split(':', 1)
            if name in ('MemTotal', 'MemFree', 'MemAvailable', 'Shmem', 'SwapTotal', 'SwapFree'):
                memory[name] = int(value.split()[0])
        processes = []
        ps = subprocess.check_output(['ps', '-eo', 'pid,ppid,comm,rss', '--sort=-rss'], text=True)
        for line in ps.splitlines()[1:]:
            pid, parent, name, rss = line.split()
            processes.append({'pid': int(pid), 'parent': int(parent), 'name': name, 'rss_kib': int(rss)})
        status = process.poll()
        resources.write(json.dumps({'event': 'sample', 'elapsed_seconds': round(time.monotonic() - started, 3),
                                    'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                    'memory_kib': memory, 'processes': processes, 'runner_exit': status}) + '\n')
        resources.flush()
        if status is not None:
            break
        time.sleep(5)
raise SystemExit(status)
