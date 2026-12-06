# Verified SRAM execution repair on the combined candidate

The [SRAM baseline workflow](BASELINE-QUALIFICATION.md) exposed a merge defect: the linked build had 75 relative calls or branches leaving their valid copied-code region. One caused the initial preset check to jump into delay memory. Correcting that one site exposed another on boot, confirming a whole-build issue rather than a Bluetooth configuration choice.

The repair uses explicit absolute entries for flash-only helpers and preserves the exact expressions of small helpers that now stay inline. It changes no guard, controller payload, audio buffer cadence, phase math, tail length, or lease ownership. Both instruction decoders agree on **6,915** relative transfers in the repaired ELF; **zero** leave their execution regions.

| Verification, current combined Pro dual #827 | Result |
| --- | --- |
| App startup | USB ready at 840 ms, no reset |
| Live execution | 1,612 observed entries at SRAM `0x01C0EC00` |
| Execution alias | `0xFFC07E80`, controller boundary checked |
| DMA epoch and fault history | One uninterrupted arm; zero retained crashes |
| Latest refill screen | Peak **14.719 ms**, 350 independent failed refills / 1,074 total, 175 firmware XRUNs, guard 1 |
| Release comparison | Fails **10.809 ms** and zero-dropout requirements. Not a recreated historical 12.887 ms run. |

Pro diagnostic image leaves **840 B** app flash (184 B below the 1,024 B release reserve) and unchanged ordinary SRAM/pool sizing. The optional delay-ring code lease is released by the end of the full arrangement; the permanent SRAM renderer stays active. Do not use this result as permission to reclaim live delay state or expand an executable guard. The source repair is in the draft branch, not a device write or release.

The first actual SRAM witness is [here](full-sram-827-score.json). Score only after generating the [admission receipt](full-sram-827-admission.json); `score_sram_baseline.py` needs the existing independent `dma_score.py` on `PYTHONPATH` (from the [fixture](../synth-one-realtime-handoff/fixture/)). The modern repaired SRAM pair with only the newest oscillator leaf toggled also finished. That experiment does not reset the historical baseline. A like-for-like recreation of the older workload and both-model qualification remain open.

## Same-current-build SRAM control

Both arms pass the SRAM gate, with one uninterrupted arm and no crash. The control observed **1,551** generic entries in SRAM, the combined build **1,612**. Output uses the identical staged MIDI and transport tape. Peak **15.775→14.719 ms**, independent failed refills **352→350** of 1,074, XRUN **176→175**, guard **1→1**. The candidate adds no new numbered physical failures and removes two; DMA arms differ by 52,799 modeled ticks (18.33 µs), so this is not proof of exact event-application pairing. First differing PCM half 727 is after the control's first failed refill (725); no pre-miss PCM difference was captured in this pair. This is now evidence for the new oscillator improvement **with actual SRAM execution**, still not zero-dropout playback.

[Matched current SRAM control score](full-sram-827-control-score.json).
