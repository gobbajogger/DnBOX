# K2-only analytic band-limit edge check

For K2, the existing quiet-mask test excludes circular neighborhoods of phases 0 and 1/8 of a turn. The nearest edge switches at 1/16 and 9/16. One unsigned subtraction and the sign bit select that edge, after which the original inclusive radius check is unchanged. This opt-in only replaces the K2 predicate. It does not alter phase stepping, waveform values, BLEP fallback arithmetic, or the prior K1 predicate. It is not the archived lookup-table test for both K1 and K2 or the earlier shared K0 fusion.

The red test rejected a genuinely quiet phase. After the implementation, UBSan verified 63,671,372 exact oracle decisions, including cutoff-adjacent and midpoint cases. Whole-bank selected host PCM/state digests match across 906 presets and 13 directed live edits. The isolated Pro diagnostic links at 550,568 app bytes, 144 bytes smaller than stock, with unchanged 320 B ordinary SRAM and 8,880 B audio-pool margins. No firmware default changed.

The live comparison uses stock versus this isolated candidate on the same rebuilt strict Pro emulator, legacy controller, immutable projects and mirrored #891/#317 tapes. Report independently witnessed missed refills and callback-level timing separately. The experiment does not alter the release target or qualify device playback.

| Pro order | Matched first full callback and peak | Independently missed halves | Firmware late |
| --- | ---: | ---: | ---: |
| #891/#317 | 12.686 → 12.435 ms | 244 → 157 | 122 → 80 |
| #317/#891 | 12.362 → 12.366 ms | 96 → 91 | 49 → 47 |

The frame 185344 wet state and previous state match within each order before guard, with the same fixture and tape. Both images still miss e363 and apply guard later. Forward recovers 128 physical flips and adds 41, while reverse recovers 39 and adds 34. The net reductions therefore are **not** a claim of no regression. Captured PCM agrees up to the first changed half (ordinal 369 in both orders), after the already-present first missed flip 363; full captured PCM is not byte-identical. Host PCM/state parity does not change that qualification caveat. The longer non-admitting regression check and native instruction attribution are next.

[Paired receipt](bank-k2-comparison-verified.jsonl) · [Forward proof](proof-bank-k2-pro-891-317.json) · [Reverse proof](proof-bank-k2-pro-317-891.json) · [Opt-in patch](bank-k2-analytical.patch) · [Boundary oracle](check-bank-k2-nearest.c).

## Bank coverage note

Stock #715/#859 also reached the agreed genuine wet load in both Bass positions before guard, frame 185344. The first full callback was 13.200/13.201 ms; the stock peaks were 13.743/13.201 ms, with 309 and 259 missed refills. This brings the rebuilt stock Pro sweep to 10 distinct presets, not all 906. [Forward proof](proof-bank-rebuilt-pro-715-859.json) · [Reverse proof](proof-bank-rebuilt-pro-859-715.json).
