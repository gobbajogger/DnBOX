# Independent DSP review

Reviewed source SHA-256:
`b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e`
for `firmware/src/dsp/s1c/s1c.c`, against base `2743ed2dd109fb4ae555466b6134ef437923bef7`.

Cold-checkpoint verdict: PASS for the reviewed source and host behavior. The
later native-only finding and final correction are recorded below.

The reviewer independently reproduced a signed-zero phaser feedback defect at
the full-depth autopan endpoint. Requiring bit-positive-zero feedback fixed it
without resetting state. A separate helper probe passed 673,850 phase/state/output
comparisons, and an endpoint probe passed 2,304 comparisons across all 256
accepted recurrence-sign patterns, filter types 0/1/2 and phaser mixes 0/0.5/1.
The checked-in 512-case matrix covers the corrected boundary within the complete
Synth One renderer.

Reviewed delay changes preserve the scalar full-rate decimation counter, stereo
line advancement and bypassed-filter coefficient. Reverb admission respects the
block exponent and preserves stale mantissas. Live histories, held notes,
releases, and effects continue through the ordinary renderer. The registered
integration fixture covers both owners and the real queue/arp boundaries.

This review establishes source and host correctness. Native fit and timing have
their own receipts. Floating residuals after a completed tail remain conservatively
ineligible; they were not reset or declared equivalent to empty state.

## Host review: settled subnormal histories

Reviewed production commit: `3141134774011682b66bbaa3ec3a85c538934a8f`.
Reviewed `firmware/src/dsp/s1c/s1c.c` SHA-256:
`3a034731b13f62144ce36bc76c8a526e2e20eaa3f7e5f9e4460f4cc710624d41`.

**Prior candidate: host checks passed, then native execution was blocked.** The
history semantics below passed source and host review, but this candidate had
an introduced native call-relocation defect. It is superseded by `0b906ca` and
the native audit below. Settled nonzero binary32 subnormals may be normalized,
while normal-valued signal memories remain conservatively ineligible.

The packed range table covers only signal memory: the crusher's held value,
delay-input and reverb high-pass filters, the three detector/envelope words in
each compressor channel, delay/reverb resampling memories, reverb damping state,
and the used phaser recurrence and feedback words. Active delay-line previous
samples are checked separately. The ranges exclude coefficients, control values,
phase and cursor fields, compressor gain words, and unused `ph.rec[][q][0]`.
Offset/count/flag packing was checked against the current structure; adjacent
filter and resampling groups have compile-time layout assertions.

Eligibility is read-only. Ownership and voice checks precede the control and
history walks, and a normal-valued residual rejects before expensive ring scans.
Every active delay line, decoded reverb block, reverb staging word, and widen
sample must be empty before `silent_advance` can normalize history. Thus a failed
control, memory, ownership, or buffer check cannot partially clear the engine.
The magnitude test rejects `FLT_MIN`, all larger normal values, infinities and
NaNs. The admitted pass clears only nonzero subnormals. It preserves accepted
zero signs, retains the positive-zero phaser feedback requirement, and does not
change any free-running phase or control clock. There is no elapsed-time cutoff.

### Independent natural-state regression

The reviewer added `tests/host/s1c_idle_tail_test.c` and its shell runner. An
ordinary renderer, compiled with silent advancement disabled, supplies authentic
states after a half-second note and thirty seconds of release. The candidate
loads and rebases those states unchanged; there is no candidate-side scrub or
eligibility bypass. Unused phaser words contain nonzero sentinels and must remain
untouched.

The six cases are INIT, factory program 0, and factory program 517, each with
authored effects and with the effects disabled. Each compares 8,514 silent frames
and 45,408 following-note/release frames. The traces compare every output float
bit, both NORMAL and LOUD PCM conversions, controls, voice state, phase/cursor
state, compressor gains, unused phaser words, and all effect backing buffers.

| Source | Exit | Idle misses | Advanced idle frames |
| --- | ---: | ---: | ---: |
| Pre-extension `b0673401…` | 5 | 6 / 6 | 0 |
| Host candidate `3a034731…` | 0 | 0 / 6 | 51,084 |

Reference and candidate traces in both runs are byte-identical, SHA-256:
`71b3a4c6f401563622ae338dc058656500a9f3ee8ec500539bb47d0370647734`.
The local green run also confirmed a nonzero following-note output in all six
cases and prohibited silent advancement while that note was held. The committed
test strengthens the wake assertion to require nonzero NORMAL-scale PCM; its
execution receipt belongs to the final committed focused run.

Cold idle retains the earlier exact-state guarantee. After a played note,
subnormal signal histories intentionally change, so this review does **not**
claim whole-state bit identity. The natural-state test covers three programs in
two effect configurations; the factory/control-boundary matrix and synthetic
history/guard tests provide separate coverage. Normal memories and nonempty
effect histories still use the ordinary renderer. Native flash, timing, and
hardware evidence remain separate from this source and host review.

## Final review: native call relocation

Reviewed production commit: `0b906ca25fa07c0e96c54f43e82fc23945719f52`.
Reviewed `firmware/src/dsp/s1c/s1c.c` SHA-256:
`47829f6291290fe999226ee2c0b969bd8259f2a9f5b11544b8f308ddfb6086f6`.

**Verdict: PASS for the corrected source and audited Elite/Pro native entries;
no unresolved introduced correctness finding in this review.** The correction
uses `FM1_XIP_ENTRY(silent_history)` at both call sites. It does not change the
history inventory, admission threshold, normalization semantics, or RAM layout.
The final focused host checks and native runtime measurements have their own
receipts in [host-final](host-final/) and [native/final](native/final/).

The previous native failure was an actual introduced defect. The linker copies
`silent_eligible` and `silent_advance` into the render lease, while the newly
added `silent_history` remained in flash. Their ordinary relative calls acquired
the caller's relocation delta and therefore jumped into data memory. Independent
ELF inspection tied this directly to the captured fault:

| Failed Elite `3141134` address | Value |
| --- | --- |
| Shared copied-code relocation delta | `-0x003f8180` |
| `silent_eligible` call in flash | `0x0201e0ea` |
| Linked helper entry | `0x020669fc` |
| Incorrect relocated helper target | `0x01c6e87c` |
| Captured fault PC | `0x01c6e87e` (two bytes into that target) |
| Relocated return address / captured RETS | `0x01c25f6e` / `0x01c25f6e` |

The helper itself has no calls and its byte loads/stores do not require aligned
float access. Its packed offsets and stack use did not explain this failure;
the invalid relative target does. The second helper call in `silent_advance`
had the same defect and is corrected as well.

The new manual [native audit](../../../tests/host/s1c_idle_native_audit.py)
uses FPU-aware `objdump --mcpu=r3`, verifies complete instruction coverage, and
checks every direct call/goto in the three idle functions against the shared
copied range. It also verifies an unchanged immediate helper address before
each absolute register call. The preserved bad ELF fails at exactly the two
helper escapes; both corrected target ELFs pass all 106 direct transfers and
both absolute helper calls. [RED/GREEN receipts and invocation](native-audit/README.md)
retain the exact ELF hashes.

Four existing register calls are reported separately by that static audit.
Source and assembly review confirms two `s1u_lfo_tick` entries, one
`s1u_crush_clock` entry and one `s1u_crush_run` entry. All four add the established
`s1_hot_delta` to linked addresses within the protected hot range. The audit
does not claim to prove arbitrary register-call dataflow or the whole firmware
call graph. The fixed helper calls use the original flash address without that
delta, as required for an out-of-island helper.

Cold-idle exact-state checks and intentional post-note subnormal normalization
remain distinct guarantees. The native correction changes only how the helper
is reached; it adds no timeout or new audio-history relaxation.
