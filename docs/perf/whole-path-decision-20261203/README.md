# Synth One grouped generic FM/noise activation

Baseline: `/tmp/dnperf/packed-room-frame-noise`. Patch is opt-in with
`DNBOX_DIAG_S1_FRAME_ACTIVATION=1` and requires the pinned frame-noise path.
No baseline files were edited. Apply `frame-activation.patch` to a scratch
tree, or run the included overlay host comparison without applying it.

This is a small render-loop change, not a scheduling or admission change.
Generic FM/noise zero decisions were previously expressed inside each voice,
with a separate noise decision for the shared LFO lookup. Now the grouped
function computes the two decisions once for the frame and packs them beside
the three existing generic mode bits in a local. The voice loop uses integer
tests for FM/noise. The actual float gains, LFO lookup, RNG advancement,
oscillators, envelopes, and filter equations are untouched. Every iteration
and note has the same operation ordering and output accumulation. No fields
are added to the engine or voice; no cross-frame caching or sharing between
worker instances. The parameter table is unchanged by the rendering leaves,
and its controls are sampled after the outer frame processing has ticked.

- `RED=1 ./run.sh` exercises the real suite against the unpatched source and
  fails the runtime witness assertion, with no candidate executions.
- `./run.sh` verifies all 906 factory programs and 14 directed factory
  programs (#656, #627, #659, #867, #900 et al.) with live edits and releases.
  Comparison covers stereo PCM, unnormalized voice bytes, RNG/LFO, Room and
  delay state/history and native-sized backing memory. All four digests
  match pairwise (factory `009af8cc…`; directed `3fe48bf8…`).
- Runtime witness: factory 9,360,943 generic voice samples, 2,416,004
  callback checks; directed 573,044 samples, 102,583 checks. The witness
  records admissions, not cycles. Each callback computes eligibility once
  even for singleton worker calls.
- `MEASURE_CODEGEN=1 SUITES=1 ./run.sh` checks the noninstrumented x86-64
  host output. GCC emits the FM/Noise float compares at entry and native
  integer mask tests inside the loop. Stock and candidate x86 symbol size
  both 0x1794 bytes and stack space adjustment both 0x48; this does not
  claim savings in ABI stack traffic generally.

No JieLi build, runtime timing, RAM/XIP fit or release claim. Small exact
change only; not expected to close the ~2 ms hardest-arrangement gap alone.

## Linkerless Pi32v2 follow-up (candidate rejected)

`python3 -B native-object.py` captures the exact pinned Pro compile
command from the repository diagnostic build planner before it can build or
link anything. The stock LTO object reproduces the retained 78,696-byte
object byte-for-byte (SHA-256 `88e38ef8…`); opt-in candidate bitcode is
78,688 bytes. These are IR-container sizes, not flash sizes.

Only for disassembly/size inspection, remove `-flto` from the captured
command. Baseline → frame-activation hot generic callback is 2,664 → 2,758
bytes; copied generic sections 4,080 → 4,174 bytes; all unit text 24,206 →
24,318 bytes; stack adjustment 80 → 88 bytes. The compiler hoists gain
loads but spills the float gains and re-emits their comparisons inside the
loop rather than keeping the x86 integer mask. Examples are candidate
entry 0x10–0x30 and steady-loop reloads 0x88a and 0x95a. The hardened prior
plain02 minsize/hotpair comparator (not linked) has 2,710-byte callback,
192-byte oscillator leaf, 4,088 bytes copied generic sections and 24,432
bytes all unit text. Its eligibility tests remain scalar.

The larger hot object footprint is inconsistent with the prior 12-byte
permanent hot slack (though exact LTO deltas are unknown). No defensible
native time benefit warrants linking the current variant. Leave opt-in
candidate as host-exact research only. No complementary path has enough
evidence from this experiment to claim >0.3 ms recovery.
