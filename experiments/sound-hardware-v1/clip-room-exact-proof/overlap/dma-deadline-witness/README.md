# Synth One: emulator-only DMA deadline diagnostic

This is host instrumentation, not a firmware or timing-model change. Pro fixture: application base e00f689d, full-cycle sine diagnostic from 26e0aa87, Synth One B, default effect controls, paired six-note USB injection, with or without both drum kits. The linked ELF gives abuf at 0x01c14fd8, size 8192. This is not the joined input-release candidate.

## Keep the release emulator pinned

- The unchanged ba83317a replay reproduced 391 completed, 0 parity late and 0 stale spans solo (10,426 us). With both kits, 341 completed, 50 parity late, 49 nonzero stale spans (15,430 us). The published Nightly is unaffected.
- The separately built [upstream source](https://github.com/joakimeriksson/fm1-emu/tree/3e94cf0170479ca49b8d6a2228c84d41cfb4cf0f) reports 401 DMA flips rather than 391 and different PCM on the same fixture; the both-kit render peak is 10,459 us instead of 15,430 us. Its zero missed refills at 360 MHz cannot qualify a release or disprove the pinned misses. The exact ba83317a source was not in the upstream repository history checked. Keep the existing binary and hashes as the gate.

## Observer validation

Apply upstream-observer.patch to that exact upstream revision, then build fm1-live with cargo build --locked --release -p fm1-live. Build an unpatched control from the same revision. The check requires FM1_STRICT and its interpreter RAM bus, and the replay extracts the ELF's exact base. It checks unique byte writes to the newly active bank at the flip, resets coverage on the just-retired bank, and separately reports writes into the bank during its playback period. Startup excludes the first two flips. It does not move the original DMA snapshot or change any guest instructions. A subsequent write may be a finishing gain/mix pass even when all bytes had already been touched, so check both incomplete coverage and live writes.

A/B against the unmodified upstream emulator: all 401 reported flip times, 233,823 PCM frames and the full 1 MiB guest RAM matched exactly for each 360 MHz scene. After priming, both scenes had 399 full refills, no invalid geometry, and no live writes. The sensitivity test at deliberately reduced 260 MHz (not the timing target) produced 79 incomplete refills: 39 empty, 39 with 2048/4096 bytes and one with 3280/4096. 39 completed playback periods included live stores. The 3 standalone unit tests pass, and two fail under a deliberate mutation that reads the retired bank instead of the newly active bank, including the half-written and identical sample cases.

## What the pinned trace changed about the diagnosis

Using the same ba83317a replay with FM1_AUDIO_TRACE and FM1_TPROF=pc.txt,4520,4560, the mixed PCM remained byte-identical and the peak and counters were unchanged. Pinned profiler data is time-weighted sampled PC residency, not self cycles. Conditions include the drum sequence, not just six injected notes. Matching the 391 snapshot rows to the 391 full 512-frame blocks after the 33631-frame prefix shows the first full nonzero repeat at activation about 3944 ms, retiring around 3955 ms. Twelve such repeat banks activate before the first USB note at 4400 ms. This is inferred from the end snapshots, not a direct pinned write-coverage observation. Do not assume external six-note onset caused the first failures.

In the PCM-preserving 4520–4560 ms run, sampled names concentrated in the Synth One voice/part path on core 0 and 909/voice/worker work on core 1. Core 0 also spent time in foreground display/LZ; whole-window samples do not show it delaying the audio deadline. Narrow first-repeat profiling at 3933–3944 changed PCM, and 3921–3932 changed the peak even though PCM matched. Neither is an exact matched causal attribution. Next measured optimization should isolate the pre-USB drum-sequence load as well as the final six-note load; use the same pinned binary and uninstrumented paired replays for release decisions.

## Pinned replays with no Synth One notes

Run the same stock-clock diagnostic with `MIDI=''` and the same `replay-kits.sh` panel start. `build-project.sh` uses rest steps for both bass parts and no BREAK triggers; supply `SYNTH_OWNER=B SYNTH_KIT=2` (both), 0 (909), or 1 (808). The resulting receipts confirm zero USB notes, all six Synth One gates off, and no peer Synth One work.

| Pro scene, no synth notes | Max µs | Completed halves | Late parity / stale spans |
|---|---:|---:|---:|
| 909 and 808 | 12,963 | 366 | 25 / 24 |
| 909 only | 12,452 | 368 | 22 / 22 |
| 808 only | 12,982 | 357 | 33 / 33 |

This rules out the six-voice renderer as the sole cause on this exact diagnostic. It does not identify a defective drum kernel: even the isolated kits share the same master, UI and IRQ paths, and their output/activity differs. Test this drum-only blocker independently of six-voice work. A candidate that reduces the combined peak still needs to pass each workload without EQ, effects, or polyphony concessions.
