# Pro authored #35/#38: retrigger stress and steady-playback diagnosis

Both observations use the same Pro firmware, project and virtual flash as the [authored baseline](pro-35-38-authored-one-minute.md). This is a diagnostic checkpoint, not a firmware improvement or a release pass.

## One-minute retrigger replay

The separate tape retains the original full arrangement, bend, mod and damper exercise and adds four full-chord retrigger clusters. At 12.000, 26.440, 42.000 and 56.540 seconds from emulator boot, 12 USB MIDI note-ons arrive within 5 ms after both six-key chords were released for 40/2500/40/2500 ms, respectively. Total MIDI events: 360 (baseline 256). Both wet ARPs fired, eleven rows triggered in each drum kit, five BREAK loops loaded, and terminal bend/damper matched. Terminal sounding roots were six for A and one for B, not twelve simultaneous DSP voice starts. Replayed audio and inputs differ between the workloads, so do not score this as a firmware before/after.

| Tape | Peak | Active missed refills | Firmware XRUNs | Guard |
|---|---:|---:|---:|---:|
| Original | 12.525 ms | 1,040/5,170 | 523 | 1 |
| Retrigger | 12.516 ms | 1,018/5,170 | 513 | 1 |

Independent trace and stored RAM digests matched. Separately scored 15-second missed-refill bins: 276, 276, 211, 255. Three of the four 50 ms post-cluster windows were clean, but the original third window already had four bad refills. The retrigger replay has three there; the first is edge 3559 at +16.398 ms after an intact preceding bank. That is a useful trigger-window case but not proof that the added MIDI events caused the failure. No virtual NOR operations; no stderr. The onset-tape unit tests passed 2/2. Neither workload passes.

- Runner SHA-256: `4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b`
- Pro ELF: `2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482`
- Retrigger plan: `224eefb3223ca7698245732f4b5a6f015c7343b5de452851ec0540bc05893c2f`
- Retrigger tape: `3f328324add0eafef88786ac8fa90b394a3da234d517bac3ef8e6201a1a0b69d`
- Retrigger report: `9296e9c480da617e81bc8f9152250aa88b04db3bd2abb5bba1990e467d91880a`
- Retrigger DMA trace: `fb2202fb16507f3f65ff11d2d1530613f5c5c4965f6c2f719b91799f1cbc0d67`

## Original tape: steady-playback edge 533 versus 534

The exact instrumented prefixes match the original DMA and USB dispatches through edges 535 and 536. The clean callback (half 501) ran 10.947 ms; the failing successor (half 502) ran 12.020 ms against an ~11.605 ms physical lease and produced 2,048 of 4,096 bytes by deadline. Both use the same worker mask 0x0B (C1 handles 909, 808 and bass B). The largest stage increases are stage 1→2 (+514 µs) and stage 3→4 (+639 µs); final FX submit-to-ACK aggregate changes by only ~4 µs. Stage spans are not isolated DSP costs. This miss is >700 ms from the nearest external MIDI input; internal ARP/sequence events have not been attributed. The clean replay reported disk exhaustion on final virtual-flash save, but resulting bytes, zero in-run virtual NOR writes, subprocess exit, and the scored prefix all checked. Treat it as prefix evidence only.

- Edge 533 profile: `064095646d0ff2640d27d1b7a9ab5e430f0ca31963fe8f5fae924265e616f2bb`
- Edge 534 profile: `2c812a1e9043d39746be9cdba3d6adea50753c03639068f18344bafe6abe6c3f`

Next: collect matched callback instruction-cost attribution without the temporary flash file, then distinguish C1's native 808 tom work from bass B render and handoff before choosing an optimization. Keep the original one-minute tape and unlike-preset workloads as regression controls. No production firmware, guard, effects, polyphony or release changed.
