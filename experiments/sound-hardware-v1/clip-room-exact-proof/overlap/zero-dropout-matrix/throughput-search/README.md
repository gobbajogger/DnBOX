# Larger throughput search: exact joined audio

User goal: stock clock, both models, reach zero dropouts with six held Synth One voices plus both sequenced kits, Delay and Room active; meet 10,809 µs maximum. Preserve quality, state, panel, Bluetooth, ARP, flash and RAM reserves. No release/installer or device writes.

## Critical-path evidence

These snapshots used the exact joined Pro worker image, model NOR/controller, wet preset 607, and existing strict runner. Program-counter sampling over 3980–4020, 4500–4540, and 4900–4940 ms reproduced all 233,823 PCM frames and identical completed/stale/late counts; timing shifted by +17/+17/−1 µs. Samples are time-weighted PC residency, not inclusive per-job CPU time or a direct causal breakdown of the longest block.

After note-on, core 0 was concentrated in inlined Synth One part render and voice rendering. Core 1 spent material residency in the 909 renderer, synth voices, and cymbal/bank render. 22.2–30.7% of sampled core 1 time in the loaded windows had PCs within the linked Bluetooth controller image at 0x02087000, 61,552 bytes. That includes idle time and possible IRQ handling; it is not a reclaimable percentage. The actual unchanged mailbox tracked a worst controller poll of 100.625 µs in this run, so no evidence a single poll caused the multi-millisecond deadline shortfall. No Bluetooth or interrupt change.

Simple work redistribution and tiny hot-path optimizations are not expected to close a 7.38 ms peak deficit by themselves. The natural next scope to test is a coarse, dependency-driven render schedule: independent voices and drum work publish in bounded chunks while core 0 mixes exact sample order; avoid waiting for an entire bank/voice section if its next sample range is already available. Keep exact controller event position and per-sample effect state. No new output buffering, no approximation, no claim that a scheduler-only change is sufficient. Background: Letz, Orlarey, and Fober, Work Stealing Scheduler for Automatic Parallelization in Faust (https://lac.linuxaudio.org/2010/papers/17.pdf), distinguishes ready dataflow scheduling from whole-graph barriers; implementation and timing need validation on this target.

## Gate integrity

A passive target-ABI witness independently saw both 808 and 909 engines hit eight events apiece after the sixth synth note during the joined baseline heavy runs, with progressing oscillator/sample and feedback state. It rejects known solo observations. Pinned simple DMA audio tracing kept PCM/RAM/flash identical and saw 391 emitted halves, 50 firmware late events, 49 full repeat banks. The built-in observer rejected no-skip execution and required an unavailable exact map symbol, so no independent write coverage is claimed; an alternate run mode cannot replace the strict gate.


## Joined exact Pro plan sweep

Actual transport positively witnessed, project/controller/seed/emulator pins compared per scene. Each cell is worst half time in µs / stale spans.

| Peer policy / max tile | INIT dry | Authored wet #607 |
| --- | ---: | ---: |
| Existing 808+909 early prefix / 112 | 15,825 / 41 | 18,192 / 40 |
| 909 peer only / 112 | 17,937 / 60 | 19,912 / 56 |
| 808 peer only / 112 | 17,404 / 55 | 19,528 / 51 |
| Existing adaptive picker / 112 | 17,374 / 56 | 19,652 / 52 |
| Existing 808+909 prefix / 48 | 16,311 / 40 | 18,565 / 41 |
| Existing 808+909 prefix / 120 | 15,746 / 41 | 18,184 / 40 |

160 frames refused at compile time because it exceeds the fixed shared worker workspace. The largest tested admissible tile saves just 8 µs wet and 79 µs dry with unchanged stale/late counts. Neither the simpler mappings nor the existing adaptive picker approach the deadline. None selected as a dropout fix.

## Independent bounded trials

- Copying only live worker state passed the full preset corpus and kept exact native dry and authored static-wet output. It saved 36/106 µs on those separate comparator scenes and did not change their 49 stale spans.
- Structural 808 dispatch and routing variants, 909 settled-bus and hot-table placement, active shared master, shared Room, and exact cross-core right reverb all failed to improve native heavy cadence. Right reverb shared no extra pool but required a journal/handshakes and could not recover any of the 37 post-note stale spans.
- These are diagnostics against named matched controls, not a release. Do not add timings or count a faster peak as a dropout pass.
