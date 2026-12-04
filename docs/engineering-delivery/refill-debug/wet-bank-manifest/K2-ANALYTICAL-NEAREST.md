# K2-only analytic band-limit edge check

For K2, the existing quiet-mask test excludes circular neighborhoods of phases 0 and 1/8 of a turn. The nearest edge switches at 1/16 and 9/16. One unsigned subtraction and the sign bit select that edge, after which the original inclusive radius check is unchanged. This opt-in only replaces the K2 predicate. It does not alter phase stepping, waveform values, BLEP fallback arithmetic, or the prior K1 predicate. It is not the archived lookup-table test for both K1 and K2 or the earlier shared K0 fusion.

The red test rejected a genuinely quiet phase. After the implementation, UBSan verified 63,671,372 exact oracle decisions, including cutoff-adjacent and midpoint cases. Whole-bank selected host PCM/state digests match across 906 presets and 13 directed live edits. The isolated Pro diagnostic links at 550,568 app bytes, 144 bytes smaller than stock, with unchanged 320 B ordinary SRAM and 8,880 B audio-pool margins. No firmware default changed.

The live comparison uses stock versus this isolated candidate on the same rebuilt strict Pro emulator, legacy controller, immutable projects and mirrored #891/#317 tapes. Report independently witnessed missed refills and callback-level timing separately. The experiment does not alter the release target or qualify device playback.

| Pro order | Matched first full callback and peak | Independently missed halves | Firmware late |
| --- | ---: | ---: | ---: |
| #891/#317 | 12.686 → 12.435 ms | 244 → 157 | 122 → 80 |
| #317/#891 | 12.362 → 12.366 ms | 96 → 91 | 49 → 47 |

The frame 185344 wet state and previous state match within each order before guard, with the same fixture and tape. Both images still miss e363 and apply guard later. Forward recovers 128 physical flips and adds 41, while reverse recovers 39 and adds 34. The net reductions therefore are **not** a claim of no regression. Captured PCM agrees up to the first changed half (ordinal 369 in both orders), after the already-present first missed flip 363; full captured PCM is not byte-identical. Host PCM/state parity does not change that qualification caveat. The longer held regression check on the previously troublesome pair and native instruction attribution are next.

[Paired receipt](bank-k2-comparison-verified.jsonl) · [Forward proof](proof-bank-k2-pro-891-317.json) · [Reverse proof](proof-bank-k2-pro-317-891.json) · [Opt-in patch](bank-k2-analytical.patch) · [Boundary oracle](check-bank-k2-nearest.c).

## Bank coverage note

Stock #715/#859 also reached the agreed genuine wet load in both Bass positions before guard, frame 185344. The first full callback was 13.200/13.201 ms; the stock peaks were 13.743/13.201 ms, with 309 and 259 missed refills. This brings the rebuilt stock Pro sweep to 10 distinct presets, not all 906. [Forward proof](proof-bank-rebuilt-pro-715-859.json) · [Reverse proof](proof-bank-rebuilt-pro-859-715.json).

## Longer held check on the previously troublesome pair

Same exact Pro runner and matched #867/#900 tape, 13.2 seconds per arm. These arms never reach a fully wet callback before guard, so they are wider regression checks, not all-load qualification or proof that K2 never activates there.

| Order | Peak refill | Independently missed halves of 1,074 | Firmware late |
| --- | ---: | ---: | ---: |
| #867/#900 | 12.651 → 12.432 ms | 525 → 352 | 265 → 177 |
| #900/#867 | 12.787 → 12.807 ms | 552 → 541 | 277 → 272 |

Forward adds 105 and recovers 278 physical failures. Reverse adds 101 and recovers 112. First physical failure stays at e320; captured audio differs first at ordinal 326/334 respectively. Both use guard. [Long held comparison](bank-k2-held-comparison.jsonl) · [Exact scorer](score-k2-held.py).

## The faster oscillator render is real, even where the peak barely moves

Mapped instruction captures of callback 362 reproduce the per-build output and timing across the target window and well afterward. The originally measured #317 generic voice body goes from **907,454 to 867,684 executed instructions** and uses **264.210 µs less modeled CPU service**, identically on either core. #891's generic instruction count and service, the #317 BLEP helper, and the voice wrappers are unchanged in this matched callback. In #891/#317, the saving is on the peer doing Bass B and core 0 waits 254.965 µs less. In reverse, the saving is on core 0, which waits 264.456 µs longer for the peer; the wall peak is therefore essentially unchanged. This attributes the first full-load improvement without attributing every later missed or recovered physical edge. [Exact instruction scope](bank-k2-op.jsonl) · [Scope scorer](score-bank-k2-op.py).

## Cross-check on Elite

With exact Elite stock and candidate images and the same paired projects/tape, the two directions again match each other's before-guard callback state at frame 185344 within each same-order comparison.

| Elite order | First full callback and peak | Missed physical halves | Firmware late |
| --- | ---: | ---: | ---: |
| #891/#317 | 12.700 → 12.432 ms | 245 → 160 | 123 → 81 |
| #317/#891 | 12.382 → 12.415 ms | 94 → 93 | 48 → 49 |

Forward recovers 123 and adds 38. Reverse recovers 35 and adds 34. First physical miss is e363 in every arm; captured PCM first differs at ordinal 369/431 after that miss. Guard remains active and the slower direction is still above target. This confirms the larger test gain across both models while the reverse remains essentially flat, not a release pass. [Elite paired receipt](bank-k2-elite-comparison.jsonl) · [Elite forward proof](proof-bank-k2-elite-891-317.json) · [Elite reverse proof](proof-bank-k2-elite-317-891.json).
