# Two core assignments and reuse of former Bluetooth SRAM

Short (8.5 s) strict Pro diagnostics, using the same combined native
Bluetooth + LLVM lineage as the [fixed SRAM leaf proof](../leaf-a-b.md).
Radio off in every run; no radio-active or production claim.
Firmware/configuration defaults, code protection and playback
qualification gates are unchanged. These are isolated patches and
receipts, not firmware changes to apply by default.

## Route assignment is not enough

Compare a worker doing 808 + Bass A (mask 0x06) against 808 + Bass B
(mask 0x0A). 909 stays on Core 0 and the ordered mix is unchanged. The
test preserves the planner's existing job/owner eligibility and
only selects a fixed legal route for the two-synth path. Both preset
orders were fed the same twelve note-ons on the same recorded tape,
six held roots per lane. Both arms booted with the same loader and
native RAM readback confirmed programmed presets, six held roots and
the expected terminal masks. Within each preset order, absolute DMA
deadlines matched exactly. No guest NOR writes.

| Presets A/B | 808 + A peak | 808 + B peak | Missed refills both | PCM |
|---|---:|---:|---:|---|
| 867/900 | 14.643 ms | 14.778 ms | 351 / 685 | bit-identical |
| 900/867 | 15.042 ms | 14.681 ms | 351 / 685 | differs starting on the first failed DMA bank |

All four: 176 XRUNs and one guard event. The same 351 edge IDs failed
within each pair, not just the same count. On the reversed pair,
the first DMA fingerprint difference is edge 337, the first incomplete
edge in both. The changed delivered audio is not proof of a DSP
arithmetic change: both arms can expose a different partial bank.
Neither fixed placement closes the timing gap. No hard-coded route
adopted. Evidence: [routes.json](routes.json), [A](route-a.patch),
[B](route-b.patch), and [readback scorer](compare-routes.py).

## Actually place audio data in the reclaimed region

Split the former controller SRAM into native Bluetooth data at
0x01C02800–0x01C05800 (actual data ends at 0x01C04D34) and a 4 KiB
audio-only non-executable test region 0x01C05800–0x01C06800.
The resident native allocation is untouched. These linker-owned
bounds do not constitute radio-active DMA qualification.

- [Private 909 prepare buffer](radio-scratch.patch): allocate four
  256-frame float arrays and copy into the original four buses in
  the existing ordered stage. This proves storage and ownership,
  not overlap. It raises the 8.5 s #867/#900 peak 14.800→14.839 ms,
  with the same 351/685 failed IDs and no PCM parity through the
  failures. First bank fingerprint differs at event 337; absolute
  DMA arm moves by 11,763 ticks. Tail RAM readback confirms 3,051
  nonzero bytes in the scratch. No NOR changes. Do not adopt
  copying into a redundant staging buffer solely for capacity.
- [Move the existing buses](radio-buses.patch): instead place the
  actual dry L, dry R, reverb-send and delay-send buses in that
  region, with no copy. The normal linker and ROM checks passed,
  and ordinary .data + .bss fell from 99,552 to 95,456 B at exactly
  the same app bytes (552,532) and unchanged audio-pool capacity.
  Free general-purpose SRAM rises from 288 B to 4,384 B. The actual
  bus addresses are 0x01C05800, 0x01C05C00, 0x01C06000 and 0x01C06400;
  SRAM readback confirms all four are in use. The audio stage initializes
  its bus contents before publishing them. On the exact same tape, PCM
  was bit-identical, peak 14.800→14.810 ms, same 351/685 failed IDs,
  176 XRUN and one guard, with no NOR writes. DMA arm shifted by
  -50,017 ticks (-17.367 µs); do not interpret 10 µs as a measured
  slowdown. See the [raw witness digests](memory-runs.json). Keep this
  diagnostic out of the default until active radio DMA is verified.

Use the same scratch e50ceae sources and patched logger as the
[layout proof](../README.md); apply these variants to that native
XIP control, not on top of each other and not to the unrelated
live default configuration. A release must still show full audio,
same latency, active Bluetooth qualification and 0 independent
DMA misses/XRUN/guard at the 10.809 ms bar.
