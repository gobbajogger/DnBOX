# Build-free paired unlike observer: #655/#460

No replay generated. Use the already-built v2 passive witness at
/tmp/dnperf/room-credit-capture-worker/v2build/bin/fm1-live if retained.
The unmodified public emulator can watch RAM/DMA through
FM1_DNBOX_STAGE_WORDS, but neither aggregate PC counts nor stage snapshots
provide native per-lane render entry/exit or exact time of C1 ACK. Do not
change execution via a stepping override.

Paired inputs and original baselines are in dnbox-655-460-baseline-owner
under workspace scratch. paired.py pins both ELF SHA-256s and requires
phase 0 and exact observer-to-original PCM/DMA/NOR/RAM hash parity for
each order separately. Do not require cross-order PCM equality.

    export FM1_DNBOX_STAGE_WORDS="$(python stage_config.py)"
    export FM1_DNBOX_ROOM_CREDIT=12672000000:24480000000
    export DNBOX_FM1_LIVE=/tmp/dnperf/room-credit-capture-worker/v2build/bin/fm1-live

Reuse existing strict witness commands only when authorized, with isolated
artifact output. The v2 hook logs direct s1c_render entry/return at
0200a240/0200b98c (checks flash or SRAM alias), C1 ACK after synchronization
at 01c00f9e and corresponding C0 wait, and first bass-buffer consumption.
Its C1 offsets are bounded, not timestamps. BLE poll does not prove idle.

Normalize one logical stretch using actual eng_stage=0 RAM store and
snapshot RAM seq.ext_now (01c3dfe0: seq_advance writes seq+256 at 0200854a
only after render), framearg&255 with 0=256, exact five published playhead
bytes and six native (root,stage) slot pairs per lane. Pinned
s1_part_active disassembly proves offsets +940/+941 and stride 184 from
owners 01c61e88/01c63368. The generated RAM config also includes the
callback, guard, route mask, C1-next, 808 completion, and mailbox fields.

A timestamp from the RAM stage watcher carries no writer identity. Use a
point only for independently proven C0 stores. Other stages need a real
enclosing interval, e.g. [stretch start, valid matching ACK latest]. Broad
bounds can make kit-stage attribution unprovable. Reject ambiguous spans
or marker counts, noncontinuous ext_now/extent, or root/stage changes
inside a matched sustained slice. Preserve every render subspan rather
than summing overlapping execution. Same raw DMA edge number is NOT an
alignment key after a drop. A target callback may fail but do not pair a
logical window after an unexplained discontinuity; record target XRUNs
separately.

Normalized fields and sample row: test_paired.py. Document fields board,
elf, phase_ms, programs, raw_hashes_match and rows. Each voice ready/end
and each engine stage uses [earliest,latest] witness ticks. An analyzer
result is not evidence unless raw normalization proves both ownership and
clean progress. paired.py reports per-core work bounds and max (not sum)
for parallel synth workload, simultaneous synth overlap, and stage2→4
ordered publication bounds.

Discriminate: sharply less simultaneous work/later stage4 but unchanged
per-core workload indicates lost overlap/order. A workload increase at
equal logical state instead supports preset-specific workload on that
core. If neither differs but stage4→DMA grows, inspect final mix/output.
Crossing interval bounds are inconclusive.

The strict adapter supports plain or gzip logs:

    python raw_to_rows.py pro forward PRO_ELF OBS_FORWARD ORIGINAL_FORWARD > forward.json
    python raw_to_rows.py pro reverse PRO_ELF OBS_REVERSE ORIGINAL_REVERSE > reverse.json
    python paired.py forward.json reverse.json

Replace pro with elite for that board. baseline-pins.json fixes all four
original file SHA-256s for each board/order. The adapter presently accepts
only stretches with one observed full on-core render per lane and one
matching peer job; it will correctly return no comparable spans if the
fixture uses structurally different render graphs. Do not relax that gate
to force a conclusion. Stage writer/time remains coarse for non-C0 lanes.
