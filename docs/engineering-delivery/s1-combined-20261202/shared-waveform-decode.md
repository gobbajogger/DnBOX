# Share generic Synth One waveform decoding

The generic voice renderer was decoding the two current oscillator shape
controls individually for every live voice. Decode once per engine; repeat
only when the corresponding binary32 smoothing slot changes. The worker
and lower prefill already require those controls to be exact fixed points
before a split. The same decoded values are ready before the worker gets
its state copy. The generic cache aliases gain fields that only the prepared
kernel uses, so no additional permanent or worker-copy RAM is needed.
Oscillator phase increments, band-limiting, branch decisions, mix order,
effects, voice limits and overload policy are unchanged. The control-only
size settings in this profile recover space for the code.

## Evidence at 360 MHz in strict emulator

Same short fixture, published banks/BREAKs, PCM export, and independent
direct DMA scoring as [the combined checkpoint](verification.md). Heavy
607 + 518 plays 12 held voices plus both drum kits, BREAK and mixer FX:

| Board | Peak block, before → after | Failed edges, before → after | Firmware xruns, before → after | Guard after |
| --- | ---: | ---: | ---: | ---: |
| Elite | 11,793 → 11,334 µs | 6 → 0 | 3 → 0 | 1 |
| Pro | 11,843 → 11,331 µs | 4 → 0 | 2 → 0 | 1 |

Each result covers 8.5 seconds and 668 scored DMA edges. The candidate DAC
capture matches across both models. It is not expected to null against the
previous 12-voice capture, which had missing banks. For 607 + 518 at six
voices and phase 0, the first 343,040 Elite frames match the checkpoint bit
for bit and neither build trips the guard. On Elite, 867 + 460 at six
voices and phase 0 drops from 11,432 to 11,282 µs with no failed DMA
refills, but both builds engage the guard and one DAC region differs;
the cause of that difference is not proven. The guard can shorten 808 tails.

- Elite/Pro images link with 220/228 bytes XIP free, respectively, and 688
  bytes above the existing 8 KiB pool reserve on both.
- `run-moving-voice-check.sh`: 869 active generic polyphonic blocks, with
  both wave morphs live-edited, semitone changes and note releases. PCM
  and serialized voice state match exactly, SHA-256
  `4d47f93dd9f58583e4596c22b056d32ee5f2074b0c8ab0d573d8603458b0d478`.
  This host check does not exercise the native worker or prepared mode.
- Control-size changes alone had 3 Elite xruns in the short 12-voice
  replay, peak 11,852 µs. A guard for the provably zero middle region of
  pulse/saw BLEPs passed 10 million exact shape comparisons, but still
  had 2 xruns without the shared decode (11,801 µs).
- Adding the BLEP and phaser changes to the shared decode retained zero
  short Elite xruns but took a higher 11,362 µs peak. Neither was kept.

Development checkpoint only. Longer runs and different phases are not
implied by the short capture. The 10,909 µs target and no-guard condition
remain unmet. No hardware run or nightly publication.
