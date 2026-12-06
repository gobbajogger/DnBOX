# Localize the last Solitude DMA miss to private 808 work

Rebuilt the native [held-attack candidate](../solitude-attack/) after
temporary storage reset. The reconstructed ELF files are not hash-identical
to the older ELF archives; the runner, published controller/seed packages
and 906-preset data match the original hashes, and both new instrumented
replays exactly reproduce the old 8.5 s DMA, timing and per-model PCM
receipts. Source, full Room and held-note control, guard and 360 MHz clock
are unchanged. The native load check finds six held Synth One notes plus
Chicago, both kits (11/11) and five installed BREAKs. NOR is unchanged.

- **Edge 621 at 7.889976 s (Elite) / 7.889974 s (Pro):** only 2,048/4,096
  bytes reached the released DMA bank before it was reused. The final
  global FX producer had completed 240/256 frames when the edge fired.
  The renderer then completed 99.946 / 91.636 µs after the edge.
  Edge 622 sees the resulting active-bank write. These are two bad
  edges from **one firmware XRUN** per model.
- **Compare passing edge 619:** also 512 frames in three spans, but
  190+66+256 rather than 48+208+256. Between 909 mix publication and
  808 mix publication the three spans cost 2.891 ms total on both models
  at edge 619; at 621 they cost 3.597 / 3.581 ms. The 808 prefix was ready
  **before** the 909 publication on both models in each of these spans.
  The 808-to-Synth-One mix interval did not rise. A long final join is
  not evidenced by these markers; the effects stage was still producing
  samples at the deadline.
- **Diagnostic marker, Pro only:** observation has guest instruction
  overhead and is used for attribution, not rate qualification. Since
  the existing prefix was already ready, the instrumented private 808
  render + shaping rose from 2.746 to 3.437 ms across the three spans.
  Measurable wait on 909 was zero at the marker resolution; ordered
  808 mix changed only 0.139 → 0.146 ms. Private kit work, not a queue or
  barrier, is the large change. The two blocks are different musical
  states; this is not a pure benchmark of the 808 kernel.
- **One-tom transfer trial, Pro:** extended the existing contiguous
  BD/SD/low-tom prefix route to eligible held Synth One without ARP.
  Does not change lane summation order. Peak 11.696 → **11.663 ms**;
  edge 621 still fails, edge 622 still reports active-bank writes,
  and the guard still fires. The follow-up tap showed an empty prefix
  on every relevant span, so the existing planner vetoed the transfer.
  Do not credit the small peak change to a tom moving cores. This
  negative control is **not selected**. No whole-run audible parity
  claim for guarded runs.

## Replay

Rebuild source with `rebuild-candidate.sh REPO NEW_WORKTREE CFG MODEL`.
Use the [stage instructions](../README.md), the
[full-arrangement mixed fixture](../whole-bank-cost/fixture.c) and
the [mixed witness](../small-step-oscillator/witness-mixed.sh).
Pass program 627 as in the original patch and run phase 0 for 8,500 ms.
Use the existing passive observer, widened to 0–8500 ms, and
`guard-words.py` to generate address/width input. For the diagnostic
image, append `eng_808_diag_phase` (a four-byte symbol from native nm).
The optional reconciling script `late-window.py RUN WORDS 619 622`
joins publication snapshots to **scheduled** witness deadlines, not
to firmware-completed-half counts. The first and last write fields
describe the bank that was writable during that interval.
Use `window-summary.py ELITE_JSONL PRO_JSONL` for the compact comparison.

Physical period 11.605333 ms; the separate target is 10.809 ms with no
overload guard. Nothing here qualifies a build, changes a production
default, writes a keyboard or publishes a release.

## Which 808 voices were sounding

A second passive run of the unchanged Pro image had **byte-identical
PCM and DMA JSONL** with the extra RAM taps enabled. All six snippets
at the 909/808 publication of passing edge 619 had BD, SD, LT, MT,
cowbell and cymbal active. In the failing block, the 48-frame span
had those same flags. At pattern step 4 (208 and 256 frames) high tom
and open hat joined them. Cost per sample had already risen in the
first 48-frame span, so the two voices are a contributor candidate,
not proof that they account for all of the increase. The dynamic
planner had also selected an empty core-0 prefix in these spans; the
early body marker meant the buffers were initialized, not that BD/SD
calculations had moved. A separate test is needed to force an admitted
contiguous prefix when those native lanes are active.

## Held-attack comparison on other presets

The same rebuilt source with only the held-attack patch and flag
different was compared under the same held-note workload and 8.5-second
phase zero. Readbacks verified the intended presets, six roots, Chicago,
both kits, BREAK and the factory inserts. All of these runs had
zero firmware XRUNs and zero bad DMA edges.

| Program | Elite peak, base → attack | Pro peak, base → attack | Guard |
| --- | ---: | ---: | --- |
| 657 Lost in Space | 11.429 → 11.334 ms | 11.425 → 11.367 ms | Still 1 on each |
| 893 Swarv | Not run | 11.396 → 11.373 ms | Still 1 on Pro |
| 900 Parallel Sitcoms | 10.636 → 10.621 ms | 10.693 → 10.671 ms | 0 throughout |

For #900 each board's baseline and candidate matched its own native
PCM bit for bit. #657 triggered the overload guard in both builds and the
full-capture hashes differ; do not infer bitwise parity or attribute
the entire improvement to envelope admission from timing alone.

## Function profile

Separate non-witness PC samples use two 10 ms windows, 7.856–7.866 s
and 7.879–7.889 s on the unchanged attack image, after USB notes have
been injected. Core 1's `tom_tick_mode` share rises 2.16% → 4.22% and
`d9_render` 7.60% → 9.17%. Core 1 also does less generic Synth One
voice work while core 0 does more. This is location evidence, not
a per-voice timing measurement, full late-callback coverage, or a
guaranteed saving. In particular, the open hat does not show as an
isolated measured contribution in these PC summaries.

## Test the newly identified hot-kit configuration

The `busyprefix` trial bypasses the empty-prefix decision only when all
three 808 toms and the open hat are active, the six-note Synth One lane
is eligible for early processing, both kits are on the peer, and the
span is at least 128 frames. It moves a contiguous BD/SD/three-tom
prefix, keeping the original sum order. This is an opt-in experiment,
not a suggested shipping change.

The Pro trace verifies actual admission: mask 31 on the 208- and
256-frame spans of the 48+208+256 callback (edge 622 in this image).
That callback still missed, and the full replay regressed from **2 to
8 bad DMA edges** and **11.696 to 12.093 ms**. It is rejected. This
rules out forcing the whole prefix on that condition; it does not
disprove every possible partition. The next targeted optimization
should reduce exact private tom work, using the existing tom state
tests and the active-onset workload, rather than moving more unmeasured
work to the already busy synth core. Keep the early guard and release
deadline unchanged.
