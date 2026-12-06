# Exact steady poly glide and root cause of the #627 guard spike

## Opt-in glide probe

Apply `poly-glide-fixed.patch` after the packed oscillator diagnostic and add `-DDNBOX_DIAG_S1_GLIDE_FIXED=1` to the tested units. Old decisions are untouched for moving state, mono transitions, the separate silent path and real automation. In stable poly mode, the gate recomputes both original floating expressions once. It only skips when the smoothed glide and mono-frequency expressions are bitwise fixed points and the original mode/glide decisions would not change. The compact native renderer has no in-render sequencer changing those controls. This does not add a queue, warm-up latency, reduce voice count or cut FX.

The red test fails without the gate because the counter records no real admission. The full bank plus 13 directed patch/modifier trajectories matches PCM, voices, LFO/RNG and owner glide state exactly. The two raw digest modes are `86b8e62ebee78cf703f171216b6c41782e3c81232475fc8890a91cbf683a88af` and `cec19202b0c57a974bed2059eb5a581f9b84ee732ba0a3db39b121b09f7e0e2b`. Separate directed reference and candidate compile tests check 54 spans across #627/#827/#900, 2,304 truly admitted frames, residual mono glide, GLIDE/PORT/A4, held releases, signed zero and 0/1/255/256 frames; exact `a81f38f7fa8c569b0e38a90cab3c92c00b18ac56a39bd4106e4c1d48bd058a58`.

Two exact native ELF hashes:
- Pro `61921be2c821fb728ebcd64c104c507cce47a080ef9bb3066a311c74e2c651d5`, 196 B XIP free.
- Elite `c6d2963c402e1f1044595a7262d22b94827fad9f2f5db91be107ad1f351cfa5d`, 188 B XIP free.
- Both 51,072 B permanent, 84,816 B delay-backed, +688 B pool above reserve, 0 audio queue; 6,984 independent copied-code branches audited per model.

| 8.5 s strict full arrangement | Pro ms / XRUN / failed DMA | Elite ms / XRUN / failed DMA |
|---|---:|---:|
| Dual #827 | 12.850 / 148 / 294 of 669 | 12.839 / 148 / 296 of 669 |
| Dual #900 authored ARP | 13.715 / 164 / 327 of 668 | 13.711 / 164 / 326 of 668 |
| #827 + Chicago | 10.236 / 0 / 0 of 671 | 10.238 / 0 / 0 of 671 |
| #627 + Chicago | 11.133 / 0 / 0 of 671 | 11.124 / 0 / 0 of 671 |

The two Chicago DAC streams match the packed control on each model. #827 + Chicago had no guard; #627 and dual scenes activated the guard. The gains over packed are small (10–54 µs on these rows), and the full gate is still open. No claim of native bit parity after missed callbacks in the dual workloads. Host only for the directed state contents.

## Same-image packed #627 first guard

Without the glide probe, same packaged binary and raw outputs behind both ordinary and passive strict emulator test. The first guard, not the isolated worst block after it, is **11.022 ms Pro / 11.039 ms Elite**, instant 94/95%, average 78.41/78.52%. This is not a rolling-overload failure. The preceding Pro callback is 9.723 ms. The two Pro op observers (whole callback by report tick/rounded µs) both match raw DAC, DMA, RAM and virtual NOR; charge is not elapsed hardware time.

Previous Pro callback (two spans of 256) kept route mask 3 and handed off **72+80 actual upper-voice frames**, verified through the runtime relocated worker entry, real mailbox launch, complete tile publication and ACK. First-guard callback (12+244+256, same mask) hands off **0+0+24**. The kits-to-Chicago publication/ACK spans expand from **123.61/109.30 µs to 699.51/585.93 µs** across the long fragments. This eliminates peer access on the first long fragment and leaves only 24 frames on the second. Chicago scratch aliases the worker area, so intermediate arbitrary workspace values cannot be treated as accepted tiles. The passive filter only counts launches with the relocated native worker pointer and confirmed full ready/ACK.

Pro C0 generic per-window charge rises **807.48 µs**, while C1 generic drops **907.73 µs** and takes **420.53 µs** of the Chicago voice path plus **243.37 µs** of additional 808 tom body. Both drum tom starts are present; the increase comes from rendering the tails, not trigger setup. Moving all jobs is not implied: late peer availability doesn't equal recoverable critical time, especially if Chicago must execute on the owner. See separate bounded causal variant only if verified. No scheduler or guard adjustment is enabled.

## Bounded Chicago counterfactual: reject the move

`chicago-window/window.patch` is bench-only: it touches Chicago B admission, not the kit mask, and applies only to the two known long sub-blocks (starting frames 174,092 and 174,336), on a different diagnostic build. The modes used **one app data byte** (at 0x86c2b) and the same executable, DNR3 linked epoch, and sample/catalog/project inputs. Two normal compiler builds otherwise changed a four-byte DNR3 checksum identifier; `normalize.py` first regenerates the control package byte for byte, then mutates only the test data byte and rebuilds the package with the original DNR3 region.

Both long spans are still route 3. With peer Chicago B off just there, the existing owner path did 244+256 private Chicago frames before Synth One; the normal case used the peer. First-guard callback **11.016 → 11.378 ms** (+362 µs); worst across the replay **11.149 → 11.378 ms**. Identical capture PCM and 0 XRUN/0 failed independent refills out of 671 in both, guard still active. No flash write in either replay. The route admits voice peer work too late, but simply returning Chicago to the owner costs more. Keep the existing handoff, and do not repeat this test as a proposed fix.
