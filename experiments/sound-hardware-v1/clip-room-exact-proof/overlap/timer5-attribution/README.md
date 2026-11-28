# TIMER5 during the mixed Synth One deadline miss

Measured budget attribution only. Full-sine Pro diagnostic at application base e00f689d; same pinned ba83317a strict emulator at 360 MHz, seed, both sequenced kits, six held Synth One B notes. Target maximum 10,809 µs including the agreed margin. Timer-only probes do not enable full firmware debug or add debug USB commands.

| Replay | Worst render time | Timer C handler in that same block | Nested ticks (guard armed) | Audio completion / late parity / stale spans |
|---|---:|---:|---:|---:|
| Original, unchanged | 15,430 µs | not timestamped | not counted per block | 341 / 50 / 49 |
| Whole handler probe | 15,804 µs | 807.417 µs | 158 (158) | 340 / 50 / 49 |
| Additional scan/watch probe | 16,008 µs | 818.333 µs | 160 (160) | 340 / 50 / 49 |

Both probed render peaks were captured together with their timer time at block ordinal 305. The split measured 346.000 µs in input scanning and 369.875 µs in frame watching on that block; the difference from 818.333 µs is 102.458 µs, which includes other C-handler work and measurement overhead. The most timer-heavy block in the split run was ordinal 306 with 824.958 µs of timer C-handler time. Do not use `eng_dbg_wait` to infer idle headroom: it includes work.

The BLE frame watcher was armed even on the unchanged comparator (45,422 TIMER5 ticks, Bluetooth core-0 ready, no frame repairs in this run). All measured nested ticks in both instrumented runs had it armed. Neither real hardware MMIO latency nor assembly entry/exit cost was measured. Results concern the pinned emulator's C-handler timing only. The two instrumentation variants alter executable layout and cycles and their tapes differ from reference; main qualification stays uninstrumented.

The measured C-handler total is about 0.8 ms, versus a 4.6 ms gap in the unchanged mixed replay. Even subtracting all measured handler time from the instrumented worst block would leave ~15 ms. This is a real recurring cost but not a viable primary fix for the missed deadline. Do not remove or relax the scanner, frame repair, register logging, IRQ cadence, Bluetooth limits, or MIDI protections. No behavior change, throughput improvement, Elite claim, or publishing action.

## Reproduce

Build the prior full-sine Pro reference using sine-work/build-variants.sh and copy its ELF/package. On that same prepared source apply build-profile.sh SOURCE 1 or 2 and retain the new ELF/package. Use normal seed, project (B, kit 2), MIDI and replay-kits.sh from the parent diagnostics, then python3 decode-timer.py ELF RUN. Totals are deltas sampled before and after the existing in-audio flag; timestamp math uses the firmware's 24 TIMER4 ticks per µs. Sums can include TIMER5 ticks in audio bookkeeping after the ordinary render end timestamp, and exclude ISR assembly entry and exit. The split timer adds extra reads, so it is for attribution, not throughput qualification.
