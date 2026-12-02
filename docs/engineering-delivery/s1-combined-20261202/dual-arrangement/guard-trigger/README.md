# What fires the default audio guard in mixed playback?

This uses unmodified firmware guard behavior and direct DMA. The observer
records only virtual memory reads on known ELF symbols, after a watched
RAM write or an independent DMA edge. No guest instrumentation is used.
The emulator is pinned to source d4afcda318d3e66decfc51bf6e24b2272f6bc86b,
using the existing DMA witness, direct-playback and passive observer
patches; widen the observer window from 4300..=4500 to 0..=8500 ms.
Observer-enabled binary SHA-256:
75c5b2c4f69fd0017850723ae7cd2d80ee206309480712a4de068a0a1ad06b36.

First transition for six sounding Synth One #900 plus Chicago, both full
drum kits and BREAKs: **half 407 (406 prior completed)** at ~5.423 seconds.
The transition is not an instantaneous high-load event:

| Model | Trigger block | Instantaneous integer load | Previous rolling | Trigger rolling |
| --- | ---: | ---: | ---: | ---: |
| Elite | 10,436 µs | 89% | 84.78515625% | 85.046875% |
| Pro | 10,369 µs | 89% | 84.796875% | 85.05859375% |

The policy uses pct=floor(block_us*100/11609), then
avg_q8=floor((15*avg_q8+256*pct)/16). Instantaneous trigger requires pct>92;
rolling requires avg_q8>85*256. The script rechecks that exact recurrence
from the actual preceding and triggering values. The reported worst
render and the guard are independent limits; a qualified build must
satisfy both. The guard shortens 808 tails, so zero DMA misses with
guard still engaged is not approval.

The largest 256-frame Pro subspan of the triggering refill had both kits
scheduled on core 1 (mask 0x03). From its published job argument to 909
mix complete was 1.048 ms, to 808 mix complete 2.809 ms, and to the
Synth One A render publication 4.131 ms. A mix complete followed 37 µs
later, then Chicago B render publication about 1.5 µs after it; that
last publication gap is not Chicago's compute time. Scope the next
edit to the A chain, not a speculative transfer to the drum core.

## Diagnostic square/pulse shortening

Prototype tested after the direct observations: when the integer guard
already proved no edge support, a band-limited square-to-pulse morph
has equal adjacent values outside the interval [1/8,1/2), and cannot
round across either threshold. Select those plateaus from the raw
phase and avoid float phase calculation in that special case. For
f>0 within the nontrivial interval, preserve -1 + f * 2. F outside the
admitted positive range uses the preceding calculation. This does
not change width, anti-aliasing, phase advancement, effects or voices.
7,200,000 reference comparisons per O0/O2 include phase-boundary
neighborhoods, high f fallback and low f cases. All 906 rendered audio
and states, plus live-edit corpus, matched baseline on the host. Native
layout gates passed both (476/484 B XIP spare, 50,876 B permanent RAM
code, 688 B pool margin). Timing independently measured below.


The square/pulse experiment did **not** solve throughput. Both boards
had lower max refills (10,781/10,785→10,754/10,751 µs), with zero failed
DMA edges, but engaged the rolling guard 11 refills **earlier**, at
~5.295 s instead of ~5.423. It is not enabled. A lower peak alone
would have selected the wrong variant here.

Observer on/off for the exact existing #900+Chicago firmware was
byte-identical for PCM, independent DMA records, final RAM and virtual
NOR, on both boards. The paired observer test used the identical
reconstructed images. Verification confirmed 14/14 intended loads
and both firmware layouts fit. Current timing sweep, 8.5 s, phase 0:

| Diagnostic case | Trigger block µs E/P | Trigger mode E/P | Peak µs E/P | Firmware overruns E/P | Independent failed edges E/P |
| --- | ---: | --- | ---: | ---: | ---: |
| `intedge/p900-chi` | 10436/10369 | rolling/rolling | 10781/10785 | 0/0 | 0/0 |
| `intedge/p827-chi` | 11297/11294 | instant/instant | 11597/11598 | 0/0 | 0/0 |
| `intedge/pchi-827` | 11268/11275 | instant/instant | 11503/11498 | 0/0 | 0/0 |
| `intedge/p291-chi` | 10805/10822 | instant/instant | 11058/11043 | 0/0 | 0/0 |
| `intedge/p35-38-arp` | 10965/10958 | instant/instant | 12161/12191 | 13/15 | 26/30 |
| `intedge/p900-900-arp` | 11203/11226 | instant/instant | 14382/14387 | 166/166 | 332/332 |
| `pulsefast/p900-chi` | 10290/10291 | rolling/rolling | 10754/10751 | 0/0 | 0/0 |

Do not choose follow-up work by peak alone. The six-voice mixed
#900 target needs lower sustained render cost on the critical Synth
One A chain; #827 in both lane orders and #291 need peak headroom as
well. No thresholds, guard settings, firmware defaults or shipping
artifacts were changed.

## Reproduce

Use the prior small-step-oscillator fixture's exact firmware and flags
for `intedge`. To test the rejected variant, apply
`quiet-square.patch` on top of it in an isolated tree and use the
`pulsefast-flags.txt` flag file. Use the same mixed/arp input
generators described there. In the harness working directory, use
`guard-words.py ELF` to generate both model layouts from their actual
ELFs. Copy the passive observer wrapper scripts there, run
`bash trace-guard.sh MODEL PRESET_CASE traced` or `witness`, check
`bash guard-compare.sh` and independently score both outputs.
`guard-events.py MODEL-guard-words.txt traced/run.log` extracts and
recalculates the first transition. The two native and host tests do
not require a physical board or external device writes.
