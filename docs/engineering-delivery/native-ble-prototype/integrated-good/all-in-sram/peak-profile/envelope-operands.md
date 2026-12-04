# Exact held-envelope operand repeats on the two same-image peaks

An observer captured all 6,144 `voice_run_generic` entries during each previously detected peak, with raw per-voice inputs from RAM. It exactly reproduces the already verified audio, DMA trace, terminal SRAM/scene state, package, and virtual flash of the passive control. No guessed type offsets: [a PI32 layout extraction](native-layout.c) checks the selected config (engine size 2,856; voice array offset 840; 184 B per voice). All 512 six-entry cohorts per core followed the actual ascending slot order and had one engine per core, with monotonic records. Only the exact folded-held generic route (fold tag 3, stage 1) is considered eligible. The raw comparison includes gate and both y/pole/previous/mode/drive tuples. Per-voice commits, threshold changes, and filter/control routing must still happen; equality is not a measured saving.

| order | Core 0 matching folded followers | Core 1 matching folded followers | late worker |
| --- | ---: | ---: | --- |
| #867/#900 | 0 (3,072 nonfolded) | 2,048 / 3,072 on #900 | C1 #900 + 808 |
| #900/#867 | 2,048 / 3,072 on #900 | 0 (3,072 nonfolded) | C1 #867 + 808 |

The zeroes mean **none in that one certified route**, not a claim that no states match under any alternative recurrence. In either #900 cohort, all 2,048 matching followers agree in both envelopes. The lines attributed to #900's folded envelope pass draw about 164 µs of modeled base instruction charge including necessary commits; attribution is not a strict upper bound on all costs. The other lane owns the late C1 job in reverse. This is not a robust way to recover more than 2 ms in both orders. Do not select or revive the previously regressing alias patch based on these matches.

[Forward evidence](operands-result-867-900.json), [reverse evidence](operands-result-900-867.json), [strict cohort scorer](read-operands.py).
