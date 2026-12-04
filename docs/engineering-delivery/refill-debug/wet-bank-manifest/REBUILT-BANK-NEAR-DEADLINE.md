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
