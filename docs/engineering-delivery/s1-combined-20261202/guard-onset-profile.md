# First-overload attribution

Profile the exact combined Elite image documented in
[combined-closure-envelope.md](combined-closure-envelope.md), on the
607+518 twelve-voice full arrangement at phase 0. The passive guard
observer showed the first activation around 4,519 ms virtual time.
A separate time-weighted PC sample in the pinned emulator from 4,498 to
4,519 ms identified the following active paths. These are shares of
sampled model time on each core, not percentages of the firmware
deadline. The PC profiler changes the host stepping mode, so only the
unaltered runner is used for strict DMA/PCM results.

| Sampled path | Core | Share |
| --- | ---: | ---: |
| Generic Synth One voice update | 0 | 25.60% |
| Its oscillator pair | 0 | 13.39% |
| Synth One render loop | 0 | 7.51% |
| 909 render + snare leaf | 0 | 9.58% |
| Room end-of-span processing | 0 | 5.64% |
| Ordered stage wait | 1 | 12.50% |
| Prepared Synth One dry voice | 1 | 12.26% |
| Room end-of-span processing | 1 | 6.13% |

The critical work is not explained by missing flash or RAM. Generic DSP
on core 0 is substantially hotter than its individual effects. Peer
idle/wait time does not imply the complete 909 job can move there: doing
so put the two kits in front of the peer Synth One. Forcing both kits to
the peer passed copied-code audit but caused 38 Elite firmware xruns
(13,054 µs) on 607+518 and 174 (13,592 µs) on 867+460 over their 8.5 s
phase-0 replays. Also reject the expanded plan that moves the whole 808
the other way: that image reconfigured DMA mid-run even with clean
copied-code audit. A zero counter after that reset is not a pass.

Two generic dry batch implementations and a duplicate fast pulse/saw
kernel overflowed the permanent code region. The available app flash
is not available as permanent executable RAM (only 548 B remain there in
the combined image). Continue with exact generic control/sample-loop
work within that separate budget; choose scheduling changes only after
measuring the dependencies, not by moving whole kits blindly.

In the phase-0 sub-oscillator skip experiment, the first differing DAC
frame was 168,913, around 4,543 ms virtual time based on the DMA arm tick
and sample rate. This comes after the baseline guard activation (4,519 ms)
and before the trial activation (4,646 ms). It is consistent with the
guard changing playback, not evidence that the underlying sub waveform
has been matched across all conditions. A paired guard-off diagnostic
is appropriate only for parity attribution, never release.

## Paired diagnostic and a retained exact optimization

In the two diagnostic-only images locking the guard off, 607+518 (12,
Elite, 8.5 s, phase 0) produced byte-identical DAC traces
(`7b633fdc28cd987223d85bfa43fcd612c790f45bf1dc17d83b95b38f592eeaad`),
zero xruns and zero failed DMA edges. Peak was 11,341 µs without the
sub-oscillator shortcut and 11,289 µs with it. This confirms equality for
that isolated workload. The diagnostic images and the shortcut are not
the retained implementation; the shortcut needs more protected A/B runs
where earlier guard activation does not obscure parity.

Unrolling the two existing generic oscillator iterations *is* retained:
it executes the same oscillator shapes, phase advancement and multiply
and add order without duplicating an entire kernel. Both models kept
688 bytes above the existing pool reserve and passed the strict
nightly-direct copied-code audit. Free app flash is 2,076/2,084 bytes.

| 24 s, +5 ms | Elite peak before → after | Pro peak before → after | Bad DMA edges / xruns | Guard |
| --- | ---: | ---: | ---: | ---: |
| 607 + 518, 12 voices | 11,327 → 11,233 µs | 11,293 → 11,279 µs | 0 / 0 on both | 1 each |
| 867 + 460, six voices | 11,265 → 11,202 µs | 11,271 → 11,192 µs | 0 / 0 on both | 1 each |

Each DAC capture matches the corresponding combined checkpoint on
the same board, including 2,004 / 2,005 independently checked edges.
The guard remains active and the 10,909 µs target is not met. No
hardware test, nightly publication, or release approval.
