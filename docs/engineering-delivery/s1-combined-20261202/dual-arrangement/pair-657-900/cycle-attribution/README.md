# Attribute the charged DSP work in three strict grouped Pro peaks

Use the same grouped firmware ELF
`2e160ca51aa9d1ee5f006d539ee63f5d7ffe0ba1bc23aee16dcb95b1f7758a8b`
and 8.5-second phase-zero fixtures. The passive cost observer charges no
additional guest operations. For each replay, PCM, independent DMA JSONL,
terminal RAM and virtual NOR all match its exact unobserved run.

Apply [cycle-observer.patch](cycle-observer.patch) on top of the existing
grouped-PC observer source (prior runner SHA-256
`651ac3227e3363c555d1f038181702ad7bfa8afca9bfba5667f1a223a9acb4b9`).
Build the strict observer in the existing toolchain. The measured binary is
`55602c57b42254f70ae1db1285dc9bdc337deb82025a06e33b14a87aa73868ba`.
Set `FM1_DNBOX_OP_COST=start:end` and replay normally with the raw DMA
witness. Use `report.py CASE_DIR GROUPED_ELF` with `DNBOX_NM` pointing to
the native nm and ordinary/vetted files in `witness-0-8500` and
`cycle-attrib-0-8500`. The script pins the ELF, each range and row
count and checks all four files before reporting. Then run
`dispatch-floor.py` on the three JSON reports.

| Workload | Half-window (ticks) | Generic C0/C1 | Generic oscillator C0/C1 |
| --- | --- | ---: | ---: |
| #657 + #900 | 14644710480 to 14682223712 | 3.894 / 3.583 ms | 1.779 / 1.658 ms |
| Dual #827 | 14633583372 to 14672500812 | 3.897 / 3.897 ms | 1.785 / 1.785 ms |
| #867 + #900 | 14483883006 to 14520543153 | 3.583 / 3.131 ms | 1.658 / 1.178 ms |

These are the emulator's charged **base operation costs**, converted
from eighth-cycles at the 360 MHz benchmark setting. They are not
physical measurements, no-fallback timing, or separable elapsed stage
durations. Core 1 slices are binned by their global service timestamp.
XIP stalls, hardware/service time, idle, and bulk-skipped countdowns
are not included. Explicit wait instructions are separately named and are
not useful DSP. Parts of a boundary instruction or slice can straddle
the window; this is not a per-instruction time trace.

The named, deliberately incomplete DSP whitelist (no wait, unknown
symbols, or peripheral service) totals 10.532 + 11.041 ms charged work
for #657 + #900 and 10.869 + 11.693 ms for dual #827. If exactly that
same CPU work is merely redistributed, even ideal equal two-core
packing would take 10.786 and 11.281 ms respectively. Dual #827 is
already 0.472 ms over the bar in that idealized calculation, before
overhead; #657 + #900 would have only 0.023 ms for everything excluded.
These are modeled work bounds for unchanged operations, not a claim
that a different exact algorithm cannot improve them. Stop chasing
ordered wait-only rearrangements as the primary fix.

No effect, oscillator, scheduling, clock, guard, hardware or release
change was enabled.
