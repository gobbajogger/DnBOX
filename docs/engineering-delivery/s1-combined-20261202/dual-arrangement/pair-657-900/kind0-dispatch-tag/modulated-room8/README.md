# Eight-frame modulated Room batch on packed Synth One

Diagnostic only. Keep the same DMA deadline, guard, effects, voices,
ARP, memory reserves and output cadence. A dual-Synth-One arrangement
still fails the release gate. Do not enable or publish from this result.

The exact packed dual #827 Pro trace charges 3.385 ms per core to generic
voice code, 0.831 ms per core to `finish_room_span` and 0.566 ms per core
to `phaser_ch`. These are interpreter op costs, not wall-clock savings.
The old span path only batches unmodulated Room. This is a port of the
previously explored Room-LFO tile, shortened to eight samples and now
tested on the packed oscillator image and the #827 × #827 workload.
It captures each frame's original wet factor once, reuses nonoverlapping
audio output planes, and runs the existing high-pass, Room, compressor
and widen recurrences in sample order. No extra output buffering. It
requires fixed wet coefficients; independent shared RNG/HFR and bus FX
configurations are excluded. The original scalar and fixed-span paths
remain available.

The standalone trial exceeds the permanent code region (16 B for the
pointer version). The Delay donor resolves the same fixed relocated
leaf once per sample group, not once per Delay line. It saves 80 B of
both app flash and permanent code on Pro before adding Room. Comparison
uses a donor-only native control so the two changes aren't conflated.
The Room trial costs 240 B of app flash and 252 B of permanent code on
top of that donor. Pro retains 100 B app flash, 688 B above the pool
reserve, the full 158,400-byte mixer-delay ring, and no software queue.
The relocated-code audit checks 6,986 branches. No flash is written in
the virtual device during these replays.

## Pro replay, 8.5 s (phase zero)

All times are peaks in milliseconds. Counts are firmware XRUNs;
independent failed DMA edges are listed separately in the JSON.

| Workload | Original packed | Delay donor only | Delay + tiled Room |
| --- | ---: | ---: | ---: |
| Dual #827 | 12.887 / 152 | 12.911 / 155 | 12.791 / 139 |
| #657 + #900 | 12.984 / 163 | 13.004 / 167 | 12.895 / 153 |
| Dual #900 authored ARP | 13.749 / 164 | 13.802 / 164 | 13.681 / 161 |
| #827 + Chicago | 10.290 / 0 | 10.302 / 0 | 10.164 / 0 |

The donor-only A/B isolates 109–138 µs in these four tapes. The
six-voice #827 + Chicago digital audio is byte-identical across all
three builds; each clean run scored 0/671 independent DMA failures and
no guard. All three dual workloads still activate the guard and drop
audio. No clean native multivoice waveform claim is made from dropped
output. A passive observer on the exact combined Pro image reproduced
all four original captures and counted 317/315 tile flushes on the two
cores around the hard interval, with no one-frame fallback in that
interval.

## Elite cross-check

On the same dual #827 tape, enabling Room batching on the matched
Delay-only build moved Elite from 12.916 ms and 154 XRUNs to
12.765 ms and 138 XRUNs. Independent failed refills fell from
308 to 275 of 669, but the guard still activated. Elite retained 92 B
of app flash and the same RAM and branch-audit figures as Pro.
The clean #827 + Chicago run moved from 10.301 to 10.211 ms with
byte-identical DAC output, zero XRUNs and guard, and 0/671 failed refills.

## Reproduce

Start with the exact packed oscillator build (see sibling
`packed/` evidence). Apply `room8-and-delay-donor.patch`. The one patch
has two independent flags: build a reference with `base-flags.txt` if
needed, then compile the matched donor and candidate with their
corresponding flags using the dual-arrangement `build.sh`. Retain the
stock wet controls and same fixture object data, model-matched
controller and independently scored 512-frame DMA cadence. Compare
independent build hashes and do not restage the old output directory.

`bash host-final.sh <donor-source> <room-source> <906-preset-pack> <new-output>`
checks the 906 factory entries and functionally different directed
live-edit tapes, including overlapping-plane fallback, tails and
length boundaries. Host digests include audio, tested voice/control
state, comp/HP/decimator state, RNG/LFO and the checked Room and Delay arena bytes. Widen sample
history and some Room/Delay recurrence scalars are outside this digest.
957,642 bank frames and 48,642 directed frames actually used this tile;
it is not a zero-admission proof. This is not a claim of full native
FX state parity or 166-row matrix qualification.
