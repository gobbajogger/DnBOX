"""Fail if an exact run still relies on dropping 808 tails."""
import re
import sys
import subprocess
case = sys.argv[1]
run = sys.argv[2] if len(sys.argv) > 2 else "witness-0-8500"
report = subprocess.check_output([sys.executable, 'witness-score.py'], text=True)
rows = [x for x in report.splitlines() if x.startswith(case + " " + run + " ")]
assert len(rows) == 1, rows
m = re.search(r'max_us=(\d+).*?guard=(\d+) xruns=(\d+).*?dma_failed_edge_count.?: (\d+)',rows[0])
assert m, rows[0]
us, guard, xruns, dma = map(int,m.groups())
if guard or xruns or dma or us > 10809:
    raise SystemExit(f'FAIL: {case}: {us} us; guard={guard}, XRUN={xruns}, failed DMA edges={dma}')
print(f'PASS: {case}: {us} us; no guard, XRUN or failed DMA edges')
