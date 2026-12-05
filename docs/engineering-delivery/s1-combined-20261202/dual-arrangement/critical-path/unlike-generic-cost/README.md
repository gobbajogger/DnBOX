# Unlike Synth One: native generic-body cost audit

Reproduce with python3 -B -m unittest -v and python3 -B costs.py --root /tmp/dnperf.
Report pins older d8room Pro #657+#900 ELF (487fb393…), Pi32 r3 listing
(c2499774…), and passive op log (0523b843…). Window e373:
[14477849046, 14514597558], 17,559 core/PC entries. Active delay lease is
zero. Relocation uses observed RAM s1_hot_delta and ELF symbols. Passive
and ordinary DAC/DMA/RAM/NOR hashes match. This verifies observation
noninterference, not sound parity: the run missed DMA edges.

## Modeled exclusive generic body cost, µs (not hardware time)

| Stage | C0 | C1 |
|---|---:|---:|
| Main oscillator/morph | 1476.15 | 1413.84 |
| FM phase + carrier | 569.60 | 569.60 |
| Filter + mix | 594.13 | 320.00 |
| Control tick | 335.47 | 361.16 |
| Envelope | 267.73 | 267.73 |
| Noise | 240.00 | 240.00 |
| Sub | 159.53 | 159.58 |
| Dispatch/frame | 251.56 | 251.56 |
| All generic body | 3894.17 | 3583.46 |

Sub-buckets separate direct stack reads/writes, reviewed alias 0x200731c,
ABI save/restore, direct r12 slot references and the residual. Unknown
register-based memory accesses are not called spills. Some stack slots are
required locals or outgoing args, so these charges are optimistic savings.
Removing **all identified** stack traffic, including ABI, reclaims only
397.296/363.600 modeled µs C0/C1; excluding ABI gives 351.074/317.378 µs.
This falsifies that specific 0.5 ms/core lever; it is not an upper bound
on unknown aliases. Do not add dispatch and all-stack totals: they overlap.
The oscillator cost is large but most is synthesis; actual earlier endpoint
loop regressed and the generic body cost is not synonymous with removable work.

The report also emits whole-window direct helper-body charges by core,
and maps helper names to stages. These are nonadditive ceilings for those
named direct bodies; there are other callers and uncounted descendant
bodies. Do not promote to exact inclusive stage totals. Direct call
instruction cost is in its generic PC band. Boundaries are only valid for
this pinned ELF and some shared glue is charged to adjacent code.

## Smallest exact follow-up

Use retained fixtures on the latest packed-room-frame-noise Pro ELF
(a7af6352…). For each unlike pair select its actual worst callback from
scheduled DMA edge/bank/window, not e373’s timestamps. Reuse strict 360 MHz
passive op-window observer and verify observed/unobserved complete DAC/DMA/
RAM/NOR equality. Decode Pi32 r3 and remap the reviewed PC bands. Tag
(core, PC, generic root callsite+owning stage) at first nested call from
voice_run_generic; propagate through nested calls and returns, not IRQs.
Add effective-address access counts and modeled charges for reads/writes/
RMW inside the active function/ABI stack frames; classify normal state
from independently anchored bounds. Do not infer stack from an arbitrary
register or interrupted SP. This captures inclusive helper ancestry and
real register-indirect stack traffic without continuous full traces or a
firmware build. A 0.5 ms modeled savings needs at least 1,440,000 avoidable
eighth-cycles per critical core per half (about 469 each at 3072 voice
samples). Keep exact PCM/typed state, routing flexibility, and 10.809 ms
acceptance intact. No replay was run here.
