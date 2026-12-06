# Held playback screening: do not enable measured mix scheduling

The short strict Pro study uses six direct held notes per lane, both drum kits and the same archived project per order. Both arms share the same reconstructed loader, erased controller, pinned radio object, toolchain and fixture per comparison. These are opt-in emulator images only. Verified actual protected SRAM at the end of all four runs (36,932 bytes), unchanged virtual NOR, no Delay lease and full 8.5 s witnesses.

| Presets A/B | Peak control → measured mix | Missed refills / 685 | Firmware XRUNs | Guard |
|---|---:|---:|---:|---:|
| #867/#900 | 12.945 → 12.989 ms | 334 → 335 | 167 → 168 | 1 → 1 |
| #900/#867 | 12.808 → 12.837 ms | 327 → 330 | 164 → 165 | 1 → 1 |

The candidate loses the aggregate screen in both placements. It is not retained and there is no justification to run a full-minute release comparison of this variant. The run clock arm moves by −18,819 witness ticks (about −6.53 µs) in each pair. The non-identical impaired PCM cannot distinguish pipeline arithmetic vs different partial banks; use an unimpaired sound control for any later candidate. These results do not prove how much observed timing came from the estimator vs route/layout/phase; no result attributes individual shifted drops. See [scored receipts](held-comparison.json) and [comparator](compare-held.py).

## Minute lane-placement control

The previous 256-event stress tape was not lane-exchange invariant. [Independent regenerated proof](mirror-proof.json) says only the 12 opening note-ons have an identical timestamp/message when channels are exchanged (as a multiset). Other messages are staggered and carry lane-specific values. Swapping only the presets mixes placement with gesture changes and cannot isolate a scheduler effect. That tape remains valid for comparisons of builds holding order and input fixed.

[Mirror tool](mirror-tape.py) changes only the status channel nibbles, keeps all event times, original dispatch order and values, and is reversible. Compare #867/#900 with original tape and #900/#867 with mirrored tape using the *same* engine image so each preset gets the same notes, bends, pedal and wheel history. For the other performance assignment, reverse the tape pairing. Fixed per-lane mixing, scheduler dependencies and arm phase can still differ; record actual route before tying misses to it. Do not compare PCM across different lane pan/mix settings as an engine arithmetic verdict. Neither scenario loosens 10.809 ms, zero independent misses/XRUN/guard or the exact audio requirements.
