# Structural 909 sampler reductions on e41a5c4e committed prefill+attack

Apply e41a5c4e's numbered release-shaped patch to pinned e00f689 firmware, followed by the 808 prefix scheduling, 909 scalar sampler, Synth One LFO worker and committed-tiles prefill-attack patches. Build using build.sh relative to source reconstructed under src and diagnostic scripts archived under proof. Compare candidates separately, not stacked. No gate, workload, scheduling or controls changes. Both candidate and control use the same local NOR seed from the prefill-attack build; package overlay replaces the old app bytes, leaving companion/reserved regions. Rebuilt baseline package/ELF exact and local same-seed control reproduces all e41 metrics and native PCM.

* Post-source tail: for proven pure type-0 or bypass positive zero after ADPCM exhaustion, avoid decode/shaper work while advancing every rounded active envelope multiplication and endpoint. Emit zeros through original bus mixer to preserve signed-zero bus handling. Other shapes or unproven fields fall back.
* Bounded forward reader: 1.x stride driven type-0 away from source end, decoder at cursor or next. Previous fractional carry proves whether an extra decode precedes the ordinary decode. Preserve all states, interpolation, shaper and mix. Other cases fall back.

Host at -O0 and -O2 matches 27,592 spans, 3,530,825 frames/four buses/all 7,648 B state (immutable addresses projected), including signed-zero buses, actual drive 0.85, exact 1.01097548x sample increment, aux sends, terminal and shaped fallback. Host tail admits 2,056 ticks; reader admits 1,237,994 incl 17,099 two-decode ticks.

| Uninstrumented strict Pro #607 | Peak | Stale | Late | Completed | Free XIP |
|---|---:|---:|---:|---:|---:|
| reproduced baseline | 16,810 µs | 40 | 41 | 345 | 2,276 B |
| post-source tail | 16,745 µs | 40 | 41 | 345 | 2,004 B |
| bounded reader | 16,942 µs | 42 | 43 | 343 | 1,572 B |

All have 35,656 B raw free pool. Both rejected. Tail admits only 265 native ticks in a separate counter build. Native replays include late or repeated spans and neither candidate's captured PCM matches the baseline; the direct host arithmetic comparisons, not native PCM, establish exact transform equivalence. Passive target RAM witnesses confirm both kits and real authored wet Delay/Room plus six gates for all uninstrumented rows. No release claim.

The separate native bounded-reader counter admitted 103,454 ticks, with 1,139 needing a second decode. The resulting uninstrumented slowdown is therefore not due merely to the path being dead.

## Independent exact IMA transition transplant

The 909-specific boot table packs signed predictor delta and next step index in one 32-bit word, indexed by current step and source nibble; switch only the 909 sample decoder. Original BREAK path is unchanged. The existing integer arithmetic and saturation transition match for every signed predictor, step index, code and packed nibble position: 186,646,528 exact host cases. Also matches whole-kit 27,592 blocks / 3,530,825 four-bus frames and all projected state at -O0/-O2. Native asserts all 5,696 initialized RAM bytes equal the independent packed table, with linked reserve intact (29,960 B raw free pool, 21,768 B after 8,192 B reserve). XIP free 2,388 B, +112 B versus base.

On exact paired e41 Pro modulated wet (#607) native, 16,810→16,766 µs peak, 40→37 stale, 41→38 late, 345→348 completed. Both stock kits and wet state positively witnessed. All three stale spans saved occur before 4.4 s first synth note, under the simple nonzero lag-1024 repeated-PCM categorization. Each row still has 37 post-note stale spans. Native recorded PCM differs with changed deadline cadence; no zero-dropout or release claim.

Matched INIT dry Pro comparison: peak 15,734→15,613 µs, stale 41→40, late 42→41, and complete 348→350. Six voices and both active sequenced kits verified. Native baseline matches e41 dry SHA and counts. Neither workload reaches the target.
