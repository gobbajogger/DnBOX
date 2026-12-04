"""Reconcile the archived strict handoff witnesses; no timing simulation."""
import json
from pathlib import Path

HZ = 2_880_000_000
TARGET_US = 10809
# Exact addresses for this particular pinned Pro ELF only.
FX_WORKER = "0200d6bc"
PUBLISH = "1c3b300"
DONE = "1c3b344"

def reconcile(summary, rows):
    assert summary["pinned_pro"]
    assert rows and all(a["tick"] <= b["tick"] for a, b in zip(rows, rows[1:]))
    result = []
    for c in summary["cases"]:
        edge, cb = c["edge"], c["guest_callback"]
        assert summary["exact_dma_prefix_edge"] >= edge + 2
        stamps = [r for r in rows if r["render_half"] == cb and r["function"] == FX_WORKER
                  and r["in_audio"] == 1 and r["store"] in (PUBLISH, DONE)]
        pending, intervals = {}, []
        published = set()
        for r in stamps:
            j = r["job"]
            if r["store"] == PUBLISH:
                assert j not in published and r["done"] == j - 1
                published.add(j); pending[j] = r
            else:
                assert j in pending and r["done"] == j
                a = pending.pop(j)
                assert a["tick"] < r["tick"]
                assert a["fx_frames"] == r["fx_frames"] == r["fx_done"]
                intervals.append((a["tick"], r["tick"], a["fx_frames"]))
        assert not pending and intervals
        assert all(a[1] < b[0] for a, b in zip(intervals, intervals[1:]))
        actual_spans = [r[2] for r in intervals]
        # All eligible stretches in these archived cases are >=24 frames.
        # The short 12-frame synchronous tail is intentionally not credited.
        assert actual_spans == [n for n in c["spans_frames"] if n >= 24]
        last_us = (intervals[-1][1] - intervals[-1][0]) * 1e6 / HZ
        assert abs(last_us - (c["last_fx_done_minus_deadline_us"] -
                              c["last_fx_publish_minus_deadline_us"])) < .002
        all_us = sum(b-a for a,b,n in intervals) * 1e6 / HZ
        baseline = c["observed_render_us"]
        result.append(dict(edge=edge, callback=cb, dma_coverage=c["bytes_ready"],
                           observed_render_us=baseline, starts=actual_spans,
                           mailbox_us=round(all_us,3), final_us=round(last_us,3),
                           required_reduction_us=round(max(0,baseline-TARGET_US),3),
                           remaining_if_final_interval_free_us=round(baseline-last_us-TARGET_US,3),
                           remaining_if_every_mailbox_interval_free_us=round(baseline-all_us-TARGET_US,3)))
    return result

def main():
    out = []
    for suffix in ("","-406"):
        p=Path(f"handoff{suffix}-summary.json")
        xs=Path(f"handoff{suffix}-excerpt.json")
        out.extend(reconcile(json.loads(p.read_bytes()),json.loads(xs.read_bytes())))
    print(json.dumps({"scope":"Optimistic subtraction from the fixed recorded timeline only; "
                       "includes overlapped work. Not DSP cycle attribution, "
                       "a reordering bound, or a proposed shortcut.",
                      "rows":out},indent=2))
if __name__ == "__main__":
    main()
