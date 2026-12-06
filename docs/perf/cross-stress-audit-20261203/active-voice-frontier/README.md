# Active Synth One voice cost frontier

Retained strict Pro image a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a
(`voice_run_generic` at `0x020070c6`, copied at `0x01c0ef46`). Re-attribution
of three earlier native instructor-cycle captures; not new native firmware
or end-to-end performance. Contiguous PC families group shared jump tails
approximately by stage, but their base instruction counts partition the
function exactly; no assignment of their nested call or cache costs.

| Callback | Core | Generic total | Active oscillator pair PC region | FM phase PC region | Filter/gain region |
| --- | --- | ---: | ---: | ---: | ---: |
| Dense #656/#627 e510 | C0 | 3423 | 1337 | 569 | 331 |
| Dense #656/#627 e510 | C1 | 4059 | 1642 | 569 | 599 |
| Thinner #656/#627 e484 | C0 / C1 | 3424 / 4058 | 1336 / 1641 | 569 / 569 | 331 / 599 |
| Reverse #460/#655 e361 | C0 / C1 | 3121 / 3565 | 1132 / 1336 | 356 / 569 | 320 / 599 |

Numbers are modeled charged microseconds, exclusive to the figure's PC
region. Core costs overlap and cannot be added to claim a wall-time gain.
The executed native FM divide costs 22.4 µs when present, absent on reverse
C0. The remaining executed divisions in this function belong to the
control refresh range (19.6–23.3 µs), not the active waveform pair by itself.
Generic float conversion across the whole function is only 43–72 µs per
core. Taken as upper costs, these rule out reciprocal-only or conversion-only
as a big rescue. Separately checked grouped control/slot work is also
bounded: 512 entries and 3,072 slot checks per core, zero ungrouped returns.
The entire per-voice eligibility range costs 49.067 µs/core gross and includes
an address calculation. Lane-invariant reloads or an active mask alone are
not a 0.3 ms candidate. Exact word/output behavior, codec quality and note
edges are not negotiable.

The next experiment should test whether the actual both-active waveform
pair can dispatch one exact specialist per stable mode (not per preset)
and avoid per-sample tag/shape selection. Existing prepared/quiet paths must
not be counted a second time: measure why the three hard generic traces
reach the gate before implementing. Require stock-equivalent BLEP edges,
phase advancement and original holding/switch state before native tests.
A narrow square/pulse integer-threshold prototype has a small gross ceiling
and is not a replacement for the common path. Re-use unlike/order, dual
active, ARP, released tails, independent DMA and clean audio checks before
claiming improvement. No production defaults or Nightly changes.
