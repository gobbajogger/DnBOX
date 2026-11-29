# 909 common-work audit: stop before low-value rebuild

Inputs are committed diagnostic ref 63ad1dcc and the read-only restored phase-cache source. The restored 909 implementation hashes b04f762a08e01da7f23ba377dcd5db89793a51111ff1658ca6e6ec972cc39d7a, unchanged from the earlier e41 profile attribution. The profile itself is from the older joined full-518 native ELF, not a claim about cycle attribution in the newer phase-cache binary; it matches its uninstrumented control's PCM and completed/stale counts. Its values are sampled weighted peer-PC residency only, not exclusive worst-block time. The phase-cache isolation is a separate earlier run and diagnostic-only workload reduction.

| Proposed optimization scope | Existing sampled ticks | Share of profile's 3,547,489 peer ticks |
|---|---:|---:|
| entire inlined cymbal section | 82,985 | 2.34% |
| whole separate emit helper | 52,815 | 1.49% |
| all inlined dispatch setup and noise | 8,775 | 0.25% |
| those three together | 144,575 | 4.08% |
| all mapped 909 including active render bodies | 570,061 | 16.07% |

The structural common work is already hoisted: shared noise is performed once per render span; active voice admission and pan/aux setup are once per voice; mixer mode and cymbal distortion class dispatch once per voice/span, not per sample. The left/right bus multiplication is not generally redundant: projected pan steps, sends, signed zeros, ordered sums, and aliased generic outputs are relevant. Centered variants are already represented in earlier diagnostics and don't close this target. The two hats refer to the same source asset, but read independently phase-shifted sample positions and maintain separate playback/envelope/shape state; the 6 ms choke is not a phase-equality guarantee. Full HH expansion alone would require 40,500 B of PCM before any checkpoint state, larger than the 27,464 B pool margin. It cannot replace the 909's phase/decode state, and the total sampled cymbal region would remain a small opportunity.

Tom arithmetic is the largest separate sampled body, but the previous exact settled shortcut already admitted 69.1% of tom spans and delivered only 6 µs at +560 B XIP. Generic per-sample voice oscillators, nonlinear shapers and filter recurrence still do distinct work, not safely shareable without proof of bit-identical input/state. The earlier independent IMA transition variant cut only pre-synth-note stale spans in the matched 607 experiments and is not repeated here.

The committed #518 diagnostic with Chicago and active BREAK removed still hits 17,770 µs / 164 xruns, 6,961 µs over the 10,809 µs target. The ablation cannot ship. Candidate shortcuts would save only a subset of the observed residency; shares cannot be converted into a universal upper bound for this failing replay, but provide no evidence that a sample/classifier code change is worth pursuing instead of the larger active synth/control stages. No source changes, native claim, release, or push.
