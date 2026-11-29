# Direct DMA playback continuation

This is an opt-in diagnostic of the no-added-latency target, not a release.
It starts at the queued checkpoint `6fdcbeacff518b948d2d224c21ff5b95086f756e`.
Do not compare firmware XRun counters to independent DMA refills or 8-second
screens to 24-second sustained runs. The release target remains zero failed
banks, full tails with the guard inactive, and a peak at or below 10,809 µs on
both stock models. The original 24-second queued Pro run adds 11.605 ms latency.

## Restore the strict runner

`sh restore-witness-source.sh NEW_DIR` fetches the pinned emulator from DnBOX PR
892 and applies the checked-in DMA witness and service observer in that order.
This lab snapshot was not found in the upstream emulator repository's normal
branches. Build with `cargo build --locked --release -p fm1-live -p fm1-emu`
from the restored checkout (used Rust/Cargo 1.100.1). Install the normal ALSA,
udev, X11, XInput, XCursor, XRandR and xkbcommon development packages, or supply
pkg-config entries pointing at the equivalent installed system libraries.
The rebuilt runner identifies as `ba83317aa-dirty, 2026-11-13`, but its binary
SHA is not the original archived one. Calibrate it against a matching package,
ELF, project seed and input tape before accepting results. Here the archived
24-second Pro offset-0 queued **PCM and independent DMA JSONL** were reproduced
byte for byte, and all ten Rust witness tests passed.

- Rebuilt runner SHA-256: `c533ab3b719f8b58b66ee9fb3f165556302af47a9335b9c4241ae507e67acd30`.
- Rebuilt decoder SHA-256: `3efc72f9b16ffaf3431563951e2cb4b5760ddbf9f23b84c86f3e58a52b3b1189`.
- Exact Pro ELF: `597b12b43ce6b596648aa5f3e4a14fa28467cff319bd73a256368ea36c87b72e`.
- Exact Pro PCM: `f8e2221920bfca3c1253e26e9f916b154d369c7fbf1c96da83b487b914548308`.
- Exact Pro DMA trace: `ffad7442448155ab38324bfcd1e0f5cb3e393a87b6346d553cd1db7d3eeeda5d`.

## Build and replay direct

Follow the parent README build and seed recipe. Derive a direct flags file by
removing only `-DDNBOX_DIAG_QUEUED_DMA=1` and
`-DDNBOX_DIAG_QUEUED_PRESSURE=1`. Leave the production load guard enabled,
`--mhz 360`, sample rate and physical 512-frame geometry unchanged.
Use `audit-layout.py --direct` for the no-queue ELF, and
`replay-live-arp.py --dma-witness --offsets 0 --duration-ms 24000`.
The fixture accepts explicit native target and ARP layout files.
Run `replay_clock.py` on each recorded shot as in the parent README.
The replay exits 1 when the render target is missed; check its JSON and the
physical cadence instead of replacing the threshold with the DMA budget.

| Pro/Elite, offset 0 | Shot | Peak callback | Failed DMA refills | Guard events |
|---|---:|---:|---:|---:|
| Pro queued archive calibration | 24 s | 12.614 ms | 0 / 1,994 | 0 |
| Pro direct baseline | 24 s | 12.719 ms | 93 / 1,994 | 1 |
| Pro direct baseline, passive service trace | 8 s | 11.859 ms | 6 / 615 | 1 |
| Elite direct baseline | 8 s | 11.919 ms | 6 / 615 | 1 |
| Elite direct, Chicago MP4 and dynamics `-Os` | 8 s | 11.874 ms | 6 / 615 | 1 |
| Pro direct, Chicago MP4 and dynamics `-Os` | 8 s | 11.815 ms | 4 / 615 | 1 |
| Pro direct, Chicago MP4 and dynamics `-Os` | 24 s | 12.409 ms | 93 / 1,994 | 1 |
| Pro direct, relocation-closed committed Room | 8 s | 11.870 ms | 2 / 615 | 1 |

All rows used the same live ARP project and verified the populated arrangement.
The direct rows activated the guard, so do not claim they preserve full drum
tails for the entire shot. Pro direct has 932 B application flash headroom,
Elite direct 924 B; both miss the 1,024 B engineering reserve. The two
Chicago unit flags raise Pro to 1,812 B, with the same 688 B pool margin.
Committed Room with only a flag is **unsafe on this layout**: the linker
omits a new helper and LTO-renumbered calls from copied code. That arm reset
after start. The repaired prototype used a stable section for the renamed
setter helper, explicit absolute XIP call for its cold setter, and placed the
Room helper in the delay-backed code window. Two decoders checked all 7,042
relative transfers. It still adds 112 B of flash use vs direct and raises peak,
so do not promote it.

The passive trace of the first late Pro refill (edge 448, 6.031 seconds)
identified two large spans with about 0.85 ms of Core 0's 808 prefix before
Synth One starts in each. Core 1 had already mixed both kits 1.08–1.33 ms
before Core 0 entered the Synth One bus-order wait. The global FX/master
hand-offs were about 0.34 ms per long span, so reordering the whole tail would
not by itself account for the 1.9 ms sustained render gap. Timing watch entries
use both each symbol's XIP address and its SRAM alias (offset
`_s1_hot_start - _s1_hot_load` inside the copy range); correlate
`render_sub_jobs`, `d808_body_run`, `s1_part_render`, `eng_stage`,
`core2_fx`, `eng_fx_done` and IRQ entries to independent DMA edges.

### Candidate reproducers and disposition

- `size-settings.json` changes only Chicago MP4/dynamics optimization level.
  Use it instead of the parent's settings for the direct build explicitly.
  Elite also fits with 1,804 B XIP free and a 688 B pool margin.
- `room-closure.patch` is a diagnostic only. Apply it to the starting
  checkout, append `-DDNBOX_DIAG_S1_ROOM_COMMITTED=1`, build direct, and audit
  before booting it. A host leaf A/B covered 450,340 stereo Room ticks and
  1,801,360 committed reads with exact output and recurrence state. The
  native phase-zero result above is mixed, not a timing or flash win.
- `808-peer-prefix.patch` contains a rejected redistribution and a smaller
  follow-up. Under the same long, busy ARP conditions, mode 1
  (`-DDNBOX_DIAG_BUSY_808_PEER_PREFIX=1`) shifts the full three-lane prefix to
  core 1. It verified the scene but regressed to **12.812 ms and 22/615 failed
  banks**, against 11.859 ms and 6/615. Moving 0.85 ms is not the same as
  removing 0.85 ms: the other core has its own drum and Chicago work. Keep
  mode 1 off. Mode 2 leaves only the extra tom with core 1.
  Mode 2 measured 11.860 ms, with 4/615 failed banks and one guard event.
  Neither path is eligible for promotion.
  The host test `808-prefix-exact.c` verifies all four audio buses and the
  complete 808 state over 24,000 spans for contiguous prefixes of 0, 1, 2 and
  3 lanes. It can be compiled with `cc -O2 -ffp-contract=off -Ifirmware/src/dsp
  -Ibuild/gen .../808-prefix-exact.c firmware/src/dsp/drum808.c
  firmware/src/dsp/x0x_param.c -lm -o /tmp/808-prefix-exact`. It proves the
  lane kernel only, not concurrent render ownership or timing.

A second passive run (same direct Pro ELF, same first late callback, exact
DMA/PCM match to the first passive run) paired function entries and returns.
On core 0, the two long Synth One parts took 3.933 and 4.000 ms inclusive.
Their final `finish_room_span` calls took 1.060 and 1.111 ms inclusive.
This helper also performs high-pass, wet/dry mixing, compressor, widening
and output gain, so these aren't all reverb taps. The next large win should
target that full chain plus the roughly 2.9 ms preceding it per long span.
The peer finishes kit mixes near the start of Room, but it can have a Chicago
job next; trace that completion before claiming a safe transfer. Keep all
existing mix order, wet state, controls, original tail handling and ownership.

Combining the committed Room closure with the smaller Chicago objects was
also measured: Pro, direct, 8 s, offset 0, 11.852 ms, 4/615 failed banks,
one guard activation, verified arrangement. XIP free 1,716 B; pool margin
688 B. No improvement over the size-only arm (11.815 ms, same four failed
banks), so keep the size-only settings as the fit experiment and leave
the combined variant unpromoted.

The [guard trace](guard-observation.md) measures the sustained full-tail gap and shows when the normal image begins shedding work.

The [renderer probes](renderer-probes/README.md) record exact Room and oscillator candidates against the normal and full-tail baselines.
