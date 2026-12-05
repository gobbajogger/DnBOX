# One-minute Synth One stress testbench

Requirements: keep the sixty active seconds, real pinned firmware and wet
#867/#900 full arrangement; do not reduce voices, effects, or playback speed.

1. Reuse the deterministic Pro emulator replay and keep the three-minute
   result archival only.
2. Independently validate the capture: regenerate the exact MIDI input tape,
   rescore each DMA flip, reconcile firmware counters against native RAM,
   and verify both kit parts, BREAK, both engines, voices and wet FX in RAM.
3. Return separate exit statuses for PASS, measured FAIL and invalid evidence.
   Test missing/corrupt capture, failed refills, XRUN, guard and budget
   independently. Qualify against the fresh one-minute real firmware capture.
4. Save matched comparison keys and exact missed-refill indices for profiling.
   All claims are emulator-only and explicitly limited to this performance
   tape; no individual mid-run DSP edit or other board coverage is inferred.

## Run and score

Set the same pinned inputs described in README.md. For a fresh directory:

```sh
export STRESS_OUTPUT=/path/to/new-capture
python -B run.py
python -B stressbench.py "$STRESS_OUTPUT" > stress-report.json
```

The scorer returns 0 for an actual pass, 1 for valid evidence showing
a failure, or 2 for incomplete, mismatched or invalid evidence. Preserve
the report on exit 1. It checks the raw gzip captures against their
digests and the pinned native ELF, scores the observed DMA flips again,
decodes terminal synth and kit/BREAK state, and verifies the console and
full MIDI tape. A host-rendered substitute is not a valid capture.
The first capture's original replay already matched the PCM buffer
length to the DMA witness; the archived report retains the PCM digest
rather than the full PCM bytes. Trace bins use guest time.

`python -B compare_stress.py baseline.json candidate.json` reports
deadline misses added/recovered, peak and counter changes, and full PCM
digest equality. It rejects different board, input tape, flash project,
quantized measurement window or actual DMA deadline alignment rather
than matching unlike frames by index. The current checked runner is
pinned to the Pro baseline. To measure a new binary with the same test,
first verify its own ELF/package and target layout and extend the
capture reader to that verified manifest. Do not waive the ABI checks to
make the baseline parser accept an arbitrary candidate.

Use the report's failed/clean early, middle and late examples as anchors
for a second, same-input emulator CPU-profile replay. Accept a profiling
window only if PCM, DMA outcome, and logical input window agree with the
unprofiled capture. Separate C0/C1 DSP time and overlap/wait; savings on
one core only improve the deadline if they shorten the critical path.
Dispatch-proximity bins distinguish transient correlation from persistent
load, not synth parameter application or actual cost attribution.

For a short attribution probe on the baseline, run
`python -B profile_refill.py "$STRESS_OUTPUT" 340`. It selects the bank
lease ending at refill 340 (2048 of 4096 bytes ready) and records modeled
instruction counts by side and symbol. The source probe must reproduce
the captured DMA prefix byte-for-byte through two flips after the target,
including the observed MIDI dispatches through the same endpoint. The
short probe does not compare the shortened run's shutdown window or full
PCM digest; the exact matched prefix includes both DMA bank fingerprints.
The resolver maps the SRAM hot-code and delay overlays to their ELF
load symbols. Any remaining unmapped instructions stay explicit.
Instruction counts for that lease are not elapsed time and do not alone
prove which callback missed or on which core the delay originated.
