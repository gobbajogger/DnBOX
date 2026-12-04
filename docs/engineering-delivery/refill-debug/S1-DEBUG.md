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


## Instruction-level split inside the generic voice scope

On the original Pro V3 #867/#900 e218 final subspan, the same ELF and fixtures reproduced **all six strict artifacts** with the instruction observer on and off, matching the previous witnessed replay too. Both runs stayed at peak **13.287 ms**, **350 independently failed refills**, **175 firmware XRUNs** and guard **1**. That is observer parity, not a fix. The 256 paired core-1 voice entries and returns consumed **1.869090 ms**. The passive observer recorded 5,343,648 modeled base instruction ticks and 45,600 separate XIP ticks; summed base ticks exceeded measured post-XIP scope service by 6,270 ticks (**2.177 µs, 0.12%**), retained explicitly as a signed accounting residual. The receipt rejects a discrepancy above 0.2%.

| Inside generic voice, forward | Modeled base instruction cost |
| --- | ---: |
| Main oscillator pair, including its confirmed shape helper | 656.167 µs |
| FM | 227.733 µs |
| Per-sample filter, coefficient setup and attributable helpers | 178.311 µs |
| Voice control | 158.400 µs |
| Envelopes | 139.200 µs |
| Noise | 102.933 µs |
| Shared LFO helpers | 79.067 µs |
| Sub oscillator | 78.544 µs |
| Amplitude scaling | 22.400 µs |
| Other shared trig/exp helpers | 13.700 µs |
| Unassigned inline instructions | 198.978 µs |

The main oscillator pair is the largest assigned work **within this one voice scope**, not an estimate of what can be saved. Room and Phaser are separately measured parent-job siblings, not part of the table. Timing pressure remains larger than any one of these categories. Compare a real change against matched note admissions in both preset orders before promoting it. No firmware changes were made.

### Reproduce the scoped instruction receipt

1. Follow [REPLAY-RECOVERY.md](REPLAY-RECOVERY.md) for the public strict runner, then layer [passive-current.patch](passive-current.patch), [passive-span.patch](passive-span.patch), [passive-job-arg.patch](passive-job-arg.patch) and [passive-op-scope.patch](passive-op-scope.patch). Use strict costed mode, no JIT or TPROF; the replay used the forward V3 selector 24 and released this emulator observer as binary SHA-256 `0613259ac3a747ad94432ffdc4bdc8cb6194d8a149a4cc792561bbe456807b92`. Run without a timing map first, then with `DNBOX_TIMING_MAP` set to [op-forward.map](op-forward.map). `opcost` requires exactly one core-1 scope and one time window. It logs cost only while that function's matching return/SP frame is open, including its descendants, then emits one summary. Six instruction-receipt unit tests, 28 offline bench tests in total, and ten independent DMA emulator unit tests passed.
2. Run the receipt scorer using the two run directories and the original ELF:
   `python3 op_scope_receipt.py BASE OBS ELF 29725393583 29740186269 02006d3a 256`.
3. For source line attribution, use the same firmware flags with only `-gline-tables-only` appended to the `s1c` unit in the diagnostic settings, profile `lane-op-source-map`. The debug ELF is never replayed. The final code sizes and VMAs matched and only four `.text` bytes in unrelated DNR3 code differed. `classify_op_scope.py` checks every observed PC's instruction bytes (up to six bytes) against the actual replay ELF before consulting debug lines, and refuses a mismatch. It combines conservative reviewed disassembly ranges with verified inline stacks. Untyped instructions remain unassigned. Run:
   `python3 classify_op_scope.py forward-op-receipt.json op-scope-map.json ORIGINAL_ELF_DIR DEBUG_ELF_DIR`.

[Forward receipt](forward-op-receipt.json) · [Forward classifications](forward-op-classification.json)


### Reversed presets: same target, different costs

[Reverse receipt](reverse-op-receipt.json) · [Reverse classifications](reverse-op-classification.json) · [Reverse timing map](op-reverse.map)

Replaying #900/#867 on the same Pro candidate reproduced all six strict artifacts against its own unobserved control, again matching the earlier strict baseline. The scoped core-1 job now renders a different preset. Both orders have 256 paired entries; two reverse calls begin and return at the same sampled global tick despite positive measured core-1 service, which is valid because global time is sampled at emulator slice boundaries. Elapsed global ticks are not a substitute for measured per-core service.

| Generic voice in worker's final subspan | #867/#900 | #900/#867 |
| --- | ---: | ---: |
| Total modeled core-1 scope service | 1.869 ms | 1.902 ms |
| Main oscillators | 0.656 ms | 0.450 ms |
| FM | 0.228 ms | 0.228 ms |
| Envelopes | 0.139 ms | 0.256 ms |
| Sub oscillator | 0.079 ms | 0.131 ms |
| Unassigned inline work | 0.199 ms | 0.275 ms |

Oscillators are the largest assigned cost in both observed jobs, but the cheaper oscillator case still took longer overall. Its envelope and sub oscillator cost more, and it has additional unassigned inline work. This identifies load composition; it does not explain away the remaining lane/scheduling asymmetry, prove which optimization wins, or reduce the refill count. Reverse peak was 13.344 ms, with 350 failed refills, 175 XRUNs, and guard 1. Reverse instruction accounting differs from post-XIP scope service by -5,110 ticks (1.774 µs, 0.093%). Both order comparisons count actual charged instructions, not wall time at the developer's workstation.


## What actually costs time inside Room and Phaser

Matched forward Pro V3 #867/#900 at the same e218 window, using separate nonoverlapping leaf probes. Both reproduced the same six strict artifacts and previous witness; no firmware change. The original Room/Phaser function timings remain **0.673/0.548 ms**. Instruction costs below use the emulator's base timing model; they characterize existing work, not measured savings.

| Scope | Largest assigned parts of its time |
| --- | --- |
| **Room tail** | Stereo compressor helper bodies **0.192 ms** (768 calls: 192 refresh, 576 advance); widening **0.100 ms** (256 calls); staged input clamp/write **0.054 ms**; input high-pass and compressor dispatch **0.053 ms**; fixed-tap read/decode **0.048 ms**. Log/exp belongs to shared helpers unless attributed by its caller. |
| **Phaser** | Sine kernel **0.156 ms** (2,560 calls: 512 quadrature LFO + 2,048 guarded coefficient); all-pass recurrence, feedback and history **0.111 ms**; reduced coefficient setup excluding called sine **0.084 ms**; LFO-to-stage setup **0.034 ms**. |

The Room network advances at half rate, with four integer taps and **linear output** interpolation. There is no cubic tap interpolation to remove on this path. The BFP block peak scan was only **4.2 µs** (32 visits); changing the storage format or mantissa path to remove that scan is not a high-value first step. Room shows compressor and widening as larger targets. The Phaser path already uses the guarded reduced branch; the left and right coefficient streams are different and the state is independent. A sine shortcut cannot remove the remaining recurrence.

For the oscillators, the forward scope had **0.184 ms** of retired instructions whose verified debug inline stack included `intedge_quiet`; none had that inline tag on the reverse scope. That is a candidate for reducing existing work under forward conditions, not the cost of the whole pair or a broadly available saving. The observed two-order total main-pair cost (0.656/0.450 ms) stays first in the optimization queue.

Room and Phaser use the same 256-frame logical window and the same base instruction hooks as the voice receipt. Each effect observer matched the six artifacts. Their instruction-vs-service residuals were −2,366 and −1,825 ticks (under 0.13%). The classifier validated all 780/224 observed PCs against the original runtime instruction bytes before use of line metadata. The comparison-only debug build used `-gline-tables-only` in `s1c` and `s1u`; it was not run.

[Room map](op-room.map) · [Room group map](op-room-groups.json) · [Room receipt](room-op-receipt.json) · [Room cost bins](room-op-classification.json)  
[Phaser map](op-phaser.map) · [Phaser group map](op-phaser-groups.json) · [Phaser receipt](phaser-op-receipt.json) · [Phaser cost bins](phaser-op-classification.json)

[Read the prior A/B audit and new K1 fold screen](S1-PRIOR-AB.md) before repeating an optimization. [Waveform admission receipts](S1-WAVEFORM-ADMISSION.md) separate the historical packed-tag shape from the current heavy unlike case.
