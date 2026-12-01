# Synth One full-arrangement recovery — 1 December 2026

## Current state

The retained source now includes permanent placement, exact waveform paths,
compact waveform correction, exact phaser work reduction, guarded native
phase increments and exact two-round generic multiply/add instructions. Its
firmware subtree is `1a02b726632aad8aaa4276df2e337ab7eac41f12`, matching the
tested private `e21542a9626c6d1c564fac52948190feb90ffe9d` checkpoint. Fresh
eight-second Elite peaks are 12009 us for 660 owner B and 12142 us for wet
893 owner A.
Both scenes still have DMA failures, xruns and a tail-shortening guard
activation. **Zero-dropout/full-tail acceptance has not been achieved.**

All retained changes have bounded host and linked-native semantic evidence.
Both model builds fit, but full arrangement playback has only been measured
on the Elite emulator. Hardware qualification remains unavailable. Both
earlier generic-batch variants and the smaller worker-only variant failed
flash fit. A later shared-control batch fit both models and regressed both
measured peaks. None of these batch variants is retained.

### Recovery boundary

The execution environment restarted. The former checkout at
`/tmp/dnbox-full-arrangement-108720/firmware`, native build inputs and raw
benchmark artifacts are absent. This directory records recovery and new work;
it does not recreate unavailable evidence or claim an old test was rerun.

The last confirmed local source before the interruption was
`4a54bc753093b922848be980d52550b4971be04a` on
`lane/sound-full-arrangement-20261130`. Its firmware subtree matched H29,
`5425b8a09d0255a8160ffdba941a88275197a13c`. Those objects and the H26
checkpoint are not accessible through current GitHub commit reads. The
original public baseline `e7333f30f62628a4b11488e4b177bc8be3321eef` is
accessible. The old branch was not in the complete 82-branch inventory.

The conversation retains historical H29 eight-second observations: preset
893 at 10882 us and 660 at 10868 us, each with zero xruns and zero failed
DMA edges of 627, but one overload-guard activation and shortened drum
tails. Both failed. The 660 recording differed from H26 for an unresolved
reason. These are historical records, not new measurements. The original
91-row ledger digest was
`a393f612e118091e7b36722d359efa69a7c1b3b4f5fa20b0d864a180b8517eae`.
H30 had independent correctness review but no official full-scene replay.

The complete historical [H30 patch](historical-h30.patch) was recovered from
the earlier tool output and its bytes match the recorded SHA-256
`6fb1bacec9d6f6a2032d7f798ea197a86b41d5cddfa35025919b024a3c28c5c4`.
Its prerequisite H29 source is missing; the patch is retained as evidence and
is not applied to the different recovered source.

## Recovered source for inspection

The separate published branch `lane/s1-realtime-20261201` at
`a75116c5f96cbd975feb18aff89a18f3b29e4041` is available in
[draft PR 1029](https://github.com/gobbajogger/DnBOX/pull/1029).
It contains the original baseline plus later user-requested firmware fixes
and independently developed generic-voice optimizations. It is not the lost
H29/H30 source. The reported 518/607 workloads do not qualify our hard
893/660/797/289 arrangements. New work uses a separate local branch,
`lane/sound-full-arrangement-recovery-20261201`, without modifying that PR.

## Unchanged acceptance

- Six voices, all effects, live arpeggiation, both runtime owners and full
  drum tails. Preserve the complete 158400-byte mixer delay history.
- Stock 360 MHz native timing model; no PSRAM or clock increase.
- Zero xruns, DMA misses, raw late blocks and guard activations. Peak
  callback at most 10809 us; the existing instantaneous integer guard
  additionally requires at most 10796 us.
- Elite and Pro image fit, 8192-byte pool reserve plus at least 512 bytes.
- Preserve the sound and state transitions; measure every new optimization.
- No device writes, main promotion, history rewrite or GitHub Actions.

## Recovery and fixture checkpoint

The pinned compiler, SDK, factory pack, five BREAK samples, controller and
public strict emulator are restored. The emulator's 13 focused DMA, clock
and override-rejection tests passed. Its newly built executable has a new
identity; historical native measurements are not attributed to this binary.
See the [runtime handoff](runtime/README-recovered-runtime.md) and
[input receipts](runtime/runtime-recovery.json).

Both pristine a751 native builds and `--direct` copied-code layout audits
passed. Elite has 364 bytes XIP space left and Pro has 372. Both retain the
full delay ring, 724 bytes ordinary RAM headroom, and 688 bytes pool margin
beyond the 8192-byte reserve. These are build and placement results, not
playback results. The complete current app tail is 1295 bytes.

The recovered fixture now records every target word from the real host
loader and requires all 150 binary32 words to match native RAM. This includes
the engine's derived target slot. It also requires a complete RAM capture,
the public eight-tick clock, full-shot DMA coverage and no silent loaded
halves. Existing voice, wet effects, mixer send, peak, guard and full-tail
gates remain. Both held and supplemental live-arp runners carry these gates.
The latter preserves the original 922-event tape plus six USB-held notes;
the tape alone is not the same live workload.

The [independent fixture review](fixture-review.md) found no blockers.
Its [receipt](fixture-review-receipt.json) binds all six reviewed files,
19 passing helper tests and six rejected controller-input mutations.
The fixture source checkpoint itself does not qualify native timing.

The first actual staging attempt exposed two legacy helper assumptions.
The host builder needs the two current BREAK capacities from the board's
flash map. Its recorded recovery recipe supplies these source-defined values.
The current native FITTAB is a 4864-byte encrypted in-app region, whereas the
old stage helper expected a separate 4096-byte image. The updated helper
decrypts and compares the complete in-app table against the generated build
image, then leaves all protected bytes untouched. The old external-table
path remains available for its original layout. Both real model packages
and negative controls passed the [FITTAB review](fit-layout-review.md).

The recovered 893 factory patch has its Delay switch off; 660, 797 and 289
already have both Delay and Room enabled. The old missing hard-scene inputs
cannot be inferred from their preset numbers. New wet stress variants must
be explicitly authored and identified, preserving all remaining factory
targets and the strict wet-effect gates. No old timing is comparable solely
because the new scene uses the same preset number.

An explicit `--wet-effects` option now authors both switches through the
real engine editor and saved extension rows. The installed factory pack is
unchanged. The [source review](wet-fixture-review.md) and
[host validation](wet-helper-validation.json) verify raw 893 rejection,
both-owner wet 893 serialization and full 150-word recall. Only ID41 changes
from the original 893 factory target array. Unchanged 660 still serializes
to the original `9926549d...` project hash. The fresh native wet-893 captures
also verify all 150 loaded target words.

## Fresh playback evidence

These are new eight-second Elite captures, offset 0, with stock 360 MHz /
eight-tick timing and mixer-delay send 85. Every row verifies the complete
project and all 150 targets, six held voices, both drum kits, Chicago, BREAK
and the full 158400-byte ring. Each scene's source variants use the same
serialized project and event tape. Every seed stays unchanged.

| Private source | Scene | Peak callback | Audio xruns | Failed / scored DMA edges | Guard | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Pristine a751 | 660, owner B | 13468 us | 154 | 307 / 627 | 1 | FAIL |
| Wave descriptor reuse | 660, owner B | 13433 us | 154 | 307 / 627 | 1 | FAIL |
| Permanent placement f4dc922 | 660, owner B | 13201 us | 150 | 300 / 627 | 1 | FAIL |
| Exact shape paths c117799 | 660, owner B | 12514 us | 100 | 200 / 627 | 1 | FAIL |
| Compact shape + exact phaser d7f4329 | 660, owner B | 12131 us | 50 | 99 / 627 | 1 | FAIL |
| Guarded native phase floor 271f496 | 660, owner B | 12062 us | 46 | 91 / 627 | 1 | FAIL |
| Exact generic MAC e21542a | 660, owner B | 12009 us | 31 | 58 / 627 | 1 | FAIL |
| Compact phaser cache 7eaab7d, without FMAC | 660, owner B | 12032 us | 31 | 62 / 627 | 1 | FAIL |
| Generic control outline ed26b8c | 660, owner B | 12040 us | 40 | 78 / 627 | 1 | FAIL, slower |
| Shared native floor 73555c6 | 660, owner B | 12063 us | 32 | 63 / 627 | 1 | FAIL, slower |
| Pristine a751 | 893 wet, owner A | 13640 us | 154 | 308 / 627 | 1 | FAIL |
| Permanent placement f4dc922 | 893 wet, owner A | 13388 us | 154 | 308 / 627 | 1 | FAIL |
| Exact shape paths c117799 | 893 wet, owner A | 12641 us | 121 | 241 / 627 | 1 | FAIL |
| Compact shape + exact phaser d7f4329 | 893 wet, owner A | 12324 us | 83 | 166 / 627 | 1 | FAIL |
| Guarded native phase floor 271f496 | 893 wet, owner A | 12267 us | 82 | 164 / 627 | 1 | FAIL |
| Exact generic MAC e21542a | 893 wet, owner A | 12142 us | 58 | 113 / 627 | 1 | FAIL |
| Compact phaser cache 7eaab7d, without FMAC | 893 wet, owner A | 12185 us | 64 | 127 / 627 | 1 | FAIL |
| Generic control outline ed26b8c | 893 wet, owner A | 12179 us | 64 | 128 / 627 | 1 | FAIL, slower |
| Shared native floor 73555c6 | 893 wet, owner A | 12155 us | 60 | 119 / 627 | 1 | FAIL, slower |

The waveform candidate's 35-us peak reduction does not close the gap. It
fits both models and passes linked-code closure audits, but its native
isolated PCM/state proof remains open. Captured DAC PCM differs between
these underrunning scenes; neither full-scene audio parity nor a cause is
asserted. Both runs activate the tail-shortening guard. Complete result
receipts are in `playback/`; candidate host and fit receipts are in `wave/`.

Observed stack-marker estimates are 2504 bytes of 7936 on the baseline main
IRQ stack and 2128 bytes of 4352 on the worker. Wave reuse increases the main
estimate by 36 bytes, with the worker unchanged. Guard prefixes remain
painted. These are observed marker estimates for the scenes, not exhaustive
worst-case stack bounds. Placement's main-stack estimates are 2516 bytes
for 660 and 2492 for 893; its worker estimate remains 2128 bytes, leaving
1968 bytes above the worker guard.

## Retained placement improvement

The corrected placement source keeps the active renderer and its worker in
permanent SRAM after the delay-backed code lease retires. Both models fit
and pass complete copied-code and idle-entry audits: 50140 bytes of permanent
code, 86180 bytes of lease code, the full 158400-byte ring and 688 bytes of
pool margin. Elite retains 412 bytes XIP headroom; Pro retains 420. The initial
candidate's escaped helper was caught by the audit, and those failed images
were never replayed.

The independent linked-native probe passes 14 paired scenarios against a751,
with 277200 bytes of PCM, normalized engine state, effect storage and worker
checkpoints identical. It covers two owners, zero-delta fallback, live and
retired lease states, idle advancement, and full/partial/failed/declined worker
publication. Its worker scheduler is synchronous; full-guest scheduling is
measured separately. Retirement clears only the 86180-byte leased prefix.
The remaining 72220 bytes were already zero and read zero throughout; the
probe does not establish absence of writes to that suffix. The
[clarification](placement/proof/run02/retirement-clarification.json) records this
boundary precisely.

Full-guest RAM captures match all 50140 permanent code bytes and confirm the
worker callback points into SRAM. The matched peak savings are 267 us for
660 and 252 us for 893. Both scenes still fail zero-dropout and full-tail
acceptance. The 893 captured PCM and complete ring match its baseline; 660
PCM differs. These guarded, underrunning recordings do not establish general
sound parity. The isolated native comparison supplies the narrower semantic
evidence described above.

The placement commits are retained on this local branch. Their firmware subtree
`fb9af14511e2161b86b1cc2961dd3b3f9c481008` matches the tested private
`f4dc922ec54f675852b015ada0fe6500136b743e` source. No new image is attributed to
the placement integration commit itself.

## Retained exact waveform improvement

The next measured change gives pure triangles an early return and preserves
a direct pulse-to-saw path with shared phase correction. It retains the final
interpolation at fraction one, where returning the saw alone changes binary32
rounding. No preset, voice, effect, sample rate or tail setting changes.

The host comparison passes 3183753 directed/random raw-bit shape cases and
9116528 bytes of integrated PCM/state/arena comparison. All 906 factory
programs plus INIT are included as short 17-frame smokes, alongside directed
transition, worker, aliasing and delay-retime cases. This does not establish
long coverage of every preset.

The linked Elite proof additionally passes all 20174 shape vectors (80696
result bytes) and all 14 engine scenarios (277200 bytes). Native entry PCs,
independent ABI anchors, signed zeros, NaN fractions and the fraction-one
counterexample are checked. Engine workers are synchronous in this probe;
the strict full guests test concurrent scheduling separately.

Both models fit and pass all closure/idle audits, with 7082 relative transfers
decoded independently. The shape body grows from 308 to 596 bytes; its static
68-byte frame and inspected caller frames are unchanged. Native code confirms
the triangle path avoids division and the pulse/saw path uses 0–2 conditional
divisions instead of the former 2–3. The full ring and 688-byte pool margin
remain. Elite XIP headroom is now 124 bytes; Pro has 132, with 772 bytes of
permanent SRAM headroom on both.

Matched peaks improve by a further 687 us for 660 and 747 us for wet 893.
The total savings against a751 are 954 and 999 us. Both still fail: the
remaining gap to the guard-free 10796-us ceiling is 1718 and 1845 us.
All loaded scene, clock, resident-code and seed checks pass. PCM differs
between these underrunning captures and their comparators; no semantic cause
is inferred from those recordings. Observed main/worker stack usage is
2528/2128 bytes for 660 and 2540/2128 for 893.

The retained waveform checkpoint has firmware subtree
`a33139d024cd3b0e5890002661a7aca2ed993d33`, identical to tested private source
`c11779906889bb20de72f7da6df621f162415aa9`. Detailed evidence is in `shape/`.

## Retained compact waveform and phaser improvement

The next source checkpoint shares the same phase correction across the direct
and general waveform paths, reducing the native shape body from 596 to 520
bytes. The phaser computes its common stereo coefficients once per pair and
uses an exact cosine path only for positive normal angles in [1/64, 1]. Within
that interval, the original range reduction subtracts zero. Every other input
keeps the original cosine path; the polynomial and channel recurrences remain
unchanged.

Host checks compare all 50331649 admitted cosine words, three separate phaser
variants, complete 108-byte phaser state, aliases and edited trajectories.
The compact waveform and combined phaser produce the same 9116528-byte engine
trace as the reference. The linked Elite proof then compares 452240 bytes:
14 engine scenarios, 20174 shape values, 12450 cosine values and 384 complete
phaser frames. It observes the actual SRAM entries and includes signed-zero
mix bypasses with poisoned unused arguments. It does not execute unsupported
active NaN/Inf conversions or model concurrent workers in the isolated probe.

Both native models pass fit and all placement/idle audits, with 7084 decoded
transfers. Elite retains 156 bytes of XIP space and Pro 164. Permanent code is
50396 bytes, leaving 804 bytes before CRT status; the complete 158400-byte
ring and 688-byte pool margin remain. The new cosine helper occupies 26 bytes
and has no stack frame. The public phaser frame grows by eight bytes; all
other inspected frames remain unchanged. Full captures verify every permanent
code byte and intact stack guard markers.

Compared with the retained waveform source, peaks fall another 383 us for
660 and 317 us for wet 893. Total savings against a751 are 1337 and 1316 us.
Both scenes still fail DMA, guard and full-tail acceptance. Current peaks are
12131 and 12324 us, respectively 1335 and 1528 us above the guard-free ceiling.
These gaps describe the failed captures, not a prediction of sustained
unguarded workload cost. Both captured PCM streams differ from their
comparators; isolated equivalence is the semantic evidence.

This retained checkpoint has firmware subtree
`1370d3b9c71805ceabaf1b492ae58ffeef64e5d5`, matching tested private source
`d7f43295f169ba90afe414337c7fbc151f6b8039`. Receipts are in `compound/`.

## Retained guarded native phase increments

The generic FM phase path now uses the existing native floor instruction for
finite inputs with magnitude below 2^31. It keeps the original fallback,
binary32 scale `2147483520.0f`, integer conversion and final shift. The
prepared paths already used this guard; their linked bodies remain identical.
No approximation or new out-of-range conversion is introduced.

For each enabled/disabled flag configuration, the host proof compares
21643037 numeric cases, 43286074 phase words and an unchanged 9116528-byte
integrated trace. It includes signed zeros, subnormals, phase and integer
boundaries, and deliberately broken shift/guard controls that are rejected.
Baseline-undefined NaN, infinity and out-of-range conversions are excluded.

The actual linked-native probe passes 22 paired scenarios and 435600 bytes
of exact PCM/state comparison. It verifies 36 phase input register words
at the real generic routine and observes 72 native-floor executions, one
legacy-floor fallback and 23 bypasses in each candidate diagnostic set.
Both owners, positive and negative modulation, worker publication modes,
retired/live leases and generic-control refresh are covered. Two initial
fixture assumptions failed and were corrected against actual parameter
IDs and refreshed control state; their fixtures and logs remain preserved.
The final successful receipt is `phase-floor/proof/run03/receipt.json`.

Both models fit and pass all copied-code/idle audits, with 7087 decoded
transfers. Elite retains 124 XIP bytes and Pro 132. Permanent code is
50432 bytes, leaving 768 bytes before CRT status; the delay ring and pool
margin remain 158400 and 688 bytes. The generic frame grows by four bytes
to 92; all other inspected caller frames remain unchanged. Full captures
verify all permanent code bytes and intact stack guards. Observed main/worker
stack usage is 2540/2128 bytes for 660 and 2504/2128 for wet 893.

Matched peak reductions versus the compound source are 69 and 57 us,
respectively; reductions versus a751 are 1406 and 1373 us. The current
12062/12267-us peaks remain 1266/1471 us above the guard-free 10796-us ceiling.
These are guarded, underrunning captures; the gaps do not predict sustained
unguarded full-tail cost. DMA failures are 91/627 and 164/627; repeated
loaded banks are 46 and 81. Both fail the unchanged acceptance criteria.

## Rejected broader voice batching

The all-mode generic batch candidate passes a 9623328-byte host comparison,
70 directed range cases and raw negative-zero checks. It reduces six
instrumented generic entries to one in the dense serial cost fixture.
This establishes the bounded host behavior, not native timing or fit.

The first native Elite link exceeds XIP capacity by 208 bytes. The generic
body grows 218 bytes, the main renderer 90 and the worker renderer 64;
alignment makes total image growth 364 bytes. Adding only `minsize` produces
the same 208-byte overflow. Neither candidate yields a final linked ELF,
closure audit, Pro build or full-scene result. Neither is integrated into
the retained source. The patches, host receipt and both failed build logs
are recorded in `failed-batch/`. The smaller worker-only design also fails
fit, as recorded below; none has native performance credit.

## Retained exact generic multiply/add improvement

Seven generic arithmetic sites now use the existing opt-in native multiply/
add or subtract helpers. The selected operations retain each intermediate
rounding, multiplication order and subtraction order. In particular, noise
volume is multiplied before the LFO level, and bandpass feedback keeps two
successive subtractions before its state stores. The prepared routines and
all other named native text regions remain byte-identical to phase-floor.

The host comparison passes 9116528 exact trace bytes, including short
906-preset/INIT smokes and directed owner, worker, alias and transition cases.
All seven sites have positive generic execution counts. A deliberately
single-round fused version diverges. The separate arithmetic oracle compares
511666 cases, with NaNs checked by class rather than an unsupported C payload
guarantee.

The linked Elite comparison passes 22 paired scenarios and 435600 exact
semantic bytes. All 390 observed native instruction results match independent
two-round binary32 arithmetic. Twenty-four distinguish the actual result from
fused arithmetic, including twelve positive-zero bandpass cancellation
witnesses checked in both registers and persistent voice state. The initial
Python parser name collision and the corrected successful run are preserved.

Both models fit and pass all closure/idle audits. Elite/Pro XIP headroom stays
124/132 bytes; permanent code, full delay ring and pool margin remain
50432/158400/688 bytes. The generic body/frame remain 2696/92 bytes even
though its MAC instruction count increases from 15 to 22. Register allocation
and block layout absorb the nominal instruction-byte saving. All 2301 matching
sized text regions were compared: only generic-body bytes change, and no
region size changes. Physical-device arithmetic behavior remains unqualified.

Matched peaks fall 53 us for 660 and 125 us for wet 893. Total savings against
a751 are 1459 and 1498 us. Both remain over the guard-free ceiling by 1213
and 1346 us and fail DMA, xrun and full-tail gates. Loaded repeated banks
remain 30 and 57; first DMA failures occur around 4428.335 and 4432.382 ms.
Guard-onset time is not established by terminal counters. Main/worker stack
marker estimates are 2540/2128 and 2552/2128 bytes, with intact guards;
the latter main estimate is 48 bytes higher despite unchanged static frames.
Captured PCM differs under these scheduling/guard failures; native isolated
proof supplies the bounded arithmetic evidence. Details are in `fmac/` and
`playback/fmac-pair-summary.json`.

The smaller worker-only follow-up passes 9695728 host comparison bytes and
reduces upper-worker generic entries from 80 to 16 over sixteen frames while
main/lower entries remain 16. It preserves raw scalar negative zero, nonzero
negative stages and inactive term sentinels. Its native Elite link then
fails with 240 bytes of XIP overflow. Generic/main/worker text grows by
264/54/48 bytes, with two more bytes of alignment for 368 bytes total.
The failed link emits no final ELF: no closure, native frame or numerical
parity result is claimed, and no Pro build or guest runs. It is not
integrated. Host and failed native receipts are in `worker-batch/`.

## Current profiling direction

### Compact phaser cache: semantic proof passed; full scenes still fail

The standalone cache candidate is `7eaab7d13e2d05434040dd20d823595445dbdf3a`
on phase-floor `271f496`, without the retained FMAC change. It keeps two
coefficient values on the renderer's stack. Reuse requires an exact settled
control state, 1–256 frames and both output spans disjoint from the engine
object. A target value is not substituted for the smoothed current width.
The first active phaser call initializes both values at the original
coefficient point. Either sign of zero mix still returns before accessing
state or cache. The original public entry uses a null cache.

The first cache design passes its host comparisons but exceeds Elite flash
by 48 bytes and produces no final ELF. Compacting the admission predicate
reduces permanent code by 56 bytes and restores fit without changing its
overlap decisions. Both unsigned
interval formulations pass the same 6696040-case matrix and reject three
broken boundary/wrap variants. The fresh three-way engine comparison yields
9599712 identical bytes for phase-floor, original cache and compact cache.
Both fastmath and libm comparisons additionally verify the complete phaser
state, aliases and poisoned second-cache-word initialization.

Both compact native builds fit and pass all 7092 decoded transfer and idle
checks. Elite/Pro retain 12/20 XIP bytes. Permanent code is 50540 bytes, the
ring-to-CRT gap is 660 bytes, the full delay ring remains 158400 bytes and
pool margin remains 688 bytes. The main renderer's static frame grows by
eight bytes. The public wrapper adds 40 bytes to the silent phaser call
chain; static frames do not bound total interrupted stack depth.

The linked Elite proof passes 26 paired scenarios across both owner
instances, comparing 736528 exact bytes. Fixed active spans reduce actual
coefficient exponential entries from sixteen to one in all three code-copy
modes. Moving controls, overlapping state, 257-frame spans and public/null
cache calls retain the original call counts. Re-priming across a width and
sample-rate change produces two misses over 32 frames. The initial diagnostic
overlay failed to link a compiler-generated `memcpy`; the second attempt
uses the fixture's existing byte-copy loop and preserves every DSP assertion.
Both attempts are archived. Native proof receipt:
`phaser-cache/proof/run02/receipt.json`.

The matched strict eight-second Elite pair measures 12032 us for 660 owner B
and 12185 us for wet 893 owner A, improving its phase-floor reference by
30 and 82 us. Both still activate the tail guard, with 31/64 xruns and
62/127 failed DMA edges out of 627. Every existing scene, target, wet-effect,
clock and seed check passes. All 50540 permanent code bytes match the native
application in each RAM capture. Observed stack-marker use is 2552/2128
bytes on main/worker for both scenes, with intact guards. The overloaded
PCM differs from the comparators; it does not isolate arithmetic behavior.

The standalone candidate still has no Pro numerical replay or combined
cache-plus-FMAC qualification. It is not integrated into the retained FMAC
source at this checkpoint. Source, tests, independent review, failed original
fit, compact fit and linked proof are preserved under `phaser-cache/`; the
matched results are in `playback/phaser-cache-compact-pair-summary.json`.

### Rejected generic control outline: native parity passes, both peaks regress

The separate outline candidate starts from retained FMAC `e21542a`. It moves
only the existing generic control-update body into a protected noinline
helper, preserving countdown decrement, envelope-before-controls ordering,
and the mono/filter values captured earlier in the sample. Prepared code
and every arithmetic expression are unchanged.

The dedicated schedule comparison passes 118560 bytes and the complete
PCM/state/worker trace passes 9814288 bytes. The mixed countdown fixture
requires nine updates with per-voice counts `[2,1,1,2,2,1]`; a deliberately
early update triggers ten and is rejected.

Frozen source `ed26b8c856e6ea3c66a6ff8f083f82d256cc16cd` fits both native
models and passes all 7087 transfer and idle audits. Elite/Pro retain 60/68
XIP bytes. The generic sample body shrinks from 2696 to 1462 bytes, while the
new control helper uses 1300 bytes. Total application and permanent code
grow 64 bytes. The generic frame shrinks from 92 to 76 bytes, but its new
helper has a 68-byte frame, making their control-tick frame sum 144 bytes.
The prepared helper and prepared sample bodies stay byte-identical.

The actual linked-native proof passes 24 paired scenarios and 503232 bytes.
All 116 observed helper entries match the original update sample and captured
owner/voice/mono/filter arguments. Sixteen instruction-level RAM watches
also check the post-envelope value at helper entry. There are no fixture
failures in this proof.

The matched full scenes regress to 12040/12179 us, 31/37 us slower than the
retained FMAC source. Xruns are 40/64 and failed DMA edges are 78/128 of 627;
both still shed tails through the guard. All scene, clock, target, seed and
full 50496-byte resident-code checks pass. Observed main/worker stack use is
2516/2128 and 2492/2128 bytes, with intact guards. The reduced observed stack
does not establish a timing improvement. This candidate is rejected and is
not integrated. Host/native proofs and the failed timing pair are retained
under `control-outline/` and `playback/`.

### Rejected shared floor: bounded native proof passes, both peaks regress

A separate candidate on FMAC uses the existing R3 integer floor instruction
followed by conversion to float in the shared `fm_floorf` helper. The defined
comparison domain is finite binary32 values from negative 2^31 through the
predecessor of positive 2^31. Both zero signs must return positive zero, as
in the old integer round trip. Host and disabled native paths stay unchanged.
This reaches shared trigonometry, drum/Chicago processing and UI geometry;
it is broader than Synth One alone.

The bounded host run passes 2599961 input visits per successful comparison
against the frozen reference and an independent integer-bit oracle. The
native branch in that run uses an explicitly labelled host instruction model.
A mutant retaining negative zero is rejected. The exhaustive traversal is
not run. Reproduction sources and receipt are under `shared-floor/host/`.

Frozen source `73555c670aaae1b83eaa60e51c299328160f4a9e` fits both models
and passes all 7086 transfer and idle audits. Its shared helper is ten bytes:
integer floor, integer-to-float conversion and return, without a frame. App
images shrink 32 bytes, leaving 156/164 XIP bytes. Permanent code is 50412
bytes; ring-to-CRT gap is 788 bytes. Existing phase and exponential native
floor sites stay unchanged, with no new inline floor sites outside the helper.

The actual linked R3 proof compares 95608 bytes across 26 paired batches.
All 10477 distinct defined input words pass in XIP and copied SRAM against
an independent integer-bit oracle, including both zeros, subnormals and
range endpoints. Actual linked wrapping, D8/D9 processing, Chicago Ensemble
and Decimator, UI waveform evaluation and disc geometry also match. The
Decimator regression executes no floor call, as expected.

The first diagnostic fixture produced the wrong D8 duration because its
compiler emitted a same-destination write/write issue bundle. The emulator's
merge behavior explains the observed zero, but the hardware's simultaneous
write priority is unqualified. The passing fixture supplies the intended
duration explicitly and retains the independent oracle. A bounded scan
found no explicit matching double-destination pattern in either complete
production image. This is a scoped model/compiler limitation, not a claim
that the hardware question is resolved. The original failure, disassembly,
trace and analysis are preserved in `shared-floor/proof/run01-analysis/`.

Matched strict peaks regress by 54/13 us to 12063/12155 us. Xruns are 32/60
and failed DMA edges 63/119 of 627; both activate the tail-shortening guard.
All existing input, clock, seed and full 50412-byte resident-code checks
pass. Observed main/worker stack use is 2504/2128 and 2528/2128 bytes with
intact guards. The candidate is not retained. A floor-plus-cache composition
is source-only and has no build, parity or timing credit.

A separate loaded-660 diagnostic profile samples a requested 6000–6500 ms
window, with 500.024289 ms of weight per core. It verifies scene identity,
but its terminal guard count is one and guard onset is unknown. Profiling
changes stepping and supplies no DMA verdict or timing qualification.

The waveform morph helper accounts for 6.494% of CPU0 sampled weight and
2.961% of CPU1; its oscillator caller adds 3.894% and 2.305%. Native
disassembly shows correction calculations executed before shape selection,
including unused work for the pure-triangle oscillator in 660. This led to
the measured waveform improvement above. These profile shares are attribution,
not a predicted callback saving.

The phaser cache and generic control outline pursue reduced effect work and
per-sample register pressure without a new voice loop. The retained arithmetic
improvement is measured above. Each experiment retains separate source and
qualification identities. Physical multiply/add rounding behavior has not
been qualified on either device.

A new retained-FMAC diagnostic requested 4400–4500 ms to inspect the first
loaded-note interval. It is invalid for that purpose: the profiler's inner
loop defers USB servicing, so only the first of six scheduled held notes
arrives before the window ends. The other five arrive at 4500 ms. Final load,
all-target, seed and resident-code checks pass, but they cannot establish the
required load inside that window. No target-workload hotspot or timing claim
is drawn from it. The validity finding and profiler source mechanism are
preserved under `profile/fmac-early-invalid/`.

## Next steps

1. Reduce measured generic/effect work without changing arithmetic order,
   voices, effects or tails, while preserving native flash and SRAM fit.
2. Verify new candidates against their named retained comparator, audit
   native fit and copied-code closure, then replay the same hard
   scenes with all existing load, clock, DMA, guard and tail gates.
3. Extend passing short trials to retained long runs and both models.

All present work and build artifacts are under the task workspace instead
of the former temporary directory. GitHub checkpoints carry the source and
sanitized evidence with their explicit qualification status. No
zero-dropout/full-tail completion is asserted.

The evidence index verifies exact copied bytes. Compiler disassembly and
patch context retain their original whitespace; formatting them would change
their recorded identities. Build/test logs are tracked explicitly despite
the repository's general log-file ignore rule.

## Guarded shared controls and rejected generic batching

The shared control body recovered 528 app bytes on both models relative to retained FMAC. Guarded revision `65658f6` preserves the original calls when a native caller would lie outside the copied code island. For the default builds, all 2308 named native functions on each model kept their bytes, sizes and addresses. The allocated layouts matched. Seven bytes of the eight-byte embedded Git label changed. The application images match after normalizing that label, and the classifications account for the remaining ELF metadata differences. The linked Elite probe compared 775816 bytes across 37 groups. Its first two attempts exposed a diagnostic macro collision and a fixture variable incorrectly placed in read-only overlay code. Run 03 passed after those fixture changes. No standalone strict timing was collected for either shared-control revision. [Build classification](shared-control/guard/native/fit-code-stack-summary.json) · [Linked proof and diagnostic history](shared-control/guard/proof/README.md)

Combined candidate `071b7de` ports the five original generic batch changes onto the guarded shared body. The host suite compared 10297912 bytes and exercised 90 voice ranges. Both native builds passed their placement audits with 332/340 bytes of Elite/Pro flash free. Each produced one 1620-byte generic voice kernel and one 1288-byte shared control body. In the linked Elite comparisons, the control suite checked 37 groups (775816 bytes) and the range suite checked 76 groups (1504800 bytes). Fourteen public groups occur in both suites. The proof includes raw scalar returns, fifth-argument incoming sums, per-voice ordering and private worker slot writes. [Host results](shared-control-batch/host/HOST-RESULT.md) · [Native layout and ABI](shared-control-batch/native/fit-code-stack-summary.json) · [Both linked suites](shared-control-batch/proof/receipt.json)

| Stock 360 MHz Elite, 8 s | Peak | Change versus retained FMAC | Xruns | Failed DMA edges | Guard activations |
|---|---:|---:|---:|---:|---:|
| 660, owner B | 12035 µs | +26 µs | 32 | 64/627 | 1 |
| 893 wet, owner A | 12177 µs | +35 µs | 66 | 132/627 | 1 |

Both runs verified the full load and shortened drum tails. Both failed strict acceptance. **The combined candidate was rejected.** The retained firmware subtree remains FMAC `e21542a`. These comparisons do not isolate a standalone shared-control timing effect. [Strict pair and matched inputs](playback/shared-control-batch-pair-summary.json)

## GitHub checkpoints and exact source recovery

The first published checkpoint is
[`421b59d`](https://github.com/gobbajogger/DnBOX/commit/421b59d07fe10c7ff0677ce56b2acbe8ce3013f7),
on `lane/sound-full-arrangement-recovery-20261201`. Its complete tree matches
local checkpoint `5a155df6ee7db0f52065d1db6193c8530145b91d` exactly. The
connected GitHub API publishes a new commit identity because local Git has
no login. [Publication receipt](github-checkpoint-421b59d.json).

The next checkpoint,
[`2df10c8`](https://github.com/gobbajogger/DnBOX/commit/2df10c8a7c993cb38cce9ab3a7e30cceba29419f),
matches the complete local `657c43d` tree. It adds the retained FMAC change,
its semantic proof and failed full-scene results, with 438 indexed evidence
files and exact private source history.
[Publication receipt](github-checkpoint-2df10c8.json).

[`c26b384`](https://github.com/gobbajogger/DnBOX/commit/c26b3846cb246777b010d6b867c672402c9eb9ee)
matches local `77e5b9a` and publishes compact-cache proof, its two failed
strict captures and incremental exact source history. All 624 indexed files
were verified before publication; branch readback matched the local result
and source-archive metadata blobs.
[Publication receipt](github-checkpoint-c26b384.json).

The [source history archive](history/README.md) preserves the exact local
commit objects used by the native proofs, including rejected batch candidates.
This allows their original commit identities to be restored from a published
clone instead of relying on temporary worktrees. It is source/evidence history,
not an installable or performance-qualified firmware release.
