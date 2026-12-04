# Rebuilt strict runner: unlike-preset load checks

The rebuilt Pro stock emulator series uses the precise firmware, legacy controller, 906-preset pack, saved project, and instrumented strict runner SHA-256 `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. Keep it separate from the earlier stock runners and the opcode scope build. The profile qualifies only callbacks with six distinct held roots, real wet activity for both lanes **before guard**, scheduled hits across both drum kits, and audible BREAK data. A qualifying stress input can still fail playback.

| Pro pair | First fully wet, both engines | Peak | Missed physical refills | Guard later |
| --- | ---: | ---: | ---: | ---: |
| #17/#346 | 12.669 ms | 12.669 ms | 187 / 670 | 1 |
| #346/#17 | 12.465 ms | 12.471 ms | 213 / 670 | 1 |

Both lane orders reach the same musical frame 185344 with six sounding held voices on each lane, both wet pairs, no earlier guard at that sampled boundary, and exactly 2,048/4,096 bytes at first missed full-load flip 363. The reverse orientation is faster at that callback but leaves 26 additional failed halves. The 21 and 25 separate failing stretches make these captures useful for a candidate that has a chance of recovering individual deadlines. This is not a release pass or a comparison against earlier runner timings.

[Forward raw-derived score](proof-bank-rebuilt-pro-17-346.json) · [Reversed score](proof-bank-rebuilt-pro-346-17.json).

## #678/#190 remains an incomplete load check

Moving the single warm note from 3900 to 3650 ms, and separately moving a second note to 3650 ms with the remaining four still at 4900 ms, did not change when #678's Delay return first meets the observed wet gate. At frame 185344 the requested notes are present but #678's sampled Delay return is zero. With either input schedule, the next observed boundary at frame 185856 has both lanes wet but guard already applied. The two-note reverse trial applies guard by the earlier boundary too. These are **excluded** from full-load coverage on both orders, not passed or treated as full-load failures.

Further admission work should identify a preset-specific seed or note sequence that actually excites the effects while keeping pre-guard headroom, not just move the same note earlier again. The next unlike pair proceeds independently.

The single-note trial stored 252 and 300 independently missed halves, and the two-note trial 251 and 300 (669 scored in each). Those figures are not used to compare fully wet performance. [Single-note receipts: #678/#190](proof-bank-earlier-warm-pro-678-190.json) and [reverse](proof-bank-earlier-warm-pro-190-678.json). [Two-note receipts: #678/#190](proof-bank-two-warm-pro-678-190.json) and [reverse](proof-bank-two-warm-pro-190-678.json).

## Next pair, #891/#317

Both directions achieved the same observed six-plus-six wet load at frame 185344, before guard. Forward peak **12.686 ms** and 244 missed halves; reverse peak **12.362 ms** and 96 missed halves, with 669 scored each. The initial flip 363 still had 2,048/4,096 bytes in both runs and guard applies later. That is four distinct presets admitted in both lane positions on Pro in this rebuilt stock bank series, not all 906 or qualification.

[Forward score](proof-bank-rebuilt-pro-891-317.json) · [Reverse score](proof-bank-rebuilt-pro-317-891.json).

Production host save/load readback kept the two excluded projects byte-for-byte exact. Their Delay Time is **0.667 seconds on #678** and **0.556 seconds on #190** in both placements, with mix 0.3275 and 0.5000, respectively. The longest warm-up tried still only gives 1.25 seconds before the dense chord, shorter than #678's second delay tap (about 1.333 seconds). That makes an immature tap plausible, but the next host render must measure real return onset: the first tap and excitation can matter, too. [Readback log](delay-time-receipt.txt).

## #722/#330: saturated in both positions

On the same stock rebuilt Pro series, both directions verified full wet before guard at frame 185344. The matched first full callback took **12.961 ms** in both orientations; peaks were **13.401 and 13.410 ms**. Each failed the same 309 consecutive physical flips (363 through 671, of 669 scored), with 155 firmware late callbacks and guard active later. Equal miss counts here do not establish equal spare capacity or a playback pass.

[Forward score](proof-bank-rebuilt-pro-722-330.json) · [Reverse score](proof-bank-rebuilt-pro-330-722.json).

## Host Delay onset calibration for the excluded pair

An isolated host probe used the normal save/reload path and the same byte-identical projects, read the same stereo delay and room state that the native observer reads, and asserted the actual one or two held voices per lane before observing the return. The no-note control remained zero in both placements. In 256-sample blocks, #678 first showed right Delay at frame 29,440 (0.668 s) and left Delay at frame 58,880 (1.335 s), with either one or two seed notes (48 and 52, velocity 88). #190 returned earlier. At 1.25 s, #678 only showed right Delay in this isolated host case; the two-note case showed both Delay channels and one Room channel around 1.35 s. These findings justify one new strict capture with two notes at 3650 ms and the remaining four at 5150 ms, with no changes to the saved effect settings or admission gate. The host control is not native wet timing qualification.

[Host onset log](wet-onset-host-verified.log) · [Host-only state probe](wet-onset-engine-host-only.patch.txt) · [Host fixture](wet-onset-host-fixture.c).

## #111/#810 and the calibrated native retry

The next distinct Pro pair reached actual six-plus-six wet load in both orders at frame 185344. The #111/#810 orientation's first full buffer and peak were 12.899 ms, with 266 independently missed halves of 669. Reversed, the first full buffer was 12.050 ms with 12.201 ms peak and 89 independently missed halves of 669. Guard applied later, so neither qualifies for release. The rebuilt Pro series now has eight distinct presets screened in both positions.

[Forward score](proof-bank-rebuilt-pro-111-810.json) · [Reverse score](proof-bank-rebuilt-pro-810-111.json).

The separate #678/#190 1.5-second warm-up still did not qualify. In the forward arm the native observer saw a small nonzero #678 Delay sample while only two voices were active, but the sampled Delay channels were both zero at the first six-plus-six callback (frame 196096). At the next fully wet callback the guard was already applied. Do not infer that the delay never ran or count this as full-load coverage. Both rejected arms retain the independent record, 231 and 278 failures of 669. A future investigation should measure within-callback wet energy and inspect note onset state before more timing-only warm-up changes.

[Calibrated forward](proof-bank-calibrated-warm-pro-678-190.json) · [Calibrated reverse](proof-bank-calibrated-warm-pro-190-678.json).

## Elite confirms the #891/#317 order effect

Exact stock Elite images were rebuilt and verified independently against the pinned Elite package, ELF, donor controller and sample data. Both Elite orders used the same project/tape and same rebuilt emulator as the Pro results above. Both actually reached full wet before guard at frame 185344 (six voices per lane).

| Elite order | First full refill and peak | Independent failed halves |
| --- | ---: | ---: |
| #891/#317 | 12.700 ms | 245 / 669 |
| #317/#891 | 12.382 ms | 94 / 669 |

In both orders the first full-load flip still had 2,048/4,096 bytes and guard applied later. The forward order has substantially more misses on both models (Pro 244 vs 96, Elite 245 vs 94). This confirms the order effect for this pair, not all presets and not a release pass.

[Elite forward score](proof-bank-rebuilt-elite-891-317.json) · [Elite reverse score](proof-bank-rebuilt-elite-317-891.json).

## First-buffer timing on Pro: same route, different worker time

Passive mailbox captures of the two Pro orders match **412 captured PCM halves each**, 409/410 exact raw DMA edges and 783/803 exact callback records against their own unclipped references. Both first fully wet callbacks (362, frame 185344) split the same two 256-frame spans and use route mask 10. Core 0 finishes Bass A and the peer finishes 808 and Bass B. No route switch explains the order differences in this callback.

With #317 on Bass B (forward), the peer's Bass B publication is later than when #891 is on Bass B (reverse). Its parent slice anchor is 219.321 µs later in the first span and 321.914 µs later in the second, relative to callback start; roughly 219 µs of the second difference carries in from that span's later start. Core 0's Bass A publication moves **later** on the reverse first span by 234.713 µs, but still precedes the peer publication. The first peer 808 publication anchor differs by only about 9 µs. Peer slice anchors locate ordering, not exact execution timestamps. The exact first callback return is 1,081.488 µs late forward and 757.510 µs late reverse.

This localizes this callback's order effect to the peer-side Bass render and the resulting handoff, rather than a route switch or a comparable delay in initial drum work. It does not prove the cause of all later misses. [Bounded stage receipt](bank-order-stage-891-317.jsonl) · [Stage scorer](score-bank-order-stage.py).

### Instruction attribution: cost follows the preset

A bounded instruction observer reproduced all six artifacts and every callback row of each same-duration mailbox capture. In the first fully wet Pro callback, the generic voice body has exactly the same instruction count and modeled charge for a given preset on either core:

| Preset | Voice-body instructions in either position | Voice-body service |
| --- | ---: | ---: |
| #891 | 842,055 | 3.282198 ms |
| #317 | 907,454 | 3.685849 ms |

The 65,399 extra instructions and 403.652 µs of generic voice service **follow #317**, not Bass B. A separate 67.703 µs shape helper charge also follows #317. The higher-cost preset on the 808-sharing peer leaves core 0 waiting 1.482 ms rather than 0.832 ms. These are modeled per-core service charges, which overlap. The measured full callback differs by 0.324 ms, not by the sum of those figures. This supports targeting the common voice path or balancing the peer's work without changing the preset or weakening the deadline. It does not prove native-hardware behavior or explain every late buffer after guard.

[Function-mapped opcode receipt](bank-order-op-891-317.jsonl) · [Scope scorer](score-bank-order-op.py) · [Scope launcher](launch-bank-order-op.sh).

### Why the planner did not switch routes

A read-only observer reported the five firmware job cost estimates and prior route immediately before each plan selection. Its six artifacts and callback/mailbox records matched both same-length baselines exactly. Replaying the firmware's ordered-mix cost calculation for the four eligible route masks yields **mask 10 as the lowest estimated cost in both spans and both orders**, whether BREAK is included or treated as idle. For example, in the forward first span the stored costs for Bass A/B are 57,483 / 54,967 ticks per 256 frames; the model ranks mask 10 at 101,009 versus mask 6 at 109,061 with BREAK included. Even after the forward presets' estimates reverse in the second span, mask 10 remains at 139,020 versus 144,383. The stickiness threshold does not explain this particular route choice: the current route wins the model before the threshold is applied.

These are planner inputs, not measured alternate-route results. They do not prove another mapping would improve playback. The next optimization should measure the expensive generic voice work common to placements or test an alternate model under identical sound and history. Do not simply relax routing hysteresis or the playback gate.

[Exact cost readback](bank-plan-readback-891-317.jsonl) · [Replay scorer](score-bank-plan-readback.py) · [Ordered cost model](bank_plan_readback.py).

Elite also verified #111/#810 both Bass placements at the same actual load as Pro. First callbacks 12.909 and 12.070 ms; independent misses 269 and 103 of 669, guard later. [Elite forward](proof-bank-rebuilt-elite-111-810.json) · [Elite reverse](proof-bank-rebuilt-elite-810-111.json).

### Which voice work makes #317 expensive

A line-table rebuild preserved the exact 4,088-byte `voice_run_generic` machine body and its relocation range. The only four changed bytes of app text are outside the body, in `remote_dnr3_call`. Applying the linked line table to the original, same-image, matched opcode trace assigns **225.625 µs for #891 versus 677.261 µs for #317** to instructions attributed to the waveform/phase-edge section (s1c.c lines 389–448). The same voice-body trace has **214.505 µs more** for #317 on instructions without an attributable source line, and offsets from other paths; these categories are not an extra amount to add to the measured voice-body difference. They locate a high-value target, not a predicted performance saving.

The next narrow candidate should preserve the existing phase and BLEP behavior while avoiding repeated generic edge dispatch for unchanged waveform settings. It needs a control on nonadmitting presets: the previous fusion gained time on one pair but added misses on another. [Source line receipt](bank-preset-lines-891-317.json) · [Exact-body mapper](score-bank-preset-lines.py).
