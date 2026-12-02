# Held heavy preset optimization, without changing audio

The released patch is unchanged. This is separate from slot/preset
policy: the oscillator fast paths check topology and phase, not preset
number. Bench code, masks, presets and verified direct-DMA witness are
documented in the parent directory and sibling coverage checkpoint.

## What costs time

The 906-row screen catalogued topology, not CPU ranking. The native
paired test now explicitly covers both plain BP and band-limited LP/BP
under the same 12-sounding-voice, 909, 808, BREAK and wet insert load.
The stock 827 + 827 fixture resets the stress bar: no 867 needed.
The family check includes 657 + 900 (neither is 867), and 827 + 867
as the alternate lane order of 867 + 827.

In a separate Pro PC-sampling run, 4900..4960 emulated ms, the
band-limited morph function alone accounted for 12.66% / 11.57% of
the sampled core windows for 827 + 827. For 657 + 900 it was 14.11% /
10.82%; the generic voice body was 15.48% / 11.54%, not including the
morph leaf. Those samples include wait and unrelated work, so neither
percentages nor separate cores can be treated as reclaimable wall time.
As a causal check on the scheduling side, the measured 460 + 867
808 wait-plus-mix window was no more than 0.201 ms per entire refill
even if all of it were free; we did not change that schedule.

## Exact candidate paths

1. **Plain 0/2 pair** skips generic oscillator dispatch once the engine
   has the actual current kinds 0 and 2, not merely those kinds in the
   preset targets. It refreshes its flag when either smoothed morph
   value changes. The test injects the real settled values read back
   from both native boards for 867, then exercises live morph edits.
2. **General edge-free polyBLEP** returns the existing plain morph
   only if all corrections that would be used are identically zero.
   Tests the original rounded shifted phase, not an algebraically
   rewritten shift. On edge hits it calls the stock logic.
3. **Triangle-square one-edge path** removes dynamic waveform looping
   for kind 0. With 0 <= dt <= 1/4, the phase edge and square's shifted
   edge cannot overlap. In the middle half, the phase BLEP is zero;
   outside it, the shifted BLEP is zero. It evaluates exactly one
   correction, keeps the original rounded shift and blend, and uses
   both original corrections when their ranges may overlap. The
   half-domain endpoints are included in the conservative proof. No
   reciprocal approximation, state cache, shortened tails, disabled
   modulation, removed voices, or added playback latency.

The host tests stream hashes of full stereo audio, exact dynamic voice
state, voice RNG and LFO state over all 906 and directed live-control
tests. The independent oracles exercise 200,000 plain endpoint phases
and 500,000 polyBLEP edge cases per bandlimited candidate. In all runs
the native format and PCM math are unchanged. Observed DMA PCM in a
late render is not a suitable DSP parity oracle.

Apply the parent cold-Delay location patch first, then only one of
these candidate patches and its corresponding flags. The native
negative for the plain candidate without relocated cold Delay overflowed
the permanent code region. Compare exact candidates to the same
cold-Delay-only native source and run the relocation audit before DMA.
Host script arguments: STOCK CANDIDATE exact-906.pack new-out-dir.
Cold Delay comparison is a diagnostic resource enabler, not an enabled
release change or a basis for relaxing the pool limits.

## Paired native results (ms)

Every held row below had 176 firmware overruns in each variant, and the
guard still activated. A lower peak does not qualify playback.

| Workload, board | Cold Delay only | Plain 0/2 | General edge-free | One-edge kind 0 |
| --- | ---: | ---: | ---: | ---: |
| 827 + 827, Elite | 16.375 | — | 15.437 | **15.275** |
| 827 + 827, Pro | 16.360 | — | 15.466 | **15.240** |
| 867 + 827, Elite | 15.929 | 15.985 | **15.016** | 15.065 |
| 867 + 827, Pro | 15.949 | 15.991 | **15.017** | 15.075 |
| 657 + 900, Pro | 15.730 | — | **14.925** | 15.515 |
| 460 + 867, Elite | 13.842 | **13.669** | — | — |
| 460 + 867, Pro | 13.843 | **13.662** | — | — |

The exact band-limited changes shave 0.8–1.12 ms on examined peak
cases, not enough to clear the 10.809 ms target. The one-edge path
costs 404 B of permanent code RAM and 400 B of app flash vs relocated
Delay base, leaving 1,404/1,412 B app flash and the same 688 B pool
margin. Relocation audits pass on both boards. General edge-free uses
316 B of permanent code and 320 B of flash. Neither has a complete
qualification: one-edge worsened the Pro authored 35+38 case from
16 to 17 overruns; general edge-free kept the count at 16 but made
that peak 0.051 ms worse on Pro. Plain 0/2 regresses 867+827 and
authored ARP, so it remains off.

Absolute stock peaks in the new stress sentinels are 16.385/16.404 ms
for 827 + 827, and 15.744/15.726 ms for 657 + 900. Swapping the
867/827 slots makes the actual peak 16.207/16.208 ms. The Pro passive
observer is byte-identical to stock and reports both long spans of
that event-sliced peak on mask 0x0B (both drums plus B on core 1);
B returned roughly 1.46–1.48 ms after A mixed. The dual-827 peak
uses 0x0A. This distinction makes testing a targeted planner change
useful, unlike assigning one static plan to all patches.

No default firmware changes or published build.
