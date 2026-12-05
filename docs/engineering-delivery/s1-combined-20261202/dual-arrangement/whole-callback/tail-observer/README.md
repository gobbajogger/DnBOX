# Pro mixed final-tail passive observer

Standalone observer-only patch generated from the previously validated v2
witness. No guest code, score thresholds, device writes or replays changed.
The four-file patch applies in dry run, but has not been built here.

    python build_tail_patch.py /tmp/dnperf/emu > observer-tail.patch
    patch --dry-run -d /tmp/dnperf/emu -p1 < observer-tail.patch
    PYTHONDONTWRITEBYTECODE=1 python -m unittest -v

Exact Pro markers for ELF a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a:

- Shared fxbus entry/exit 0200d846/0200da54, output pointer at entry SP+4
  and frame count at SP+12, verified at C1 0200d7b2 call. It can run on
  either actor. eng_fx_n/done RAM remain watchable at 01c3b8d8/dc.
- Master 02004b8c/0200506c and checked s1_hot_delta aliases; r1 input
  buffer, r3 count. Output convert 0200cb68/0200cc48; r0 actual PCM
  rectangle, r1 count. Conversion epilogue includes scope/meters, so
  use actual first/last stores for write time, not epilogue alone.
- ABUF 01c484bc..01c4a4bb. A fixed observer buffer aggregates exactly
  one record per bank/chunk/active/free for each actual in_audio callback.
  The ABUF store timing comes from the existing witness's after-RAM-write
  callback, using observed active-half bank and last physical DMA edge.
  Never infer a missing writer, mixed bank, cross-chunk store, scheduler
  gap or readback from values. The strict replay must reject missing markers.

After explicit resource approval, run one already-prepared reverse Pro
phase-zero image with the original strict runner, instrumented executable,
FM1_DNBOX_ROOM_CREDIT=12672000000:24480000000 and FM1_DNBOX_TAIL_STORES=1.
Capture compressed stdout/stderr losslessly while hashing the original
stream. Exact expected retained PCM/DMA/NOR/RAM bytes: 3,787,331
(1,374,208+315,971+1,048,576+1,048,576; already pinned). Tail log size is
not knowable byte-exact preflight; estimate an additional 0.25–0.75 MiB
gzip, cap archived raw stdout/stderr at 8 MiB and stop/reject if exceeded.
No per-PCM-store line is emitted, only ≤4 group records per callback;
function logs scale with actual FX/master chunks. A cached no-LTO build
needs a separate allocation (v2 build observed ~20 MiB peak).

Analyzer:
    python tail_analyze.py CAPTURE ORIGINAL_REVERSE PRO_ELF ../unlike-paired/tight-pro-readback.json

Reject unless all four artifacts are SHA-256 equal to the pinned reverse
baseline. Admit only known failing target halves from the stricter readback
with actual firmware XRUN and independent DMA failure, known matching
bank, two exact C0 256-frame conversion ranges, and complete native
entry/return plus store-owner records. C1 offset intervals still bounded;
report overlap, not summed work. Later writes outside the converter's
claimed interval remain explicit (e.g. volume/tap/final accounting).
No measured split until the observer is replayed and admission passes.
