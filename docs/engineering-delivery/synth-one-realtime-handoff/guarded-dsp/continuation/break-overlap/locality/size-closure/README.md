# Synth One code size versus full-arrangement timing

Diagnostic only. Start with d0e2d3b and the published early BREAK overlap patch.
Rebuilt the Pro control with the same toolchain and replay. The low-size modes
change the two Synth One translation units only, not the workload, clock,
voice count, device protection, or wet effect settings. Neither size build
is a real-time playback candidate.

| Pro, strict 360 MHz, 8 s | App flash free | Peak callback | Firmware XRUNs |
|---|---:|---:|---:|
| O2 + early BREAK, phase 0 | 2,496 B | 14,540 µs | 110 |
| O2 + early BREAK, +2 ms | 2,496 B | 14,823 µs | 103 |
| Os, phase 0 | 4,468 B | 15,017 µs | 111 |
| Oz, original linker script | 5,892 B | Boot-time fault | Not scored |
| Oz, closed SRAM call graph, phase 0 | 5,892 B | 16,177 µs | 118 |
| Oz, closed SRAM call graph, +2 ms | 5,892 B | 15,819 µs | 116 |

Static RAM and pool are unchanged (97,632 / 98,304 B, pool margin 584 B
above the 8,192 B reserve). Both playable variants admitted six sustained
live ARP notes, both 11-row kits, Chicago, BREAK, and full original tails
with wet Room and delay. No writes. Fallback emulator XRUN counts are not
the independent DMA witness. Do not use either lower-size mode for the
10,809 µs / zero-dropout release gate.

## Size build fault and repair

The crash record at 879 ms showed core 0 PC 0x01c662c2 and return address
0x01c09af0, with DBG 0x1000. Mapping the return through the actual relocation
shows `s1u_lfo_tick` at 0x02001c70 immediately after a relative call to
`s1u_sin` at 0x0205e440. Oz had outlined the helper outside the copied range,
so the identical relative branch from SRAM targeted 0x01c662c0, in the
non-executable pool. It also introduced other external calls. Link fit
and the pre-existing entry-point audit alone would miss these escapes.

The patch packs the outlined helper sections into the existing guarded island.
The new audit rejects unknown/indirect and escaping call/goto targets:
521/521 edges closed in the O2 control, 26 escapes in uncorrected Oz, and
533/533 edges closed in corrected Oz, which boots and completes the heavy
fixture. The corrected island takes 19,240 B of the same 20,352 B allocation.
The structural fix is valid for this diagnostic. The performance regression
means it should not be promoted. This also shows a smaller flash footprint
alone is not a good proxy for callback latency.

## Audio reference and portable differential

The portable O2/Oz check uses the same source with the serial consumer and
portable math kernels. It matches 694 factory programs plus INIT, 8,966,635
stereo frames and complete part/arena state exactly. Pad and Organ had extended
release tails. The single-thread harness is not evidence for the concurrent
publication ring or the Pi32 native output.

Separately reran the 906-case original-host comparator on the pinned
unified-releasephase baseline with equal note tapes and aligned render
boundaries. Every preset was within 1 dB and below -40 dBr stereo residual,
with the worst preset at -47.56 dBr. Pad release residual was -87.34/-94.06
dBr, Organ -94.82/-96.85 dBr. Final-second active-band spectral RMS error
was below 0.001 dB on these holdouts. This comparison validates the sound
target, not either lower-size firmware build. The portable and original
bank sets are distinct.

## Reproduce

Use the parent's Pro build/stage/replay workflow with the appropriate
settings file in this directory. Apply close-oz-island.patch only for the
corrected Oz test. Use separate build profiles. Use the same 8,000 ms
replay, `--diagnostic-full-tail`, offsets 0 and 2, no speed/cache overrides.
Run `python3 check-control-flow.py <ELF> <toolchain>/common/bin/objdump`
before replay. For the portable serial check run
`WORK_SPLIT_START=2 WORK_TILE=256 bash check-oz-serial.sh <source> <source>`.
The command compares GCC -O2/-Oz portable DSP, not vendor compiler output.

For the original host comparison use bank-compare.py with the pinned inputs
and same-note-tape plus common-project-tuning from the original reference
workflow; score with score-reference.py. Preserve the reference for future
candidates rather than rerendering it on a Mac. The next step is to remove
work in the busiest callback paths or cover substantially more of them with
real SRAM; do not pursue blanket size flags as a timing route.
