# Deferred Synth One B: production integration audit

Diagnostic only. Exact Pro #656+#627 e484 spans 20/236/256 have
18/210/229 stereo post-delay source frames definitely written before
C0's whole-job wait. This establishes availability geometry, not safe
concurrent Room writes, service time, latency gain or release qualification.
The host model's terminal no-output state is not acceptable in firmware.

## Pin the single integration seam

Historical Pro ELF a7af6352…: s1c_render 0200a240, native alias 01c120c0
only when s1_hot_delta=ffc07e80. Deferred stereo stores 0200b858/0200b85e;
whole Room call enter 0200bbea, caller return 0200b936. C1 core2_jobs
0200d7cc; mailbox job 01c3b300, DONE +44h. C0 whole-job wait 0200a07c,
success 0200a0c6. These are verifier pins, NOT production constants.

engine.c render_sub_jobs submits core2_jobs, runs local work, then has one
trailing whole-job join just before c1_take_over and brk_midi_drain.
Natural mask 0x0a assigns C1 808+B and C0 909+A+BREAK, no 808 body prefix.
C1 enters run_job(JB_B,1) -> bass_render_job(1,1) -> original_runtime_render;
bass_adapt_post, accent, quiet-state, bfx_shape and ordered B bus mixing
are downstream of Room. Service a generation-qualified B session at
this particular C0 join, not all plat_cpu2_wait calls (voice jobs, Chicago,
FX and flash lease also use them). B only mixes after A stage3; BREAK after B.
Admission never forces the route, skips an engine, retimes events, or
changes what is due at the next DMA refill.

Gate default-off on PI32, matching DNBOX_DIAG_S1_ROOM_SPAN, S1C_FAST,
S1C_NO_SEQ, !S1C_BUSFX, S1C_CSM, !S1C_HFR, DNBOX_S1_SKIP_FIXED,
DNBOX_DIAG_S1_FIXED_WET_COEFFS and DNBOX_S1_ROOM_MONO_INPUT. Confirm
active exact deferred branch n=16..256, nonoverlapping planes, fixed wet
coefficients with LRVMIX==0, and no preset/retrigger/controller/ARP
transition inside this runtime call. Seal actual owner/state and arena
alias checks at s1c_render admission; use ordinary path before publication
if any guard fails. Only stable native admission, not host ABI or terminal
parity, proves those constraints.

## Data and latency contract

Existing B stereo 256-float planes can carry post-delay terms in place,
if the source never reads or overwrites published slots; peer consumes
only committed prefix, overwrites consumed slots with finished wet.
A static descriptor can describe the one current span, no extra ring:
8 aligned words (epoch/generation, expected mailbox job, length, state,
published/consumed indexes, dry/Room acknowledgments), plus 3 target
pointers to owner/plane-pair/context (44 B nominal, budget 48–64 B
aligned, illustrative). Room setup coefficients, exact active control
snapshot, and stack/call/dry checkpoint sizes are additional. Fixed wet
does not need a new per-frame LFO array. Use native sizeof, map, load
addresses and peak memory, not host layouts. Stock6k Pro has only
428 B XIP and 2,736 B above pool reserve; code cost unmeasured, not fit.

Publish single-owner state and prefix with aligned volatile words and
plat_cpu2_sync -> FM1_C1_SYNC, with compiler barriers. Publish only after
both stereo source writes and immutable setup snapshot. Consumer acquires
and changes Room/HP, compressors, widener, decimator and final twin copies
exactly once in original frame order; C1 must stop reading every field
ceded, including post-commit tail readers. Original frame index drives
refresh and original snap cadence, not tile index. Monotone consumed
and separate C1 dry/C0 Room final acknowledgments; recycle only after
both actors and the B continuation retire. Generation and exact backing
identity must survive malformed mailboxes and all admission controls.

One implementation option leaves B postprocessing on C1 but needs C0
actively consuming while C1 awaits Room completion, with no stage or
mailbox cycles; C0 must never raw-wait before servicing. Another lets C1
return at dry completion and executes B continuation once on C0. That
requires splitting run_job and preserving B accent, fades, state, meter,
recorder and ordered stage, not returning a false full render status.
Neither may consume or mix partial B; no new output queue or latency.

FM1_DELAY_ENTRY(core2_jobs/render_sub_jobs/run_job) can target a reclaimed
delay-lease island and FM1_RENDER_CODE(s1c_render)/FM1_RENDER_ENTRY use
permanent copied render code. finish_room_span currently shares that
permanent island. A non-inlined cross-island Room service must be
specifically placed in the permanent island and called via its relocated
entry (or explicit FM1_XIP_ENTRY for an approved XIP target). Never emit
an unresolved relative cross-island call or extend delay lease lifetime.
Audit both relocation branches and verify copied code fits on both models.

## Postcommit fault recovery is the production blocker

hal/fm1_cpu1.h fm1_cpu1_wait polls until done; bad mailbox/24 ms timeout
holds C1, returns failure. engine.c c1_take_over then reruns the unfinished
job. That is not valid once C0 changed Room history and C1 partially
advanced Delay/voice/LFO/control state (or wet output overwrote source).
Before first publication stock C1 can retain Room ownership. After first
publication one cannot switch back to stock or replay the whole B job
without exactly-once recovery. Even without a fault, destination service
and producer completion must be bounded on each span; C1 must not wait
for C0 if C0 cannot run, or block on A stage3 before being able to provide
the work A needs. No deliberate mute/drop, deadline relaxation, or changing
the stock watchdog policy.

Potential exact recovery requires an auditable producer checkpoint and
history/journal for mutable delay ring/cursors, voice/control/LFO state
and any source progression past the accepted boundary, so C0 can resume
after holding failed C1 without reconciling half-written samples by
guess. Existing split lower/upper voice checkpoints do not presently
cover the whole B post-delay pipeline. Checkpoint/journal size, ownership
and time are unproven; missing realistic postcommit fallback is a
release blocker, not a production feature opportunity by itself.

## Native A/A first

1. Recreate archived exact baseline, pin package/ELF/NOR/tape/inputs
   and independent DMA cadence. Pro and Elite controls. Reproduce
   A/A first before instrumentation; same-image observer off/on
   full PCM/RAM/DMA/NOR and scores identical.
2. Check candidate disabled versus original layout; layout/XIP changes
   can move underruns despite exact DSP. Then same candidate-image
   no-op vs admitted mode; native positive admission and checkpoints,
   original span/stage/FX/clock evidence. Faults before/after publish
   and on partial L/R, bad epoch, stalled producer/consumer, tile/short
   boundaries and transition paths must preserve original owner/output,
   not merely detect corruption. No valid recovery, no production use.
3. Matched actual work Pro and Elite phase-zero #656+#627 and #657+#900,
   exact same held voices/roots, kits/BREAK/FX; track e484 and half348,
   separate service/wait bounds from real deadline movement. Include
   clean six-voice PCM/state comparator, swapped lanes, native authored
   ARP, preset/live controls, phase +5 and sustained 24 s. Keep all
   strict guards, memory and exact audio. Full matrix, <=10.809 ms, zero
   XRUN/guard/failed independent DMA before release.

## RAM follow-up: limited wet undo, not recovery of B dry work

The +2,048 B display reclaim is **already included** in +2,736 B pool
margin (previous +688 B). Do not add it a second time or borrow from the
separate 8,192 B reserve. This is map headroom, not a proof of a suitable
concurrent arena or instruction-fit. Compare candidate against the exact
display build/target profile that frees the bytes; the older e484 trace's
linked addresses are not aliases for the newer stock6k image. Some active
display/candidate compositions have only ~92 B XIP, a separate blocker.

Pinned profile: s1c_config.h Room decimation 2, fixed taps (S1C_RVB_NOMOD),
BFP storage; s1c.h S1C_RVA pads the 350/414/476/548 nominal lengths to
368/432/496/560 (total 1,856). s1u_rvb_attach uses 1,856 mantissa bytes,
116 exponent bytes, and 128 B of 4 x 16 signed-16 staging cells, total
2,100 B. Independent external widen buffer is (31+73+131)*2 = 470 B.
From s1u.h and the actual finish_room_span/s1u_rvb_run/s1u_widen_run
write set, save HP history+coefficients 16+12, all 3 stereo compressor
states 96, decimator/interpolation ra/r0/r1/rk 28, widen positions 12,
BFP positions w[4] 16, bn[4] 4, lp[4] 16, and possible feedback/cache
fb/g/d 36. Sum 236 live wet bytes for NOMOD; modulated ph is excluded,
not assumed free on other builds. Save current whole-span scalar context
separately if it must survive, including room_twin and immutable setup.
No need to copy static backing pointers/lengths/fit constants if the
owner and arena stay sealed. Snapshot excludes dry/Delay/LFO/voice
state, master/send history, and no preset/engine retime of that owner is
admitted. C0 restores final twin HP/comp copy state as well, not just
ring samples.

* Full wet-state backup: 2,100 + 470 + 236 = 2,806 B raw (at least
  2,808 B aligned); already >2,736 B. Add descriptor 48–64 B and
  any actual Room setup snapshot or ABI padding separately.
* Narrow exact pre-copy candidate: decimation 2 and n <= 256 permit at
  most 128 Room network steps even starting with rk=1. With coherent
  16-aligned rings and valid bn == (w & 15), this can commit at most
  floor((15+128)/16)=8 BFP blocks per line. rb_put writes one exponent
  on commit and may rewrite all 16 mantissas. Snapshot the enumerated
  blocks, including ceiling/lap across a wrapped cursor, plus all
  128 B staging, all 470 B widen and all 236 B wet live fields:
  4*8*(16+1)+128+470+236=1,378 B raw, ~1,380 aligned.
  With 48–64 B metadata this is ~1,428–1,444 B, leaving ~1,292–1,308 B
  before unknown snapshots, allocator rounding, stack and code. Can
  infer offsets from saved w/bn, span frames, alignment and ring size;
  if blocks need separate address records, explicitly charge them.
  Reject invalid geometry before commit. Wrap, near-boundary, zero
  block (exponent -128), repeated widen wrap, partial tile, changed
  prior feedback cache and every interruption boundary need raw bit
  restore tests, not only acoustic output equality.

Copy traffic for the small form is ~1.38 KiB read plus ~1.38 KiB
written per admitted span before publishing; restore is another equal
read/write on fault. Equal contiguous-word lower-count equivalent is
~345 reads and ~345 writes per save, not an instruction-count guarantee:
wrap splits, exponent/layout gathers, branch/barrier cost and cache are
not modeled. For e484 lengths 20/236/256 the maximum number of network
blocks per line is 1/8/8 from the same formula, so a length-aware copy
loads at most 68/544/544 committed-block bytes plus fixed 834 B each,
3,658 B read + 3,658 B written per callback. No measured wall-time claim;
copying and synchronization on the critical path may erase gains.

New stock6k Pro ELF map: original_fx at 01c6cf50 size 8504 (two 4252-B
overlaid arenas); start of lane B arena 01c6dfec, expected Room/Delay
boundary relative offset +2100, 01c6e820, only when runtime bind matches.
The 2152-B remainder belongs to Delay, not free Room backup. The two
independent B output planes are the latter half of eng_bass_buf in
XPOOL (01c75a00/01c75e00). original_workspace_b occupies 01c76200..01c77600
and alternate engine/worker aliases use it; original_workspace starts
01c6f088 and is not a proved simultaneous scratch donor. The global
delay lease ends inside its own live ring; it is not spare RAM. Do not
use A state/storage, sample slots, renderer or display scratch as a
journal without a separate lifetime/alias proof. Actual binding,
absolute maps and per-phase pool size must be rechecked on both boards.

This only admits typed Room rollback. A wet undo restores Room history
but does not reconstruct post-delay stereo source values overwritten by
in-place wet consume; backing up all 256 stereo float frames separately
adds 2,048 B and pushes even the narrow plan above 2,736 B. Even with a
different non-alias output arrangement, a C1 dry job fault after prefix
publication still needs its own exact continuation/undo of the dry
owner state and live part delay ring. An emergency serial replay from
full pre-span state could restore waveform semantics yet miss the current
deadline; no claim that it guarantees zero dropout. Stock 24 ms HAL
watchdog, bad mailbox/peer hold, and fallback semantics remain intact
until end-to-end whole runtime/DSP state equivalence and real fault
handling are demonstrated. Handling a wet snapshot is not sufficient
to publish or enable an experiment as a release.

## Can A's old PCM planes retain wet B without a new 2 KiB allocation?

For the narrow orderly 0x0a Synth A/Synth B case, a candidate lifetime
proof **does** support it, contingent on explicit same-span ownership.
The stock6k map is 4,096 B eng_bass_buf at 01c75200: A planes 01c75200 and
01c75600 (first 2,048 B), B planes 01c75a00 and 01c75e00. All six
eng_bass_buf references are in engine.c: its declaration, per-lane
run_job pointers, and special early/peer Chicago calls only. The latter
early-B paths are not admitted into this exact 0x0a route. The independent
engine workspace overlays are separate from these planes. No native A
subworker was shown owning them under the pinned 0x0a callback; the only
possible generic lazy claim is explicitly the two-kits 0x03 map. Require
runtime absence of unusual recovery/temporary jobs, not solely a mask
assertion.

A's ordinary synchronous bass_render_job returns to run_job before A
quiet detection/accent/fade/bfx and Stage-2 wait. A then reads both planes
for dry and sends/gain/meter (may write a mono scratch term into A left).
All of those A plane accesses precede eng_sync and stage=3. No subsequent
BREAK or global FX computation reads the A planes. original_rec_recover_off
(engine.c around 1956, called after the join) uses original_bass.keys and
sequencer ownership, not PCM. Therefore require the current generation's
C0 A normal-completion marker plus stage>=3 and no undo/rerender pending
before leasing those two distinct ranges. Prefer same-C0 ownership
acquisition at its local completion/trailing join; a raw stage=3 from an
unrelated generation is inadequate. Do not release/reuse until source,
wet owner, and actual B postprocessor handoffs all retire.

Observed e484 jobs 1763/1764/1766 C0 stage=3 stores are
18187553330, 18202029946, 18220845685 ticks; C0 waits enter
18187612642, 18202161237, 18220983654. Same-core stage→wait gaps are
20.59, 45.59, 47.91 us. These establish live availability of the eligible
lifetime before the original wait, not cross-core finish times or a
timing benefit. Most or all of the BREAK job is still necessary; the
proposed safe starting seam is after local work, not adding another delay.

C0 writes final wet B L/R into leased A0/A1 while C1 retains the original
B0/B1 dry source untouched. After dry complete and committed Room ACK
(and A mixed), route B's left/right pointers to A0/A1 **and** rebuild
its B-indexed bb[bv]/bb[1-bv] mappings. Place selection before any
downstream accent, fade, trailing-quiet, bfx_shape, meter or ordered B mix.
Present Bass adaptation is nominal only (ignores sample pointers) but
either perform that on the rightful backend continuation before pointer
change, or pass the correct final planes; don't let old defaults reach
sample readers. This changes where B's mono scratch overwrite occurs;
test both mix_settled_bass and full send/meter path. Alternatively restore
stock pointer aliasing via exact post-ACK L/R copyback (up to 2,048 B read
and 2,048 B written per span, unmeasured), still no additional allocation.
Whole terminal RAM can legitimately differ in proven dead A/B scratch
under **different executable variants**; report typed full live state
and separately compare/document every differing scratch range. Same-image
observer off/on must still preserve the entire raw RAM hash.

Before first commit, rejected admission leaves all pointers and ordinary
Room path stock. After ownership transfer, intact B dry plus the ~1.44 KiB
wet undo *can in principle* restore Room then rerender it correctly after
a **completed** dry producer, provided no partial B postprocessing/mix or
next-span reuse occurred. It still does not recover a failed/partial C1
dry producer; holding C1 and taking stock whole-job fallback can replay
already mutated dry state or break A's output lease. No cursor, dry undo,
rollback deadline, or XIP budget is proven here. A-plane reuse addresses
only the extra 2 KiB wet-output preservation need, not the two-core
postcommit fault blocker or the zero-dropout release gate.
