# Exact generic tick outlining: reject for playback

A bounded test of the generic voice code-generation direction independent from Room batching. The existing prepared renderer already outlines its control update; this source experiment gives the generic renderer a separate XIP control-update leaf too. It retains the original envelope update, countdown, current LFO/control operands, per-voice math, and output order. This is not a new tile or scheduler experiment.

Exact whole-bank and 14-live-edit host digests match. The isolated pi32v2 object shrinks `voice_run_generic` from 3,302 to 2,290 bytes and adds a 994-byte helper. Both prologues still save r4–r15 and allocate 24 local stack bytes. In particular, two stack writes move from before the countdown branch to after the generic hot branch rejoins; the patch does not prove fewer dynamic hot spills. The sealed app shrinks 16 bytes, permanent hot copy 36,932 → 35,920 bytes, ordinary RAM and audio pool unchanged, 84 verified fixups and 30 veneers vs 97/32, no NOR writes or Delay lease.

| Presets A/B | Peak control → outlined | Missed refills / 685 | Firmware XRUNs | Guard |
|---|---:|---:|---:|---:|
| #867/#900 | 12.945 → 13.031 ms | 334 → 337 | 167 → 169 | 1 → 1 |
| #900/#867 | 12.808 → 12.826 ms | 327 → 330 | 164 → 166 | 1 → 1 |

Same sealed Room-off supplier files and recorded project per lane order from [the Room screen](../room-mod-tiles/native-held/README.md), same loader/controller and held tape. Both arms independently verified as strict emulator runs; not physical timing. Candidate arm shifted −175,660 ticks, so the aggregate losses do not prove a specific cause in the control leaf or losses at identical logical frames. Impaired audio hashes differ; host exactness does not establish native PCM equivalence during incomplete buffers. Do not retain, rerun a minute, or combine based only on less protected code. Look for actual executed inner work elimination instead of moving a cold branch or redoing wrapper-only tiles.

To reproduce: apply the patch over the all-in plus sine source, Room batching off, set `DNBOX_DIAG_S1_GENERIC_OUTLINE_KR=1` for the diagnostic candidate, rerun verified seal and [strict held comparator](../room-mod-tiles/native-held/README.md). [Complete receipt](held-comparison.json)
