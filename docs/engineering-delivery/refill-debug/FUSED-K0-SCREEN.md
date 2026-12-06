# Fused K0 quiet predicate, emulator diagnostic only

The candidate merges positive-kind-0 admission into the existing band-limited `intedge_quiet` gate and uses the ordinary plain-morph result/phase update. No second per-sample dispatch is added. The folded low 31 bits are the exact archived doubled-Q32 criterion. UBSan checked 52,100,000 comparisons (random and directed), and all 906 host presets plus 13 live-edit fixtures matched PCM, voice state, RNG and LFO byte-for-byte.

The current stock-split versus candidate Pro ELF is `78d78c27…` versus `159e282b…`, on the same runner `14427e2f…`, fixture, valid legacy controller and tape within every row. Flash free remains 1,960 B and raw audio pool 8,880 B. Generic code shrank by 8 B, and downstream addresses moved. All measured arms qualified actual SRAM execution, zero crashes and one DMA epoch.

| Pro pair | Peak before → after | Failed deadlines before → after | New / recovered physical IDs |
| --- | ---: | ---: | ---: |
| #827/#827 | 14.654 → 13.130 ms | 351 → 338 / 669 | 0 / 13 |
| #657/#900 | 14.046 → 12.677 ms | 351 → 343 / 1,074 | 0 / 8 |
| #867/#900 | 12.650 → 12.662 ms | 260 → 270 / 1,074 | 44 / 34 |

No pre-first-miss PCM differences were observed. Physical IDs locate the first changed deadline for tracing; they do not prove equal work once prior failures have propagated. All guards still activated; none qualifies. The 1.369 ms saving on the first unlike pair is a benchmark gain, not a reason to ignore the second unlike pair. The original broad candidate worsened #867/#900 by 51 missed deadlines; the fused version narrows that loss to 10 but does not eliminate it. **Keep disabled.** First newly failed #867/#900 edge remains 739; short passive replay of this exact candidate/control is the next isolation step, not reuse of the old broader candidate's trace.
