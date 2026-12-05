# Measure the oscillator span opportunity before integrating it

Diagnostic checkpoint only. No engine source/default, timing gate, preset, or build changed.

## Two distinct hot routes

Archived Pro #867 + #900 full-arrangement peak-class grouped trace (edge 373):
#900's dynamic route on core 0 charged **370.765 us** for edge checks
(6,144 general entries), of which **90.983 us** is the origin/half-test
subset. Its cold corrected-morph calls charged 46.066 us. #867's fixed
route on core 1 charged **109.867 us** for waveform selection and 14.933
us for shared fixed/morph branching, with zero general anti-alias
edge checks. The same file's op-charge log SHA-256 is
61f1c5a49c62502a3dc6867b653aa2877f440a5cdaad78d1195ea1171d33b592.
The observer matched witness PCM, DMA, RAM and zero-write NOR. These
are modeled instruction charges in that diagnostic image, not summed
wall costs or expected savings.

In the archived dual #900 authored ARP trace at edge 460, each core
charged 439.951 us for all checks, 167.324 us for the origin/half subset,
and 85.115 us for 226 cold corrected-morph calls. That replay's wall
peak was 13.639 ms. It is not the grouped mixed-pair binary and is not
a candidate timing result. No matched reverse-order Pro #900 + #867 or
authored #35 + #38 opcode receipt was located; don't extrapolate.

Separately, the Pro tag33 terminal snapshots corroborate the route mix.
ELF SHA-256 2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482:
`original_bass` at 0x01c61e88, two 5,344-byte owners; compiled
offsets documented in offset.c/offset.s. There are six live voices
per lane. #867: plain tags [0,4], anti-aliasing already off. #900:
band-limited tags [3,5]; #656/#627 independently exercise [7,5]/[3,3].
The receipts are terminal, not a measurement of decisions at the peak.

## Exact span certificate and risks

Comparing only the endpoints is unsound: phase 0x40000000, step
0x08000000, 15 samples, kind1 with morph gives two quiet endpoints
but traverses an edge. Prove the entire forward strip inside every
wrapped guard's quiet interval, with inclusive exclusion of the
edge bounds. Use the stock phase increments and arithmetic.
Host: 50,000 randomized boundary-biased interval checks, 240,000
isolated C guard tuples, and 1,606,317 admitted samples matched the
stock raw waveform bits and advancing phase. The source fixture
SHA-256 is 887a8c25d3e24e74b961d365f4109953dc2a43785292f120975a5907890c4d9a.

`results.txt` is a uniform-phase geometry sensitivity using the
archived six step magnitudes each of #657/#900. It is not observed
hit rate, native cycle savings, or a claim that the control horizon
is 15. On the stock eight-sample control cadence a refresh sample can
cover the current interval; before an upcoming refresh the known
stable count is at most kc-1. KR16 applies only on its existing
narrow qualifying attack path. If morphology smooths it can change
*before* the oscillator on any sample. Invalidate across parameter
updates, re-trigger, steal/reset, mode changes, effective pitch
refresh, callbacks and worker handoff unless proven safe there.
Frame-major rendering interleaves voices: saving two/three geometry
tests must cover eligibility, state and work for general fallbacks.
A previous kind0 lookahead rendered identical clean PCM but still
failed heavy runs; do not re-enable it based on safe-span hits.

## Plain pair probe

The isolated plain [0,4] route matched stock raw pair output and state
in 1,000,000 tests with negative-zero and phase-edge cases. The
deliberately broken triangle-only case fails at iteration one.
Native Pi32 r3 isolated object: stock symbol 2,692 bytes, guarded
entry adds 204 bytes and branches on both live tags. This is not
whole-engine fit/cost; do not add another copy by default. A prior
integrated Plain 0/2 shortcut improved Pro #460+#867 13.843→13.662 ms
but regressed Pro #867+#827 15.949→15.991 ms; all these rows still
had 176 firmware overruns. See the sibling broad-oscillator report.
Preserve the evidence for removing existing dispatch without
duplicating the loop. It would still need both unlike lane orders,
authored ARP, bit-identical clean PCM/state and same-musical-frame DMA
before promotion. The two isolated ideas do not close the gap.

From a writable copy of this directory run `python -B check.py` and
`sh run.sh /path/to/pinned/s1c.c`. The stock source is extracted by
the fixture, not vendored here. Results attach observations only.
