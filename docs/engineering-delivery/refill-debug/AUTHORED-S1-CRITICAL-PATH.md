# Authored S1 and live-transition critical paths

Reproduced on the pinned vendor/legacy Pro build described in [the minute bridge](VENDOR-LEGACY-MINUTE-BRIDGE.md), unchanged source and 360 MHz guest. Bounded 5.9 s runs, exact same-binary observer A/A parity in covered PCM/DMA/RAM and trace state, placed SRAM admission on the selected scopes. The original minute prefixes align through DMA edge 443; the end-of-shot stepping change after that is outside these scopes.

The recovered #35/#38 authored project passed production parsing, native acceptance, and execution checks on both arpeggiators, wet processing and 808/909/BREAKs. Six held input roots do not imply six simultaneously gated notes in authored mode: observed release tails and gate counts are retained as-is. This is a separate scenario from the sustained dual-six-voice gate, and it is not a live Chicago case.

| Selected callback | IRQ entry to ready | Amount above 10.809 ms | Physical DMA | Ready after scheduled edge |
|---|---:|---:|---:|---:|
| Dual authored #35/#38 | 11.829455 ms | 1.020455 ms | e433, 2,048/4,096 bytes | 224.171 µs |
| Stock #867/#900 live transition | 11.852516 ms | 1.043516 ms | e432, 2,048/4,096 bytes | 247.235 µs |
| Stock #900/#867 live transition | 11.925747 ms | 1.116747 ms | e432, 2,048/4,096 bytes | 320.459 µs |

Each following DMA retirement witnesses a changed bank fingerprint and active-bank write. The selected physical failure is separate from the run's guard status. Note 65's release is observed inside the forward selected callback, not merely at MIDI input.

- In authored playback, core 0's Bass A plus BREAK path finishes after worker B in all three groups. Removing only B work cannot advance this callback under the observed ordering.
- In the two stock transition cases, even ideal removal of only B's exposed time is bounded at 0.368/0.409 ms, below their needed reductions. Do not sum parallel job costs.
- Exact C1 one-job captures map 3,800/3,623 PCs with 66 shared active functions, including the generic voice body, Room and Phaser. Counts are charges, not expected savings. The two stock orientations are not a controlled mirror. Held-only results and the [independent Bass mirror](BASS-MIRROR-FIRST-DIVERGENCE.md) answer separate questions.
- The existing emulator observer charges only C1; it cannot establish exclusive C0 costs for the limiting authored path. Next diagnostic: scope a passive C0 job and verify observer A/A on the pinned playback before allocating a renderer candidate to that path.

No firmware change or speed-up is claimed.
