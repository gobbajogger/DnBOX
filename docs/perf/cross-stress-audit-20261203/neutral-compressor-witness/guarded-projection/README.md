# Guarded Main/Room-out compressor projection: reject

Keep this prototype and the Chicago donor off by default. It is not a release
candidate. The proposal compacted neutral state progression across an existing
Room span without touching Room-in and its stereo/twin copy. Original refresh
results are projected exactly from the original final refresh operand. Any
exceptional input materializes original prefix state and then uses stock.

The test mutation dropping the last refresh failed. The directed unit
differential covered 49,680 spans, with 327,840 projected samples, exact
stereo and all control state, and immediately edited continuations. Integrated
host A/B was exact on 906 factory presets and 14 directed tests, with 568,016
Main and 580,479 Room-out factory admissions. A separately tested minimal leaf
matches all eight state words and stereo output for 9,196 calls, including
fallback and subsequent normal values; its repeated checks have no native
gain or deployment proof.

The original native inline candidate failed the permanent hot-code/CRT
layout gates. The measured Pro projection places three helpers in an
explicit low-RAM region using absolute entries, and relocates Chicago's two
block-only setup/finish leaves to flash. The capacity assertions remained
enabled and the delay ring stayed at 158,400 bytes. The final package
exactly contains the copied 868-byte C1 segment. Measurement uses guarded
Pro at 484 free XIP bytes and 688 bytes above the pool reserve. The
Chicago-placement-only control has 984 free XIP bytes and same reserve.
This experiment changes code/data addresses; do not infer general isolation
or promote either placement.

| Pro case | Unmodified packed peak µs / XRUN / bad DMA | Chicago-only placement | Placement + projection |
| --- | --- | --- | --- |
| Dense #656/#627 | 15077 / 176 / 352 | 15132 / 176 / 352 | 15088 / 176 / 352 |
| Unlike #867/#900 | 12856 / 154 / 307 | 12845 / 154 / 309 | 13022 / 170 / 339 |
| Clean #827+Chicago | 10138 / 0 / 0 | 10119 / 0 / 0 | 10244 / 0 / 0 |

Both hard cases still have one guard, all clean zero. Dense and clean
PCM are bit-identical. Unlike adds 36 newly failed edges relative to its
placement-only baseline, recovering six, and PCM differs. The dense
44 µs improvement against placement-only recovered none; the untouched
packed baseline is 11 µs faster than the combined image. Clean worsens
125 µs versus placement-only. Cadence hashes and script inputs are
matched; absolute first scheduled edge offsets differ. Virtual NOR
matched the original staged virtual seed. A redundant virtual final
rewrite hit host ENOSPC once but the retained seed and all complete
DAC/RAM/DMA artifacts independently checked; passive rerun preserved them.

The passive dense cost rerun is byte-identical to the candidate timing run.
At C0 with the same three Room span entries and same 512-frame scope, the
compressor call bodies charge about 86 µs less than the original packed
image, but the enclosing Room renderer charges about 80 µs more. That is
exclusive opcode cost, not end-to-end savings, and the deltas include
layout and parent implementation. The C1 capture overlaps a different
number of spans (two versus three); do not compare C1 costs directly.
Neither plausible local savings nor exact host PCM justifies adopting
this whole-path regression. Pursue the larger shared active voice work;
no hardware or publication.
