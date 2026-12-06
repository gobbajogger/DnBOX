"""Compare verified one-minute results; refuse to align different workloads."""
import argparse
import json
from pathlib import Path
import sys

def compare(base, candidate):
    keys=("board","nor_sha","tape_sha","window_ms","deadline_sha","active_dma_scored")
    if any(row.get("valid_capture") is not True for row in (base,candidate)):
        raise ValueError("Both runs need valid capture evidence")
    if any(key not in base or key not in candidate or base[key]!=candidate[key] for key in keys):
        raise ValueError("Workload, board or exact DMA deadline alignment differs")
    before, after = map(set,(base["active_failed_edges"],candidate["active_failed_edges"]))
    return dict(new_failures=sorted(after-before),recovered=sorted(before-after),
                delta_peak_us=candidate["peak_us"]-base["peak_us"],
                delta_xrun=candidate["xrun"]-base["xrun"],delta_guard=candidate["guard"]-base["guard"],
                identical_pcm=base["pcm_sha"]==candidate["pcm_sha"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(compare(json.loads(a.baseline.read_text()),json.loads(a.candidate.read_text())),indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
