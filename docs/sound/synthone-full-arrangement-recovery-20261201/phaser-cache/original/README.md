# Phaser coefficient cache — host-proven private candidate

**Host proof passed on its first execution. Native fit, linked equivalence
and timing remain unmeasured.** The unchanged full-arrangement goal remains
unmet. [HOST-RESULTS.md](HOST-RESULTS.md) records the exact scope and receipt.
The original source-only preflight and its matching files are preserved in
`source-preflight-01/`.

Reference is phase-floor commit
`271f496044bbb7162da0dc0b20111c51a4375a7c`. The minimal patch changes only
`s1c.c`, `s1u.c` and `s1u.h`; its current source identities are in
`identities.json`. `prepare.py` verifies the frozen reference, creates private
copies and writes the patch. It performs no compilation or emulation.

## What the candidate changes

The normal renderer passes a private two-float cache to a shared phaser sample
body only when its existing binary32 fixed-point scan reports every smoothed
control stable, phaser mix is active, the call has1–256 frames, and neither
output span overlaps the engine object. Other calls pass NULL. The old public
eight-argument API delegates to the shared body with NULL; silent advancement
keeps using that API. Both production entries are explicitly permanent and
noinline on the native target, so the large sample body is not duplicated.

The cache starts with a negative square coefficient. At the original first
coefficient calculation, after phase advancement, the helper computes the
unchanged `g`, `g*g` and `-2*g` expressions and saves the latter two values.
Later active frames reuse them. A square cannot be negative; zero, infinity
and negative-zero-related coefficient results retain their exact bits. A
NaN square does not satisfy the cache-hit condition and therefore is not
reused. This does not make baseline-undefined fastmath conversions supported.

PHW is a smoothed parameter, public ID119/current slot41. The candidate uses
the current value, never its target. The fixed points observed in retained
hard-scene terminal RAM were approximately423.9484558 versus target424 and
315.9954529 versus target316. Those snapshots support the proposed opportunity;
they do not prove cache eligibility at the earlier worst callback.

There is no new persistent state, invalidation field, owner sharing or worker
cache. The raw108-byte phaser object and all sound expressions remain intact.
Output-state overlap uses two unsigned byte distances with a bounded length;
the valid-object/span requirement is the same as the original render API.

## Verification

`TEST-PLAN.md` was written before drafting the production copies.
`check.py --output <fresh-directory>` is the sequential host runner used in
the parent's explicit compute window. It pins the actual native
033e DSP definitions, real source/header files, compiler and shared inputs.

The real baseline failed the one-exp-call target with16 calls, and the
candidate passed with1. The runner compared ordinary and test-instrumented real engines,
the inherited906+INIT short factory corpus and added fixed-point, transition,
both-owner, worker, frame-length and alias cases. New output-state alias cases
start a two-frame output plane at PHW's current slot, so the first output can
change the width used in the second frame. Cache admission must reject these.
The runner compares complete normalized engine state, audio and arena bytes;
the inherited pointer normalization and synchronous workers remain limitations.

Four passing negative controls target wrong target-width substitution,
moving-control reuse, missing output overlap admission and pre-bypass
coefficient evaluation. Each must be rejected by ordinary semantic/cost
observations, not by compiler errors or a crashed process. The bypass mutation
uses a finite-width zero-mix case before poison-pointer checks.

The independent public phaser oracle was reused unchanged for all10 alias
layouts and full raw state, followed by a direct cache-ABI oracle. Both the
native-style fastmath and host-libm configurations passed. Supported
active finite inputs and unused poison values are distinguished explicitly.

## Material remaining risks

The ninth argument, shared-body branch, wrapper and two output-span checks
can cost more than the available124 XIP bytes. Native stack growth may exceed
the two new local floats because register spills and argument slots depend
on compilation. The native fit/closure audit and actual frame inspection are
required before any performance run; no source-size estimate establishes fit.

After host proof and both model builds, the actual linked native proof must
verify both public and cached entries, exact state/audio and real coefficient
call counts. Only then may strict full-arrangement timing proceed. Removing
up to n−1 repeated exponentials/divisions and3(n−1) multiplications is an
eligible-path source-work count, not a measured callback saving.
