# Continuous 180-second Synth One stress pilot

This checkpoint verifies the intake, anonymous DMA trace storage and
the short replay. The 180-second result is pending. No firmware change.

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
to the mixed-stress baseline, then `performance-short` and `performance`.
All sample and DMA outputs are from the emulator. No hardware writes.
