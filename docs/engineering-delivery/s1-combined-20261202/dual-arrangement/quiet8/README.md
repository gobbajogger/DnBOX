# Wider exact 808 bank tile: not adopted

Attempted an eight-frame tile only when all six phases have at least
nine steps to the next half/wrap edge and eight frames elapse before
drift refresh, with no pending jitter and enough output space.
A failed eight-frame test can still admit four; the scalar path is
unchanged. The increment's 4x tuning cap, jitter and bounded drift
keep 9*step in uint32_t. Each successful tile preserves updated phases
and drift counter, the shared bank sample, and the optional cowbell
pair. Pi32 copied-code placement names the new helper explicitly; a
successful link alone left a bad relative transfer before that fix.

The patch is included as a testable experiment only, not applied to
firmware. Exact base: a427910d96eea0318a5e87d59192391bb0571316.

## Host equivalence

Pass two trees (one unchanged, one with the patch applied) to
`bash run.sh STOCK CANDIDATE`. Compile without contraction at O0 and O2.
The baseline test first rejected the absent eight-frame path. Each
successful run covers 15,120 directed boundary cases, including 168
eight-frame and 5,652 four-frame admissions. It compares 16,000 full
kit blocks (8,000 using split BODY/metal/render-rest), signed output
on all four buses, raw metal output and complete dynamic kit state
including choke, tuning, parameter edits and non-unity gains.

Native app flash cost: +96 B, leaving 1,724 B Elite, 1,732 B Pro.
Permanent copied code stays 51,124 B and reserve margin 688 B
on both. Both copied-code audits passed (6,999 relative transfers).
Use the parent directory's pinned runner, staging and load checks for
the native reproduction. Test case is 8.5 seconds, phase 0, same
published preset pack, full mixer, both drums, BREAK, and authored wet ARP.

| Model | Presets | Stock → tile peak (ms) | Firmware overruns | Independent bad edges |
|---|---|---:|---:|---:|
| Elite | 460 + 867 | 13.864 → 13.893 | 176 → 176 | 352 → 352 |
| Pro | 460 + 867 | 13.843 → 13.878 | 176 → 176 | 352 → 352 |
| Elite | 867 + 460 | 13.258 → 13.248 | 176 → 176 | 351 → 351 |
| Pro | 867 + 460 | 13.252 → 13.239 | 176 → 176 | 351 → 351 |
| Elite | 35 + 38 ARP | 12.172 → 12.183 | 13 → 18 | 26 → 35 |
| Pro | 35 + 38 ARP | 12.162 → 12.184 | 18 → 16 | 35 → 32 |

The guard activated once in each run, so no row passes the 10.809 ms
release gate. Both held-order DAC digests match stock; distinct ARP
dropout timing is not a DSP equivalence comparator. End-state checks
confirmed each required voice/ARP workload and all 11 rows per drum kit.

## Attribution and next target

The stock time-weighted sampling window is 4900..4960 emulated ms:
both ordering permutations, Elite and Pro. It is a profiling run
without the DMA witness (single stepping differs); never use it for
release timing. The generic voice body is 10.28–13.05% on an individual
core across those four profiles, with the oscillator-pair leaf another
4.48–5.56%. The 808 bank body is about 1.1% on the more exposed core
before separately accounting for the quiet helper. Those percentages
include wait/UI time, are not critical-path or deadline savings, and
must not be added across cores.

To distinguish inlined work, the Pro tile image was rebuilt with
`-g` only for s1c/s1u and both orders replayed on that exact image.
Debug compiler output differs from stock (even the oscillator leaf
size); use the debug ELF for line attribution, never map these offsets
back to the stock image without a same-code proof. Reports in
`results.txt` leave unattributed PCs visible. FM/noise is 1.94–3.36%
of a core and the filter/output lines are 0.82–1.13%. That prioritizes
FM/noise and oscillator work over another isolated filter microcut.
For the same full chord fixture, #460 has a square-pulse morph plus a
saw, FM amount zero at target and a nonzero noise-LFO route; #867 has a
triangle/square and pulse/saw morph, plus nonzero FM modulation and the
same noise-LFO route. Confirm eligible frame counts on smoothed controls
before starting any specialization.

Next test an exact lane-wide reuse of the noise LFO lookup (not the RNG
or voice amplitudes), accounting for scalar, split peer, fallback and
moving controls so the lookup is evaluated after its original LFO state
update. In parallel where useful, evaluate fixed square/pulse morph
outputs for the non-bandlimited route, but preserve IEEE rounding and
all other morph routes. Keep 808 settled-gain fusion as a lower-priority
bounded test; the tile measurement is not a reason to weaken the gate.
