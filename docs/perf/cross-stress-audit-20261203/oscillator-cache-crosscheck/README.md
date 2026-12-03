# Cross-preset high-pass timing and larger oscillator lead

All measurements here are diagnostic, from the strict 360 MHz Elite and Pro emulator.
No hardware, release, installer, or production-default change. The provisional
boot-copy packing from 6546910 is the paired baseline on both models. Refills
were independently scored from guest DMA traces. This is a short three-scene
screen, not proof of the production 182-row gate.

## Exact high-pass inline: reject for default

Both packages link with unchanged 688-byte pool margin; app XIP free increases
16 B (Pro 1016 → 1032; Elite 1008 → 1024). Original PCM and raw synth state
matched in host tests covering 906 factory and 14 directed edits; it ran on 41
factory programs. Native comparisons:

| Workload | Model | Peak µs base → candidate | XRUN base → candidate | Failed independent edges base → candidate | Newly failed | PCM |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| #827 + Chicago, six held | Pro | 10138 → 10163 | 0 → 0 | 0/671 → 0/671 | 0 | equal |
| #827 + Chicago, six held | Elite | 10099 → 10157 | 0 → 0 | 0/671 → 0/671 | 0 | equal |
| #656/#627, dense 12 voices plus drum bursts | Pro | 15077 → 15036 | 176 → 176 | 352/669 → 352/669 | 0 | equal |
| #656/#627, dense 12 voices plus drum bursts | Elite | 15064 → 15029 | 176 → 176 | 352/669 → 352/669 | 0 | equal |
| #867/#900, unlike 12 voice | Pro | 12856 → 12748 | 154 → 141 | 307/669 → 282/669 | 27 | differs |
| #867/#900, unlike 12 voice | Elite | 12870 → 12707 | 154 → 142 | 308/669 → 282/669 | 24 | differs |

All heavy runs had one guard activation; the clean controls had none. Relative
scheduled-edge cadence, intended input and staged project content hashes match
within each pair; absolute first scheduled-edge timestamps differ. The
`arm_shift_ticks` receipt field is a first scheduled-edge offset, not the actual
arm event. Sent row counts (6/60/12) are host log observations, not instrumented
proof of acceptance. Virtual NOR was unchanged. Equal PCM in the failing dense
case means the failing outputs agree, not that the audio played successfully.
Do not infer an arithmetic mismatch from PCM divergence after shifted failures.
The gain is small and aggregate improvement does not excuse newly bad edges.

## Placement probe: no large common cache target

Same-image passive cache observations exactly matched prior raw DAC, DMA and
final RAM for each Pro case, with unchanged virtual NOR. Modeled XIP miss counts:

| Callback | C0 / C1 misses | Gross modeled C0 / C1 cost (µs) |
| --- | ---: | ---: |
| Dense edge 510 | 603 / 394 | 502.50 / 328.33 |
| Thinner edge 484 | 611 / 301 | 509.17 / 250.83 |
| Reversed order edge 361 | 454 / 199 | 378.33 / 165.83 |

These are observed gross charges, not removable time, and cannot be added
across cores. The leading named C1 dense bucket, bank_block, has 30 misses;
no common single candidate removes 0.3 ms. Main release gap remains real DSP,
not cache placement alone. A separate service comparison found the same failed
edge set for baseline, read-only USB/UI, and release/retrigger stress, with
failure onset before USB request or navigation. This does not excuse service
latency or qualify actual preset switching.

## Larger path under test: skip an inaudible oscillator, preserve phase

The opt-in diagnostic only skips oscillator 1 waveform math on the exact
oscillator-2 endpoint with a finite normal audible term and conservative raw
state checks. It still advances phase, so future balance edits do not reset
the oscillator. Host bit-exact stereo and internal state across 906 factory
programs and 14 directed cases; 663,100 skips across 87 factory presets and
57,073 directed skips. About 748 µs of exclusive oscillator-1 work in the
promising critical dense/thin core is an existing cost, not a realized saving
or confirmed per-frame admission. Reverse order remains separate.

Both a full inline and out-of-line guard failed Pro native link because the
permanent executable island pushed the unchanged global delay ring into CRT
status. That is a placement failure, not a timing result or license to reduce
delay or pool reserves. A matched guarded-memory donor experiment is separate
and pending. The passive observer generator here is not yet a scored admission
receipt. It needs exact-image, observer-off/on PCM/RAM/DMA/NOR parity before
counting prospective skips. No runtime configuration in this checkpoint.
