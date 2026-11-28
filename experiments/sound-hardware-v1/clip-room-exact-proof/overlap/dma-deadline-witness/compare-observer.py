#!/usr/bin/env python3
"""Compare host-only witness to an unmodified build of the same emulator revision."""
import collections
import hashlib
import json
import pathlib
import re
import sys


def read(directory, require_no_skips=True):
    d = pathlib.Path(directory)
    log = (d / 'run.log').read_bytes()
    assert b'flash: 0 erases / programs' in log
    assert b'work/lcd.ppm at 5300 ms' in log
    assert not require_no_skips or b'skipped 0 cycles' in log
    assert b'dma-witness invalid=' not in log
    events = tuple(tuple(map(int, m)) for m in re.findall(
        rb'half (\d+) ms (\d+)\n', log))
    rows = tuple(tuple(map(int, m)) for m in re.findall(
        rb'dma-witness cycle=(\d+) active=(\d+) timely_bytes=(\d+) retired_live_stores=(\d+)\n', log))
    assert len(events) and all(a[1] < b[1] for a, b in zip(events, events[1:]))
    raw = (d / 'work/audio.raw').read_bytes()
    ram = (d / 'ram.bin').read_bytes()
    assert len(raw) and len(raw) % 4 == 0 and len(ram)
    return events, rows, raw, ram


if __name__ == '__main__':
    reference, witness = map(read, sys.argv[1:3])
    events, rows, raw, ram = witness
    assert len(rows) == len(events) - 2
    assert [e[1] for e in events[2:]] == [r[0] for r in rows]
    assert all(a[1] ^ b[1] == 1 for a, b in zip(rows, rows[1:]))
    assert not reference[1] and (events, raw, ram) == (reference[0], *reference[2:])
    result = {
        'equal': {'raw_frames': len(raw)//4, 'ram_bytes': len(ram), 'activation_cycles': len(events)},
        'sha256': {name: hashlib.sha256(value).hexdigest() for name, value in [('pcm', raw), ('ram', ram)]},
        'coverage_histogram': dict(sorted(collections.Counter(r[2] for r in rows).items())),
        'playing_bank_write_events': sum(r[3] > 0 for r in rows),
    }
    print(json.dumps(result, sort_keys=True))
