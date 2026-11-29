# BREAK forward IMA transition table

Scope: BREAK forward render only. Build the unsigned delta and clamped next
index at engine boot for 89 indices × 8 magnitude codes, in one 2,848-byte
pool table. The sign bit remains a decode-time operation; output clamps
the same sum to signed PCM16. No changes to sample bytes, storage, format,
start/cue seek, scan/outline, reverse renderer, wrap state, slices,
retriggering, signal flow, 808, or 909. The per-voice structs are unchanged.

## Compared tuple

- Reuse the exact source e00f689d and archive e41a5c4e committed-tiles
  prefill+attack (DN_START=1, DN_TILE=256, DNBOX_S1_COMMIT_TILE=1,
  DNBOX_S1_PREFILL_LOWER=1). Only the diagnostic break-pool-transition.patch
  is applied. Native reference package SHA starts 5eddda88.
- Matched stock 360 MHz Pro package controller/seed, strict ba83317a
  emulator, sourced Codex #518 project, stage-replay's true factory 909FL
  BREAK slot (88,200 original 44.1k mono frames). Six USB notes plus
  original sequenced kits/Chicago; enabled wet Delay and Room. Digest pairs
  are in the receipts. No flash operations occurred in either replay.
- Both replay receipts show active forward BREAK with a valid decoder
  index (0 is legal), advanced source, 10 triggers, both audible kits,
  Chicago and the six Synth One voices. Capture cadence differs.

## Host exactness

- 186,646,528 exact finite IMA transitions across every signed PCM16
  predictor, table index, code, and high/low byte position, including
  both predictor clamps.
- 4,705,792 ordinary and 2,334,720 adversarial BREAK renderer frames bit
  identical to the same pinned unpatched source, with every emitted input
  summary line also identical. Adversarial host harness accesses published
  banks through the current breaks_bank accessor rather than its old
  assumption that b->bank[0/1] are the published generation. This is a
  test-only correction. Both production variants run exactly the same test.
- Repeated the same suite under GCC ASan+UBSan, leak detection disabled
  because the workspace disallows its process inspection: equal outputs.
- Host proof is not native timing or physical qualification.

| Pinned Pro full mix | Peak µs | Stale spans | Stale frames | Late | Complete halves | XIP | Pool margin |
|--|--:|--:|--:|--:|--:|--:|--:|
| Exact control | 23783 | 169 | 92160 | 159 | 434 | 2276 B | 27464 B |
| BREAK forward table | 23904 | 167 | 92672 | 153 | 433 | 2228 B | 24616 B |

Fewer repeat spans can coexist with more repeated frames. Here the worst
peak increases, repeated frames increase, and complete-half count decreases.
The decoder arithmetic reduction does not transfer to a full mix win.
Reject this patch for integration. No release, publication, or main change.
