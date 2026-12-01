# Phaser width coefficient reuse — proof plan

## Status and scope

Write this plan before modifying the private production copies. Reference is
`271f496044bbb7162da0dc0b20111c51a4375a7c` in `phase-floor-native-source`.
The source-only preparation must not run a compiler, emulator or large host
comparison until the parent grants a serialized compute window.

PHW is smoothed: public ID119 maps to current slot41. The main renderer may
reuse coefficients only under the existing exact fixed-point scan
`wet_coeffs_fixed`, positive bounded frame count, active current phaser mix,
and output spans disjoint from the engine state. Use the actual current width,
including stable values unequal to their targets. Never substitute a target,
epsilon comparison, silent approximation or a new smoothing rule.

## Source design and invariants

One shared sample body accepts an optional caller-local two-float cache.
The original public function delegates with NULL. A negative first element
means empty; the computed square `g*g` is nonnegative for every supported
coefficient result, including positive zero and infinity. NaN fails the
nonnegative test and follows fallback again; active fastmath NaN conversions
are outside the baseline's supported contract.

Initialize lazily where the old coefficient calculation occurred, after
sin/cos and phase advancement. Preserve every coefficient expression,
left-channel update, right-channel read/update and final output store.
`pm == +0` and `pm == -0` return before touching state, channels or cache.
No persistent fields, object-size changes or global cache are allowed.
Keep the silent-advance caller on the original public fallback. For moving
controls, overlapping engine output spans, n0 and n>256 use fallback.

The unsigned overlap test requires a valid engine object and output spans,
as does the baseline API. With n bounded to1–256, compare unsigned distances
in both directions to the two real byte lengths; no pointer addition, signed
overflow or ordering comparison between unrelated C pointers is needed.

## Test-first witnesses

Before the production patch is applied to a test tree, compile the baseline
with only an exp-call counter inserted at its actual phaser coefficient
expression. On a fixed-control16-frame main render with active mix, require
the intended optimized cost1. The baseline must fail this expectation with
16. Separately require the ordinary baseline trace equals the counted trace.
Then the candidate must pass the1-call expectation and preserve the trace.
Do not turn a compiler failure into an expected semantic/cost failure.

Negative controls must reject all of the following by normal execution:

- Reuse width's target instead of its bitwise fixed current value.
- Reuse coefficients during a changing current-width trajectory.
- Remove output-vs-engine overlap admission for a two-frame output plane
  starting at current PHW; the first output overwrites the next width.
- Compute coefficients before the zero-mix return (a poison/null bypass case).

## Host semantic comparisons

Pin actual source translation units, headers, compiler, complete033e
production definitions and `-fno-fast-math -ffp-contract=off` in receipts.
Compare the inherited906+INIT17-frame smoke and directed both-owner corpus,
including live notes, full/partial/failed/declined workers, aliases, envelope
progression and delay retiming. Preserve the original whole-state and arena
normalization rules. This is a short factory smoke, not sustained bank proof.

Extend the real-engine driver with fixed points unequal to targets; width,
mix, rate and sample-rate changes between calls; moving controls; n0/1/2/16/32
and >256 fallback; both owners; output/channel aliases; and output planes
overlapping safe current-width storage. Ensure all new mutation witnesses
actually reach the path being tested. Unsupported active conversions are
not valid edge cases. Poisoned unused controls on n0/mix0 remain meaningful.

Re-run the existing independent public phaser differential oracle against
the unchanged public signature, complete108-byte state and all10 alias
layouts. Add direct optional-cache calls across constant-control blocks,
resetting local cache between edits, and compare state/audio on every frame.
Use finite supported inputs plus zero-mix poison pointers; do not hide
signed-zero differences or canonicalize NaN-bearing unused storage.

## Native and timing gates

First build Elite with unchanged flags, clock, payloads and all gates. Stop
on fit or copied-code closure failure; only then build Pro. Confirm one
shared sample body, the public wrapper, permanent placement, no escaped
helpers and actual call/frame sizes. The present margins are124 XIP bytes
and768 permanent-SRAM bytes, so fit is uncertain.

Next run the actual-linked native public and engine proof against271f4960.
Observe the real coefficient-exp call and all cached/fallback/bypass paths.
Compare complete raw DSP state, audio, arenas and worker checkpoints. Only
after this proof may the full360MHz/eight-tick hard pair run. Require zero
DMA failures, xruns, raw late blocks, repeated banks and guards; no tail,
voice, effect or delay-ring reduction. Successful finite emulator tests do
not qualify physical hardware.
