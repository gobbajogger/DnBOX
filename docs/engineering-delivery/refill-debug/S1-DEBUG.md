# Synth One diagnostic bench

Separate questions: (1) did a path run and what did it actually cost, (2) did an optimization preserve notes/audio/state, and (3) did the whole callback meet its refill deadline? Do not use a positive answer to one as proof of another.

## Native job split, first measured point

The [job argument probe](passive-job-arg.patch) layers on the passive span observer. Watch `run_job` at core 1, not overlapping descendant calls on that same replay. Its numeric entry argument distinguishes the 808 job (1) from B (3); map the enum against the source and actual route. Both forward replays were byte-identical to the respective strict DMA, PCM, RAM, route, staged image and virtual NOR baselines.

| Forward #867/#900 at e218 | Core-1 808 job | Core-1 Synth One B job | Generic voice inside Synth One B | Synth One B outside the generic scope |
| --- | ---: | ---: | ---: | ---: |
| Normal planner | 1.314 ms | 3.742 ms | 1.870 ms | 1.872 ms |
| Pilot V3 | 1.234 ms | 3.717 ms | 1.869 ms | 1.848 ms |

[Receipt](job-e218-forward-receipt.json). These two job spans account for virtually all peer service in this final subspan; the 1.85–1.87 ms S1 remainder is not yet labeled as delay, another voice path, control or anything else. The S1 generic line is a subset of the S1 job, not an additive third job. Pilot lowers job service but does not repair the deadline in this replay.

## S1-only scoped debug output

`s1_scope_report.py` joins end-to-end PC marker logs with paired returns and a separately measured core-1 budget. It refuses overlapping scopes, missing returns and overcommitted time, preserves zero-call paths separately from measured savings and reports the **unattributed remainder**. Run `python3 -m unittest -v` for the parser tests (22 total as of this addition). The envelope/control/filters that are inlined inside a voice cannot be timed by this coarse function map; use exact native op-level attribution next instead of claiming them as zero.

Select disjoint symbols on the actual ELF, record `pc` and `span 1` for each and choose an observed per-callback boundary. Verify observer-on against observer-off first. Pass a manifest with `start_tick`, `end_tick`, `peer_service_ticks`, and a `watch` object mapping hex PC addresses to distinct scope names. The first live proof uses general voice, Phaser, and Room tail separately. For whole-job and nested breakdown use separate invariant replays, never sum a parent with its descendants:

```sh
python3 s1_scope_report.py PATH/TO/run.log PATH/TO/scope.json
```

## Fast optimization check

Start with #867, #900 (different generic bandpass shapes) and #657 (low-pass contrast), concentrating on onset, held and release. The [existing production-engine host screen](../s1-combined-20261202/dual-arrangement/whole-bank-cost/README.md) can screen those three programs first with the pinned pack and the exact same control/candidate flags; desktop CPU time is not PI32 time. Keep a separate [PCM/state oracle](../s1-combined-20261202/dual-arrangement/sustained-and-bp-transition/host-run.sh) adapted to the current feature flags, held notes and live edits. For deep inlined scopes, use the [archived passive native op-cost trace design](../s1-combined-20261202/dual-arrangement/pair-657-900/cycle-attribution/README.md) with newly verified ELF/address maps rather than reusing stale PC ranges. Keep phase events admitted before claiming comparable work. “0 calls” means the path did not run, not that it was optimized. A real optimization needs less paired native service with equivalent output/state, and later the independent full-arrangement refill gate in both orders.


## First native S1 scopes in both preset orders

The [scored scope receipts](s1-e218-debug-receipt.json) use [this map](s1-debug-validated.map) bound to the same restored Pro ELF. Both observer runs matched each corresponding raw DMA, PCM, RAM, route, package and virtual NOR baseline byte-for-byte. All matched starts/returns meet disjoint-scope and service-budget checks.

| V3 at e218 | Generic voice scope | Room tail scope | Phaser parameter wrapper |
| --- | ---: | ---: | --- |
| #867/#900 | 1.869 ms / 256 calls | 0.673 ms / 32 calls | 0 calls |
| #900/#867 | 1.902 ms / 256 calls | 0.672 ms / 32 calls | 0 calls |

For forward, these two measured scopes leave **1.175 ms** within the separately measured 3.717 ms Synth One B job still unassigned. The Phaser parameter wrapper being unused **does not rule out Phaser**: the firmware can call `s1u_phaser_fixed` directly. Measure the leaf in a separate disjoint-map replay rather than count both wrapper and leaf. No optimizations or paths are promoted based on these baseline timings.


## Direct Phaser path confirmed: forward Pro

Replacing the parameter-wrapper scope with the [direct leaf map](s1-debug-fixed.map) reproduced all six strict baseline artifacts. The [receipt](s1-e218-fixed-debug-receipt.json) for the same e218 subspan assigns **1.869 ms generic voice (256 calls), 0.548 ms fixed Phaser (256 calls), and 0.673 ms Room tail (32 calls)**, with no overlap. That leaves **0.626 ms** of the separately verified S1 B job still to split. The paired Phaser and Room function scopes recorded **zero modeled XIP stall ticks** in this arm; these measured times are not savings available from simply relocating their code. This is a target debug result, not an optimization claim. Continue the same disjoint accounting on the reverse order or use exclusive native op attribution to separate main oscillator, FM, filter, and control inside the generic function before changing implementation.
