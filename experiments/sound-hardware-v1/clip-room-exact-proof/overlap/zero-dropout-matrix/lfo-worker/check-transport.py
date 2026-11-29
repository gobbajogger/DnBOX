#!/usr/bin/env python3
"""Reject heavy replays without positive transport proof before the six synth notes."""
import re
import sys
from pathlib import Path

log = Path(sys.argv[1]).read_text()
out = [(int(t), p) for t, p in re.findall(r'\[\s*(\d+)\s+ms\] usb in: +([0-9a-f ]+)\n', log)]
starts = [t for t, p in out if p.strip() == 'fa']
clocks = [t for t, p in out if p.strip() == 'f8']
assert starts and 3500 <= starts[0] < 4400, 'No sequencer start before held notes'
assert sum(starts[0] <= t < 4400 for t in clocks) >= 10, 'Insufficient drum warmup transport'
assert sum(t >= 4400 for t in clocks) >= 10, 'Transport did not remain active past note-on'
assert 'flash: 0 erases / programs' in log, 'Replay changed flash'
print(f'Transport started at {starts[0]} ms; {len(clocks)} clock events observed')
