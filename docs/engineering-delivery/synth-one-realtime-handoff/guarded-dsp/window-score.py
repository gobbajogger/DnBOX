"""Count failed DAC refills within a wall-clock interval of a captured replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("elf", type=Path)
parser.add_argument("run", type=Path, help="the output directory containing shift0 and report.json")
parser.add_argument("start_ms", type=int)
parser.add_argument("end_ms", type=int)
args = parser.parse_args()
if not 0 <= args.start_ms < args.end_ms:
    parser.error("supply an increasing wall-clock interval in milliseconds")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fixture"))
from dma_score import score_dma_trace

report = json.loads((args.run / "report.json").read_text())
result = next(r for r in report["results"] if r["offset_ms"] == 0)
capture = args.run / "shift0"
trace = capture / "dma.jsonl"
pcm = capture / "stereo.s16le"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert report["inputs"]["elf_sha256"] == digest(args.elf)
assert result["pcm_sha256"] == digest(pcm) and result["dma_trace_sha256"] == digest(trace)
symbols = subprocess.check_output(["nm", "-S", args.elf], text=True).splitlines()
address, size, _, _ = next(s.split() for s in symbols if s.endswith(" abuf"))
assert int(size, 16) == 8192
halves, trailing = divmod(pcm.stat().st_size, 512 * 4)
assert not trailing
score = score_dma_trace(trace, int(address, 16), halves, include_failed_edges=True)
failed = set(score.pop("failed_edges"))
assert all(result[k] == v for k,v in score.items())
events = [json.loads(line) for line in trace.read_text().splitlines()]
ticks_per_ms = events[0]["hz"] // 1000
assert events[0]["hz"] == ticks_per_ms * 1000
edges = [e for e in events if e["event"] == "dma_edge"]
assert all(b["scheduled_tick"] - a["scheduled_tick"] == 66_846_720 for a,b in zip(edges, edges[1:]))
if args.end_ms * ticks_per_ms > events[-1]["tick"]:
    parser.error("interval exceeds the available capture")
window = [e["seq"] for e in edges if not e["priming"] and
          args.start_ms * ticks_per_ms <= e["scheduled_tick"] < args.end_ms * ticks_per_ms]
if not window:
    parser.error("no scored edges in the supplied interval")
print(json.dumps(dict(start_ms=args.start_ms, end_ms=args.end_ms, failed=len(failed.intersection(window)),
                      scored=len(window), first_edge=window[0], last_edge=window[-1])))
