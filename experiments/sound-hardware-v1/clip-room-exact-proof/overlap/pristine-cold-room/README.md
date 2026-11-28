# Synth One: exact pristine Room work elimination (two rejected trials)

Both variants keep the existing fixed-tap small Room and Delay implementation; they only skip math with a proven zero Room history. No control removal, change in effect tuning, or allocator change. The pinned application is e00f689d with exact sine table and the lazy split variant, not the joined release-build checkpoint.

## Native Pro decision, pinned strict replay at 360 MHz

| Scene | Control peak µs / stale spans | Batched peak µs / stale spans | Per-tick peak µs / stale spans |
|---|---:|---:|---:|
| 808 only, no synth notes | 12,982 / 33 | **12,514 / 18** | 12,665 / 26 |
| Both kits, no synth notes | 12,963 / 24 | 12,990 / 26 | 13,045 / 28 |
| Both kits + six held Synth One notes | 15,430 / 49 | 15,949 / 49 | 16,351 / 49 |
| Six held notes alone, blank panel | 10,433 / 0 | 10,503 / 0 | 10,647 / 0 |

Neither candidate clears the required combination. Each regresses both-kit timing, with fewer completed blocks compared with the unmodified build. Keep neither, even though 808 alone benefits. The independent no-note scenes exclude the synth voices, not every synth component. The per-tick approach did not avoid the native performance regression, even though it leaves the caller unchanged. Do not infer the reason for the warm slowdown from layout alone.

Batched costs 160 B XIP, per-tick 272 B, no new audio-pool or ordinary RAM usage. Both use one otherwise-unused state slot only under the experiment flag. Neither was promoted to the main candidate or Nightly. No Elite or final release qualification claim.

## What passed

- Native final-state RAM proves both variants took their cold path in no-note scenes and had left it by the end of all held-voice scenes. No-note Room has all 116 exponent slots correctly marked -128; maintain the exact write epochs even on silence.
- On the host, each variant compared 9,807,168 stereo frames across 694 factory programs plus INIT. In 6,064 cold spans the guard stayed on, then it exited on the first actual Room excitation in all 695 programs. Coverage includes odd span boundaries, dense pre-note feedback and delay edits, six note-on, release, wet changes and the extended Pad/Organ tails. Complete engine and arena state matched **except for the new explicitly projected-out marker**. This is equivalence to the compact control build, not an original app match claim.
- Native solo with the panel explicitly empty had 233,823 byte-identical stereo frames and 391/391 completed blocks across all three captures. Mixed and drum-only PCM digests differ because those runs have different timing or drops; do not claim native whole-scene sound equivalence on them.
- The separate batch leaf checks 25,000 varied spans (1,622,508 Room ticks), comparing room cursors, coefficients, exponents, zero outputs and full arena to the ordinary tick routine.

## Reproduction and scope

Use the sibling sine-work/build-variants.sh with table on a clean e00f689d checkout. Preserve the baseline firmware/ELF and a copy of its s1c.c and s1u.c in a reference directory. In a separate identically prepared checkout apply one trial via build-cold-room.sh SOURCE pro batch|tick. Use the same seed, controller, native 360 MHz replay and MIDI version described in dma-deadline-witness. Use owner B, kit 1/2; no-note MIDI must be explicit empty, with the real panel sequence start. For panel-blank solo, insert FM1_BENCH_KEYS= into replay-solo.sh's env -i. The input hashes pin all compared files. No instrumentation was enabled for throughput.

For the batch host proof run WORK_SPLIT_START=1 WORK_TILE=112 bash check-render.sh BASE_SOURCE CANDIDATE_SOURCE BASE_RENDERER_FILES. For the tick variant run the same from tick-host. The marker is set only by complete Room attach and cleared as soon as the actual Room inputs are nonzero (or fit/feedback are out of supported bounds). All smoothing and every other effect component still runs; there is no active-note or wet-depth heuristic. The batched code counts exact half-rate zero ticks, updates coefficients with the original function, and flushes pending state before any real Room tick. The alternate trial only hoists the fixed-tap zero decision inside the Room tick.

Do not revisit bare Room zeroing as a release fix without a new reason it would benefit the sounding mixed scene. The 808-only result confirms idle effect work was material, but the combined deadline needs savings that hold after the synth speaks, without relying on removing an effect or choosing an easier timing model.
