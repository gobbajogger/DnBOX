# Refill diagnostic testbench: Stage 0 receipt comparator

This is an offline diagnostic aid, not a raw trace collector or release gate. It
compares two normalized receipts and converts the existing scored DMA / scheduler
captures into that format.
It never runs the firmware or device, and does not invent intervals when a
marker is missing.

```sh
python3 -m unittest -v
python3 refill_report.py e218-summary.json
```

`e218-summary.json` is a transcription of the previously verified seeded Pro
#867/#900 same-image selector 20/24 finding, not an original raw capture or a
new replay. The bank coverage was 4096→2048 bytes at flip and the missed second
chunk wrote into the active bank. The matched control finished its second
2048-byte store 66.12 µs before the flip; the candidate final mix lost about
175.4 µs of its flip margin. That is a measured symptom and stage delta, not
proof of extra Synth One compute, an IRQ, or a core wait. The seed also removed
a distinct startup PCM mismatch, so do not group that earlier gain drift with
the refill miss.

## Receipt contract

- Each arm identifies the same board / sealed workload scope (`pair_key`),
  logical callback, and accepted musical-event anchor. The producer must
  establish the anchor from actual accepted events, not simply copy one label
  across runs; the offline comparator only checks equality of supplied keys.
  Physical flip IDs are reported separately and may differ.
- The independent raw witness provides unique bytes covered at activation,
  whether the retired bank was written while active, and whether the capture
  is complete. Missing evidence is never interpreted as zero failures.
- Stage markers are integer ns relative to the observed flip for that arm;
  negative is before activation. Deltas of those markers are *margin deltas*,
  not elapsed work. Scopes with absent markers are reported instead of
  treating them as instant or assigning zero time.
- Guard holds are reported separately. The generated receipt can classify
  physical failures, but never marks a guarded sample or a single callback
  as a release pass.

## Adapter for the existing scored captures

After running the existing strict runner and its independent scorer, use:

```sh
python3 trace_receipt.py CONTROL_RUN_DIR CONTROL_SCORE.json CONTROL_MATCH.json > control.json
python3 trace_receipt.py CANDIDATE_RUN_DIR CANDIDATE_SCORE.json CANDIDATE_MATCH.json > candidate.json
python3 -c 'import json; print(json.dumps({k: json.load(open(k + ".json")) for k in ("control", "candidate")}))' > pair.json
python3 refill_report.py pair.json
```

Each match file supplies `pair_key`, `logical_callback`, `event_anchor`,
`guard_at_callback` (boolean), `physical_edge`, `job_start_tick`, and
`job_arg` (the observed decimal value of the scheduler job word).
The match is a separately established event/callback mapping, not inferred
from ordinal equality. The adapter verifies hashes emitted by the existing
scorer, the final post-boot epoch and cadence, the selected activation and its
immediate retirement, and exactly one matching stage sequence. It attributes
bank coverage at activation and any active write at that bank's retirement.
It rejects inconclusive captures and does not reimplement the independent
whole-run scorer. It reports a subspan start and final mix marker, not CPU
utilization, inter-core waits, or IRQ attribution.

## Stage 1: one-command capture and causal comparison

Use the existing strict paired Pro preset orders and independent DMA witness
as the source rather than replacing the scorer. Capture the known failure
window, its matched control and a healthy neighbor on the same clock. Record
callback entry, accepted note/control changes, each core's job start and
completion, foreground/IRQ interruptions, cross-core waits with their
unblockers, final mix, FX, pack, both 2,048-byte store completion events and
the DMA flip/retirement. Timestamp guard entry and any source-specific audio
cutoff. Attribute wall time to the dependency chain holding up the last
store, not the sum of overlapping core busy times. Keep unmeasured intervals
explicitly unknown. Prefer emulator-side probes; require observer-on and
observer-off equivalent inputs, route/timing and raw output before applying
probe results. Save each completed arm to durable project storage.

The first success condition is a baseline/candidate timeline that accounts
for the missing half at callback 164 in the two natural preset orders, and
does not misclassify the healthy comparison. Only propose a specific fix once
a controlled replay distinguishes the time spent rendering from wait, IRQ,
routing, packing or publication. Then repeat the same short screen to verify
the effect before the full minute and unchanged release checks. Full live per-core probe integration and a fresh replay on the pinned image have not yet been verified. The adapter tests use explicitly constructed trace rows in the legacy format, not a new emulator capture.

### Verified recovery references

The handoff contains the [original independent scorer](../synth-one-realtime-handoff/fixture/dma_score.py)
and the [passive service observer source](../synth-one-realtime-handoff/guarded-dsp/service-observer.patch).
These are separate sources of DMA integrity and modeled elapsed/service timing.
The base emulator commit is
[`ba83317aa55cbcdb2830c5da97d5f64b763499e2`](https://github.com/gobbajogger/DnBOX/commit/ba83317aa55cbcdb2830c5da97d5f64b763499e2).
The handoff documents applying its DMA witness patch before the service probe.
The older handoff observer uses sixteenths of a cycle for its probe windows;
use the actual witness clock and audit the patch before copying this timing
into an eighth-cycle build. Neither its code nor a runnable base alone
reconstitutes the exact seeded E218 package or fixture.

The adapter keeps coverage, last-store lateness, observed active writes and
active-bank fingerprint modification separate. In the independent scorer,
a last store at or after the scheduled flip is late even with 4096 bytes
covered by observation time. A fingerprint change at retirement is reported
as modification even without a write flag. It is not labeled an observed
write without that flag.
