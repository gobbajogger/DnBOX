# Small-step square/pulse/saw classifier
Opt-in diagnostic on top of the combined oscillator and cold Delay relocation
candidate, not a release change. Engine phases and arithmetic are unchanged
outside the admitted interval. No audio, guard, voice, or timing behavior is
removed.

For phase t in [0,1] and dt in [0,1/16], classify a single possible edge:
- [0,1/16] or [3/4,1]: base edge; the original wrapped pulse and square phases lie in [dt,1-dt].
- (1/16,5/16): pulse edge; the same bounds make base and square quiet.
- [5/16,3/4): square edge; base and pulse are quiet. For pulse-to-saw this region is entirely quiet.

The boundaries are dyadic, and the original rounded shift and wrap are
used at the one possible edge, not rewritten to t-w. At t=1/16 the pulse
shift rounds to exactly 15/16, which is on the quiet side, including at the
maximum admitted step. Two strict comparisons define the original BLEP
support. Retain the original subtract-then-add ordering, the original
linear interpolation, and the primary-shape-only path at f<=0. Other
inputs take the prior implementation unchanged.

Tests in this pass:
- Red: isolated runner could not resolve the new admission count from
  the prior source. Green: 4,218,526 exact comparisons with 3,810,762
  admissions, at each of -O0 and -O2 (binary32 edge/boundary tests).
- All 906 rendered states/PCM compare byte-for-byte to stock, also
  with broad positive live-edit cases on the actual 827/657/900/291/620
  indices. Admitted 6,870,636 bank samples and 656,066 directed samples.
  The original 500,000 edge corpus also passed.
- Native links and layout pass on Elite and Pro. XIP spare 524/532 B
  (previous 1,116/1,124 B), permanent copied code 50,824 B
  (previous 50,236), same delay lease 84,736 B and pool margin 688 B.
- DMA scoring/replay-clock unit tests: 14/14.

Two comparison probes separate the performance alternative from the
exactness property. The single-site correction variant puts all possible
corrections through one BLEP calculation. It leaves 740 B XIP spare and
50,608 B permanent copied code on Pro. The FM/sub quotient prototype
instead targets a different routine: at 44.1 kHz, SUBOCT=0 and admitted
1..22,050 Hz, share the exact normal floating quotient for the sub phase
and obtain the quantized phase step with an even-bit shift/mask. The
non-admitted path remains unchanged. Exhaustive test: 120,341,505 float
frequencies, zero differences; omitting the even-bit mask fails
35,006,291 cases. Host full-bank and edited states/PCM match, with
2,670,814 and 154,028 admissions. Pro: 1,044 B XIP spare, 50,312 B
permanent code, 688 B pool margin.

The fixed-service scheduler counterfactual is a sanity check, not an
on-chip bound: stock Pro 827+827 spends 22.776 aggregate core-ms between
the two synths' private entries and returns. Perfectly balancing that
observed elapsed service still takes 11.388 ms before kits, loops or
tails. Removing outside-subspan elapsed time from that exact peak can
recover at most 0.502 ms and includes the interspan gaps. Neither
bound assumes that elapsed intervals are pure CPU service. This does
not justify retiming DMA or changing the performance gate.

## Reproduction
`git apply` the parent's cold Delay and prior combined oscillator
patches to each candidate before applying one new patch. Build the
unmodified combo with the earlier flags, and the candidates with
kind12-flags.txt (both BLEP variants) or quotient-flags.txt. The
two native images in each paired comparison are rebuilt from identical
source revision, fixture/package hashes, toolchain and native settings;
only the listed patch and flag differ. The exact emulator source is
d4afcda318d3e66decfc51bf6e24b2272f6bc86b with the previously documented
witness and passive-observer patches. This local build's fm1-live
SHA-256 is f333a7f93eeebb4dc6a0c77099559c70059ada5bf39b451cad96cf6d58a8a6d8.

Run the arithmetic check in a writable copy of this folder using
`bash check-edges.sh TREE` for BLEP or `bash quotient-test.sh TREE`
for FM/sub. Apply host-matrix.patch from the parent directory to
combined-oscillator/check.c and run.sh for the exact host comparison (use host-matrix-q.patch for the quotient or
host-matrix-i.patch for the integer edge variant).
Separate independent audio DMA logs are scored with witness-score.py
as in the parent. PCM digests are receipts, not an equivalence oracle
for a run that missed refills or activated its load guard.

The separate integer-edge alternative keeps the prior correction path
unchanged and bypasses it only if the original unsigned phase is outside
all relevant circular intervals. It uses radius step+1024 Q32 units
with step at most 2^28. The actual call-site invariant is
step=ph_inc_bounded(dt) with dt finite and nonnegative. Independent
review of the conservative bound found <803 Q32 units for step
rounding, phase conversion, rounded shift, wrap and boundary rounding
combined. The 1,024 pad refuses false quiet hits without altering the
reference waveform. 7,200,000 tests including boundary neighborhoods
match exactly at each of -O0 and -O2. The complete bank and directed
host performance corpus also match exactly. Pro layout: 580 B XIP
spare, 50,776 B permanent code, pool margin unchanged at 688 B.

## Observed outcome

The [paired results](results.md) and [full witness receipts](native-receipts.txt)
keep release and stress workloads separate. Peak is in ms; XRUNs and
independently failed DMA edges are two different counts.

- Rejected new floating-point split. Elite 657+900 went 14.795→15.200 ms,
  291+291 14.736→15.113, authored dual 900 15.279→15.663. Same heavy
  overrun counts; 35+38 had one more Elite overrun. The compact single
  correction site also slowed Pro dual 900, 15.276→15.825.
- Retain the integer check only as a diagnostic candidate. On authored
  dual 900 it cut peak 15.279→14.399 Elite and 15.276→14.400 Pro,
  with 167→166 firmware overruns and 334→332 failed independent edges
  each. On Pro dual high-pass 291 it cut 14.707→13.762, but did not
  reduce 176 firmware overruns or 351 failed edges on that case.
  Pro 657+900 reached 14.698 ms, still 176/352. This does not establish
  general real-time operation or native mixed PCM equivalence.
- The FM/sub quotient cut only 52/60 µs on Pro 827+867 at phase 0/11,
  without reducing missed refills. Keep it separate, not a bulk solution.
- Six actual sounding Synth One notes on patch 900, a playing Chicago
  program, full 909+808 and BREAK arrangement came down from
  11.251/11.242 to **10.786/10.789 ms** (Elite/Pro), with **0/671**
  independently failed refills on each. Both still activated the
  unchanged load guard once, which shortens 808 tails, so no release
  pass. Six-voice 827+Chicago previous candidate also missed no refills
  on either board but recorded 11.510/11.479 ms and one guard activation.
  Reverse order Chicago+827 Pro was 11.412 ms, also guard=1. These runs
  use held notes with Synth One arp off. Compare the separate authored
  900+900 fixture for live arps.
- Integer path native XIP spare 572/580 B (Elite/Pro), layout gates
  passed on both. All four variants' all-906 host digests and directed
  live-edit digests match stock. Native guard/demand behavior and
  worst-case audio parity are not claimed. No firmware defaults,
  threshold, latency, voice count, installer or device were changed.

Mixed fixture verification reads the real six held roots and wet
controls on the Synth One lane, the Chicago engine identity on the
other, nonzero output peaks in every lane, all 11 hits per drum kit,
and five installed BREAKs. In a working directory containing the
parent tools, generate the mixed project with
`inputs/project-heavy 2 0 2 inputs/p900-chi.objects s1-906.pack 1 900 85`
(or 827 in place of 900). With staged model files and builds in place,
run `stage-mixed.py stage CFG MODEL`, then
`bash witness-mixed.sh CFG MODEL p900-chi`, then score plus
`check-load-mixed.py` (0 denotes Chicago in `--programs`).
Reversed fixtures use kinds `0 2` and name `pchi-827`. The held
MIDI roots intentionally go only to the Synth One lane. The next
high-value check is to locate the first guard activation in this
mixed case with an unchanged guard and compare phase-aligned
callback attribution. No need to weaken either timing test.
