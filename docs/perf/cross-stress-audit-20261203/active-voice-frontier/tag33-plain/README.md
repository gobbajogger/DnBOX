# Exact quiet tagged square/pulse oscillator: promising, not selected

Pinned Pro passive register traces reproduce complete original raw
PCM/DMA/RAM/virtual NOR. Dense and thinner #656/#627 see tags (7,5) on C0,
(3,3) on C1, 3,072 both-active per core. C1 executes 94 + 192 original cold
shape calls of 6,144 combined oscillator samples, leaving about 95.3%
quiet stock admissions. Independently pinned e361 reverse #460/#655 is
(2,4), BLE off, balance fully on osc2 on C0; (7,5) with both levels nonzero
and BLE active on C1. It does not expose the (3,3) case. This corrects
scope versus older neutral/balance observations run on #627/#656 at
a corresponding clock window; do not equate those different replays.

The diagnostic bypasses floating phase conversion only when encoded k1
BLE is exact, positive finite fraction ≤1 and the **original** quiet guard
is proved equivalent to two integer window comparisons. At cold edges,
larger steps, and any unsupported morph it uses original oscillator code
and never omits advancement. Fixed integer thresholds map the original
rounded float phase comparison, not exact mathematical phase bins.
Host red deliberately offset the half boundary and failed. The directed
standalone comparator passed 5,164,352 cases each with both contraction
options; integrated audio/state matched 906 factory and 14 directed
tests, with 1,676,024 factory and 104,871 directed admissions. Native
firmware had no permissive flags change, no cut in delay or reserves.

| Pro short fixture | Untouched packed: peak µs / XRUN / failed DMA | Chicago placement only | Placement + quiet-shape patch |
| --- | --- | --- | --- |
| Dense #656/#627 | 15077 / 176 / 352 | 15132 / 176 / 352 | 14073 / 171 / 340 |
| Hard unlike #867/#900 | 12856 / 154 / 307 | 12845 / 154 / 309 | 12367 / 83 / 167 |
| Clean #827+Chicago | 10138 / 0 / 0 | 10119 / 0 / 0 | 10234 / 0 / 0 |

Both hard workloads retain one guard, clean zero. Dense recovers 12 and
introduces no newly failed independent edges. Hard recovers 162 vs the
placement-only control but introduces **20 newly failed edges**. The
placement-only clean output matches the candidate PCM exactly across
the full short run; in both failing rows the PCM first differs after the
first failed independent edge, not proof of hard-case parity. The ordinal
in the receipt is raw PCM file position, separately tracked from DMA edge ID.
Inputs, project storage hashes, relative edge cadence and sent log counts
match across compared pairs. Each virtual NOR matches its own exact seed.
Absolute first scheduled-edge time and code/memory addresses are different.

The unmodified placement failed link with the shortcut; the same relocated
Chicago helper layout as the placement-only control restores fit, 792 free
app XIP and unchanged 688 gateway pool margin. This permits useful
comparison but does **not** isolate the roughly 1 ms dense wall-time delta
to mathematical savings: native instruction flow, static placement and
overlap also changed. Keep off defaults. Next recheck using one compiled
image with a reversible emulator-only gate before widening, compare earliest
new failed hard-case edges under phase offsets, and run long/ARP/transition
and Elite only if the diagnostic remains credible. No publication.
