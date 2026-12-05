# Updated charged-work floor and idle-selected #827

This is performance diagnostics, not release qualification. All observations use the strict 360 MHz emulator and pinned native Elite/Pro combined 808+Room images from [the preceding evidence](../envelope-routing/README.md). No physical device, installer, threshold or release change.

## Peak execution with current 808 + Room

Passively count the *already charged* base instruction costs using the parent cycle-attribution patch. For each board and preset pair, pin the callback from a stage trace of the same native image. Require full raw DAC, independent DMA trace, RAM and NOR byte equality versus the corresponding unobserved tape. The four trials matched. Include only the identified DSP operations in the same whitelist as the original model. This counts actual branch/memory operation base charges; it excludes XIP penalties, IRQ/service, polling/idle and other unmapped work. The concurrent floor is an ideal timing lower bound **for this modeled workload**, not a hardware measurement or a direct test of different firmware.

| Peak case | Elite useful core work, ms | Pro useful core work, ms | Ideal two-core floor, Elite / Pro |
|---|---:|---:|---:|
| #657+#900 held, edge 373 | 10.5033 + 10.9841 | 10.5059 + 10.9841 | 10.7437 / 10.7450 ms |
| #827+#827 held, edge 378 | 10.7985 + 11.6368 | 10.7998 + 11.6368 | 11.2177 / 11.2183 ms |

The latest pair still needs at least **0.8186 core-ms** removed from the modeled useful work, even before counting overhead, to fit within two cores × 10.809 ms on Pro. The unlike pair has only ~64 µs ideal wall-time slack before excluded work. A route-only fix cannot be the general solution for dual #827.

Independent trace checks: quiet 909 rim/clap bodies do no DSP, fourth sample voice is omitted; the kick, snare, three toms and three active samples really render. Fully removing 808's measured dispatch, pan and metering would give **under 233 µs**; existing lane masks already skip inactive voices. Both bounds rule out a hidden idle instrument pass as the prominent hard-scene issue, not all optimization of active instruments.

## Selected-inactive second Synth One is not equivalent to a different engine

Start from the identical dual #827 fixture, same image, send six held roots only to A. Both models still load #827 on both lanes, A has all six roots, B none and zero peak. Both kits exercised 11/11, all five BREAK loops enumerated, Delay and Room on. Both models peak at **10.548 ms**, zero XRUN, zero failed independent refills of 669, equal captured PCM across boards, but **one guard activation** each. This is not a pass. Choosing Chicago for the other lane is a different workload and cannot substitute for this regression.

Exact Pro passive trace shows natural all 889 later spans chose mask 11, rather than existing mask 3 in the Chicago condition. Guard first crossed at 5,242.226 ms, with the rolling average reaching 85.043% (run maximum 85.547%). Controlled variants share the same source, identical app length and differ only in the plan byte and four link-ID bytes. Keep all routing forces diagnostic:

| Forced mask | Peak | XRUN / failed of 669 | Guard | Average callback after 4.5 s |
|---:|---:|---:|---:|---:|
| 3 | 10.730 ms | 0 / 0 | 1 | 9.757 ms |
| 6 | 13.756 ms | 175 / 350 | 1 | 12.625 ms |
| 10 | 12.862 ms | 176 / 351 | 1 | 12.132 ms |
| 11 | 10.558 ms | 0 / 0 | 1 | 9.930 ms |

Mask 3 lowers the average and raises the peak without clearing the guard. Mask 11 preserves zero misses, but still changes 808 tails. Do not ship a fixed route or infer PCM equivalence between differing guard schedules. The engine must continue to process pending notes, releases, wet tails, ARP, and phase even if the meter is currently zero.

Same-image byte-identical passive cost at peak edge 350 and near the first guard, edge 391: idle core spends about **219 µs** in the silent advance body, **195 µs** in the LFO tick helper, and **89 µs** in silent admission/zero-history scans (base model work, not all on the measured critical path). Both observations validate the specific idle path before attempting smaller exact cuts.

An opt-in 16-byte zero scan passed 525,826 exact host checks, including all changed-byte positions and a protected end-of-buffer page. It fits Pro with 148 B XIP and unchanged 688 B pool headroom. Native #827 active/other idle remained 10.549 ms, zero XRUN or failed edge, **guard once**; dual #827 remained 13.391 ms / 175 XRUN / 350 failed edge / guard once. Both DAC streams individually matched their exact unmodified comparisons. The scan is not enabled. Exact LFO2 final-only output during eligible silent advancement is a separate prototype, not a release result.
