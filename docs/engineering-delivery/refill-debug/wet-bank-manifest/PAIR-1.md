# Bank sweep: #303/#649, both orders on Pro and Elite

This first pair keeps six distinct sounding roots per lane, each with live Delay and Room. Both sequenced drum kits hit all 11 tracks and every part's peak meter was nonzero, including BREAK. The independent DMA trace scored 669 halves per run. The pinned stock firmware, preset bank, controller, two BREAK banks and input tape did not change between matched Pro/Elite model builds except the board-specific firmware/loader identity. All four emulator NOR captures remained unchanged.

With staggered note-on input the guard had already affected the callback before both Delay returns were observable. That fixture is not counted as verified unmitigated heavy load. The warm variant holds one input note on each lane at 3.900 s to let the actual wet returns form, then sends the other five per lane together at 4.900 s. This changes the diagnostic input only. It records the first whole wet six-plus-six buffer before the guard modifies the work. The guard may turn on *at the end of that callback*; it stayed enabled as normal throughout.

| Model | Bass A / B | First full buffer, before guard applied | Run peak | Failed DMA halves / 669 | Firmware late |
|---|---|---:|---:|---:|---:|
| Pro | #303 / #649 | 13.808 ms | 13.808 ms | 310 | 155 |
| Pro | #649 / #303 | 12.643 ms | 13.047 ms | 310 | 155 |
| Elite | #303 / #649 | 13.813 ms | 13.813 ms | 310 | 155 |
| Elite | #649 / #303 | 12.649 ms | 13.052 ms | 310 | 155 |

Physical edge 362 gets only 2,048 of 4,096 bytes in each run. The linked first miss is musical frame 184832, callback 361. Measured Pro S1 roots, arp and wet returns at both callback boundaries match after swapping lane labels. The 1.165 ms order gap is not explained by one order having fewer S1 voices or missing effect activation. It does not prove hidden per-core state or a release pass. This is the first two catalog presets tested via the new manifest, not the whole bank.

## Project generation and fixture checks

The authoring helper uses production project selection, edit queue and project serialization. For stress only, it turns off factory mono if needed, turns on Delay/Room where disabled, and gives an inactive mix a nonzero target. Editor readback after immutable save/reload is mandatory. In the separate authored path it skips overwriting factory controls and verifies complete arp/steps plus mono/FX on reload. The #002/#900 authored mode regenerates the old fixture byte for byte; for #303/#649 the stress fixtures also regenerate byte for byte after adding the independent authored mode. No authored real-time result here.

Use the pinned bank loader and native build profile documented in the adjacent mode-specific replay notebooks. Compile `pair-project.c` with the firmware host generator using `X0X_S1C=1`, `X0X_SYNTHONE_PATCH=1` and the validated 906-split flags (see old whole-bank fixture build). Set `DNBOX_FIXTURE_STRESS_POLYWET=1` or `DNBOX_FIXTURE_PRESERVE_FACTORY=1`, `DNBOX_FIXTURE_PRESET_B` and the first lane argument. Keep each GUI/host project output fresh. Verify the guest's actual sounding load using the native layout from the linked firmware. A completed slow row is an observed failure, not a pass. The strict release target remains 10.809 ms, zero dropouts, zero guard, zero firmware overruns, and zero independently failed DMA halves.
