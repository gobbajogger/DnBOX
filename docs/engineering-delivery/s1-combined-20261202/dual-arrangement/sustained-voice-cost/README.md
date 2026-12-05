# Attribute sustained Synth One cost before the 85% guard

Diagnostic only. Exact integer-edge baseline described by the prior
small-step-oscillator and guard-trigger checkpoints. The six wet #900
voices and Chicago are sounding, both kits play, and BREAKs are loaded
and active. Guard behavior, note count, latency and default firmware
remain unchanged.

The native emulator copies matching image RAM for independent profiling
and DMA timing runs. Use `profile-mixed.sh` (removes DMA witness options),
and `FM1_TPROF="$PWD/pro-s1-900.pc,5140,5425"`; run the fixture until 5490
ms to ensure the final shot window doesn't stop the profiler before it
flushes. Decode the actual ELF with the sibling `quiet8/profile-pcs.py`.
Use the witness separately with no TPROF for timing and reported audio
refill results. The stepping window is not a timing-qualification run.

Both boards agree: generic voice body 16.62% and the oscillator-pair
routine 11.16–11.17% of core 0's sampled pre-guard window; Synth One
render function 8.14%, Room finish 7.49%, phaser channel 4.35–4.36%.
The shared sine leaf is around 2.9%; that leaf has other users too.
Shares are per-core sampled time, not independently recoverable wall
budget. The #827 onset sample is a different transient, not the #900
throughput profile. Full symbolic summaries are included.

## Diagnostic trials

- Remove the second floating-point no-edge check inside full PolyBLEP
  on top of the integer-edge path. The exact full correction stays in
  the fallback, so the sound is unchanged including unsupported high
  phase steps; this may sacrifice a performance shortcut at those
  steps, so broader scene qualification is still required.
- Add a direct, constant-width kind-1 correction instead of running
  the generic loop. Same reference functions and interpolation.
- Spell out exact powers of 1.5 and state updates in the phaser channel.
  The native compiler produces the same 332-byte function size as before,
  but instruction bytes within that function differ.
- Guard phaser angles once for four stages rather than four times.
  The narrow certificate uses 44.1 kHz and already rounded w in
  [600,5200], so original reduced-angle interval [1/64,1] covers all
  four angles. Otherwise use the original checks. The host test
  exhaustively compares all 103,940,100 certified binary32 angles
  against the existing branch. It does not claim a new approximation.

All variants passed the existing all-906 host rendered PCM/state
and directed live-edit comparisons. The 500,000 prior edge probes
also passed. These checks do not replace native mixed full-tail parity.

Apply `drop-fp-edge-check.patch` to the exact integer-edge candidate.
Each of the other patches is relative to that first variant and
independently applied. The matching flag file is the full diagnostic
list. Build and stage the same pinned fixture. Use the existing
guard-trigger observers and comparators for evidence.


## Results

Native 8.5 s, phase matched. Peak is µs, first guard is the count of
prior completed refills plus one, and failed edges are independently
scored. Intended mixed scene verified on all 14 native runs.

| Diagnostic | Peak Elite/Pro | First rolling guard Elite/Pro | Independent failed edges Elite/Pro |
| --- | ---: | ---: | ---: |
| intedge | 10786/10789 | 407/407 | 0/0 |
| dropfp | 10719/10719 | 415/415 | 0/0 |
| staticshape | 10753/10757 | 407/407 | 0/0 |
| phaseunroll | 10733/10725 | 415/415 | 0/0 |
| phaseguard | 10721/10713 | 427/427 | 0/0 |
| roominline | 10697/10701 | 424/424 | 0/0 |
| wetjoined | 10754/10660 | 603/427 | 0/0 |

`roominline` uses the exact same high-pass state recurrence in the
Room span without an indirect call. Run its host matrix with the
Room-span and fixed-wet-coefficients flags on **both** reference and
candidate. `wetjoined` combines the guarded phaser and Room high-pass
patches (both built on the no-duplicate-edge variant). Neither
protective conditioning nor the guard setting was adjusted. These
are improvements to benchmark, not a release pass or installer change.
The next high-yield target is the generic per-voice control/FM/filter
cost in the 16.62% core-0 body, not another peak-only shortcut.
