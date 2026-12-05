# Pinned Pro Synth One Room continuation availability screen

This script scores **normalized** independent replay captures. It does not
instrument native firmware or extract data from the old log. That log lacks
Room-ready markers and cannot establish overlap. The screen is for the exact
Room+frame-noise Pro ELF SHA in the script, #657 + #900 direct-pair scene.

Replay source: `/tmp/dnperf/witness-mixed-observer.sh packed-room-frame-noise pro p657-900-directpair 8500 0` (existing clean result: `noiselfo-0-8500`).
No stepping override. Old `FM1_DNBOX_STAGE_WORDS` logs expose RAM transitions
but not the necessary PC calls and useful sub-slice core-1 position. Keep
the exact witness and compare DMA, PCM, full NOR and RAM hashes against
observer-disabled replay before setting any parity flags.

## Marker map for the raw extractor

| Marker | Active native PC and extraction |
|---|---|
| Ready, eight-frame or final remainder tile | `0200b8c8`; exact wet coefficient written at `0200b886` to render SP+720+4*j, post-delay L/R written at `0200b88c` and `0200b892` |
| Ready, singleton | `0200b8f4`; L/R at render SP+304/+300 |
| Ready, deferred full span | `0200b932` |
| Tile local end, respectively | `0200b8cc`, `0200b8f8`, `0200b936` |
| Room call args | r0 owner, r1 points to span (render SP+636), r2/r3 input; render SP+0/+4 output, +8 first, +12 count |
| Original synth return | `0200b98c`; join the original active span on the same core by owner/output identity |
| First lane buffer use | `02020162` or `0202016c` in settled mix; otherwise pre-call `0200d2b6`/`0200d2c8` only with proven add_glide input reads. Use the earliest applicable read for the lane. A L/R `01c75200`/`01c75600`, B L/R `01c75a00`/`01c75e00` |
| Core 1 ACK | DONE store at `01c00f98`, use `01c00f9e` **after** post-store csync |
| Core 1 null-poll idle | conditional branch at `01c00f52`; next observed iteration must prove taken, ACK equal and bad/poll/park zero |
| Core 0 publishes next JOB | `0200a0fa`; correlate post-store JOB value |
| Core 0 actual matching mailbox wait | `0200a07c` to success `0200a0c6`, not generic wait cost or failed exits |
| Mailbox offsets from `01c3b300` | JOB +0, POLL +16, PARK +20, DONE +68, BAD +72 (all 4B) |

Core 1 `Soc.periph.cycles` stays constant within a peer slice. Record a
sound elapsed wall-time bracket using peer spent/budget and debt; preserve
brackets rather than claiming shared-clock point timestamps. There is no
credit for unknown input changes, invalid ACKs, or a C1 offset that was not
collected. Capture a full ordered marker inventory for each candidate half.

## Normalized JSON

`test_room_credit.py:capture()` is an executable schema example. Top-level
fields: `elf_sha256`, `hz`, four parity booleans (`dma/pcm/nor/ram`),
`callback_inventory_complete`, and `callbacks`. Each callback provides
`edge/start/end` (8th-cycle tick units), `critical_core`, `markers_complete`,
`span_lengths` (object with exact per-span lengths), ordered `tiles`, and
`peer_windows`. Tile observations `ready/end/return/consumer` must describe
the same tile/lane, and first/count cover all observed critical-lane spans.
The raw extractor owns pairing by owner, output pointer, call path and
per-lane sequence. If pairing or complete visibility is not proven,
`markers_complete` **must** be false. Every event has `edge/kind/pc/core/tick`;
core 1 additionally requires signed `offset:[earliest,latest]` relative to
the reported slice clock. Include an independently bounded
`handoff_upper_ticks` for each tile; nominal instruction or idealized mailbox
time alone is not a bound. One destination timeline is selected per callback;
capacity cannot be double counted.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
python room_credit.py INPUT.json
```

Status 0: each of the worst 21 callbacks passes the conservative 600 µs
availability screen. Status 1: valid input but insufficient demonstrated
capacity. Status 2: unscorable or incomplete. The score is an engineering
probe screen only, not a claim that moving the routine produces that wall
time reduction or that the result passes DMA, sound or full release gates.

## Observer and normalization adapter

`observer.patch` applies to the current costed emulator sources only. It is
generated without writing to them:

```sh
python build_observer_patch.py /path/to/matching/emu > observer.patch
patch --dry-run -d /path/to/matching/emu -p1 < observer.patch
```

Build the observer in a separate emulator checkout/target with enough
space, then keep the firmware ELF and prepared input unchanged:

```sh
source /tmp/dnperf/env
export DNBOX_FM1_LIVE=/absolute/path/to/patched/fm1-live
bash /workspace/scratch/3a7051e761a0/dnbox-room-credit-worker/run_pinned_capture.sh
cd /workspace/scratch/3a7051e761a0/dnbox-room-credit-worker
python normalize_capture.py /tmp/dnperf/room-credit-capture-worker/packed-room-frame-noise-pro-p657-900-directpair/room-capture-0-8500 \
  /tmp/dnperf/packed-room-frame-noise-pro-p657-900-directpair/noiselfo-0-8500 \
  /tmp/dnperf/packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf \
  --handoff-upper-ticks VERIFIED_POSITIVE_INTEGER > normalized.json
python room_credit.py normalized.json
```

The normalizer verifies all four artifacts by SHA-256 (not by trusting log
claim), rejects half gaps, correlates synth entry count with room tiles and
normalizes both ROM and version-pinned SRAM PCs. The actual hot-island
delta at RAM `01c52794` is `ffc07e80`; the patch checks this before converting
runtime SRAM addresses. Synth entry is `0200a240` (SRAM `01c120c0`).
C0 half open/close marks are `0200552e`/`02005870` with counter at
`01c7c0dc`. C1 offsets explicitly retain a full uncertain scheduler slice
rather than treating current emulator shared clock as a cycle timestamp.
A conservative no-credit result is expected if endpoints cannot be resolved.
The adapter needs a separately established handoff cost bound; raw collection
does not manufacture one.

This patch has passed application dry-run and synthetic Python tests, but has
not been compiled or run. A raw capture is likely a few MiB; LTO emulator
relink and replacements for modified crates have an unverified peak and
were not attempted under the 15 MiB cap. The unchanged emulator cannot
produce the additional marker PCs.
