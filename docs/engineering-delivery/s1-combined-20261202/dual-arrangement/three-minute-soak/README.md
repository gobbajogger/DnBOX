# Continuous Synth One stress replay

## Default: one minute

Run `python -B run.py` (or explicitly `python -B run.py performance-60`).
It measures 60 active seconds after 4.5 seconds of setup, with four
15-second windows. The scene and per-second MIDI workload are unchanged:
same wet #867/#900 full arrangement, bend, mod wheel, damper and held-note
retriggers. It sends 256 MIDI events including the opening held notes and
the four final bend/damper checks. The final checks move to just before the
new cutoff. The gate remains 10.809 ms, zero guard activations, zero
firmware XRUNs and zero missed DMA refills.

Use `python -B run.py --plan` to print the window and full MIDI event tape
without the emulator. `python -B test_one_minute.py` verifies the default
duration, windows, event count, starting notes, preserved stress sequence
and moved final checks. The verified [one-minute baseline](performance-60/stress-report.json)
missed 3,990/5,170 active audio refills, peaked at 12.817 ms, counted
2,008 firmware XRUNs and activated the guard once. This is a valid failed
run, not an invalid capture. [Testbench usage](TESTBENCH.md). This is not a patch-parameter sweep.

## Archived three-minute reference

This checkpoint verifies the completed 180-second Pro replay. No firmware change.

The full measured window missed 11,816 of 15,510 independently scored
DMA refills (76.2%). Every 15-second window failed (71.1–80.9%). The
whole capture, including startup, had 11,818 of 15,834 failed refills,
a 12.817 ms peak versus the 10.809 ms gate, 5,948 firmware XRUNs and
one guard activation. The emulator dispatched all 736 scripted MIDI
messages; terminal firmware state proves the final bend and damper
settings on both lanes, not every edit. NOR was unchanged, with zero
erases/programs. See `performance/result.json` for counts and hashes.

This is sustained overload, not just a single peak. The tape changes
performance controls, not oscillator/filter/FX patch parameters.
The failure timeline alone does not attribute cost to a specific edit
or DSP stage. Compare identical long tapes between firmware revisions;
match a separate symbol-profile replay to failing callbacks to attribute
cost. Elite, hardware, direct parameter sweeps and the full preset
matrix are not qualified by this capture.

The storage-only A/A matches known Pro #867/#900 PCM, RAM, DMA and
NOR digests plus the 12.367 ms peak, guard 1, 83 XRUN and 167/669
independent failed refills. The 8.5-second performance-input pilot
(which adds 16 control/note messages) hit 12.720 ms, guard 1, 115 XRUN
and 231/669 failed refills. The last bend and damper values are present
in firmware state for both lanes. Different scripts intentionally
produce different load; this is not a firmware regression comparison.

The long pass keeps 180 seconds after the held full arrangement starts,
groups independently scored failures into 12 consecutive 15-second
windows, checks every physical flip from arm to footer, and retains the
PCM/RAM/DMA/NOR hashes and compressed event trace. This first workload
includes two MIDI lanes, their original wet FX, both kits and BREAK,
with scripted bend/mod/damper and note retriggers. It does not claim
direct patch-control or multi-preset coverage. Mod-wheel accepted
behavior still needs route-specific proof.

The direct control inventory identifies 92 UI controls from the pinned
source; five generated rows 129,130,131,132,134 can't be represented by
the legacy one-7-bit-row address alone. Do not truncate their indexes.
Verify descriptor and render-side parameter application on both lanes,
with a legitimate UI or verified typed route for those five rows.
An immediate USB reply or send counter is not proof of DSP application.
The broader workload/measurement contract is in coverage.md.

To reproduce, compile `trace_fd.c` as a small shared object
(`cc -O2 -Wall -Wextra -shared -fPIC trace_fd.c -o trace_fd.so`),
test with `python -B probe.py`, and place it next to `run.py`. Supply
the pinned Pro ELF (`STRESS_ELF`), its staged #867/#900 package and
compressed NOR (`STRESS_STAGE`), Pi32 nm (`DNBOX_NM`), and the calibrated
runner workspace (`R`). Run `python -B run.py aa`, compare all digests
to the mixed-stress baseline, then `performance-short` and the default one-minute run. Explicit
`performance` reproduces the archived three-minute trace; it is not the
routine stress run.
All sample and DMA outputs are from the emulator. No hardware writes.
