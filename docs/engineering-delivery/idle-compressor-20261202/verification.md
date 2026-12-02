# Enabled compressor at settled idle

Baseline: DnBOX PR #1036, `b3251242d354b08c81659ea9bedbbb4c3fbc6b73`.
The actual saved dual-Synth-One project's master compressor is enabled (ratio
pot 4). Existing code rejected its quiet fast path solely because it was
enabled. At the observed stopped state, detector, reduction, target, pump
and gain-step were positive zero, and linear gain was already at makeup.

The new quiet-span path remains conditional on all old signed-zero, volume,
filter and limiter checks. A compressor is admitted only at those exact
fixed points. Every sample would otherwise leave its gains and PCM unchanged,
advancing only the power-of-two control period. Advance that clock with the
same modulo result. Audio and ordinary dynamics continue through the normal
path as soon as input or history is nonzero. No bypass or gain setting changes.

## Native comparison

Seven-second strict stopped-project comparison on ba83317a, the same runner
used for #1036's 14% figure, paired with the same project, banks and hardware
model. Idle load read from the same Q8 field as the firmware display.

| Dual Synth One stopped | Displayed load | Last 512-frame service | Q8 | Late refills |
| --- | ---: | ---: | ---: | ---: |
| Elite baseline | 14% | 1,781 µs | 38 | 0 |
| Elite candidate | 11% | 1,408 µs | 30 | 0 |
| Pro baseline | 14% | 1,777 µs | 38 | 0 |
| Pro candidate | 11% | 1,403 µs | 30 | 0 |

All four stopped PCM captures are bit-identical, including every silent
sample. Real time and enabled dynamics are not inferred from that silence:
targeted master tests compare complete state and PCM against one-sample
processing with the compressor enabled, two makeup settings, both limiter
states, and odd or even block lengths. Existing master/stereo, generic voice,
silent advance and settled-tail tests are complementary checks.

The paired native links retain 12 B Elite / 20 B Pro application flash and
688 B pool margin each, with unchanged static RAM. This variant reuses the
block-stable semitone ratios and the clean history scan from the related
study. It does not include that variant's band-pass cache: the tested
combination overflowed flash with the locked memory profile. Do not merge
both versions unchanged. No hardware runs, publishing, or full release gate.
