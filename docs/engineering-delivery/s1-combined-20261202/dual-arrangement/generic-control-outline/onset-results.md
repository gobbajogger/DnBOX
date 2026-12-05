# Separate low-pass onset and sustained wet work

Start from the same wetjoined baseline as the first outline comparison.
Build each source patch and matching flags as an isolated diagnostic:

- `generic-envelope-cold.patch`: leave the admitted, fixed held envelope
  path in the generic sample function; move the other envelope paths
  into a separate copied function. Preserve attack-to-decay updates,
  release/tail recurrences and arithmetic. Use local always-inlined
  pole/release helpers to keep the copied call closure complete.
- `direct-kind0.patch`: call the existing exact triangle-to-square
  function inline from the oscillator instead of sending kind 0 to the
  same separately called helper as other shapes. This is separate from
  the earlier quiet-square kind-1 probe. The overlap fallback and
  correction arithmetic are unchanged.

For host proof, use the same `host-run.patch` as before, replacing its
single candidate flag with `DNBOX_DIAG_S1_GENERIC_ENV_COLD` or
`DNBOX_DIAG_S1_DIRECT_KIND0`. Use both flags for a combined candidate.
The 906-preset and 13 directed-edit host digests match separately.
Review the initial failed envelope copy audit in
`envelope-invalid-layout.txt`; an intermediate link still tried to
call a separate XIP `release_env` and was rejected before further
witness runs. Final audio timings refer only to audit-passing images.

Accept a test case only if all three counters are zero, independently
scored DMA edges, firmware XRUNs and overload-guard activations, and
the peak is at most 10,809 us. This isn't a release gate as a whole
until both target models and the remaining heavy preset/ARP cases
have passed. No firmware defaults, installed package, or device
state were changed.

## Observed 8.5-second, phase-0 results

The final envelope-only code passes the #900 six-voice mixed replay
on both models: 10,714 us Elite and 10,709 us Pro, with no guard,
firmware XRUN, or failed DMA edge (671 independently scored per
model). These are scoped emulator passes with full tails, not whole
firmware qualification. It leaves 636/644 B Elite/Pro XIP and 688 B
pool margin on both.

For Pro #827, the original wetjoined peak was 11,551 us. Envelope-only
reduced the worst refill to 11,388 us but the first guard still fired
at refill 322. The exact direct kind-0 path produced 11,014 us:
537 us lower, with first guard moving from 322 to 332, but still
above 10,809 us. Its first guard was at 10,870 us; that is not its
worst block. Direct kind-0 alone has 244 B Pro XIP left.
Combining the two gives 10,945 us Elite and 10,944 us Pro for #827,
a reduction of 611/607 us from matched wet controls. Both still
trigger one guard and thus fail the full-tail gate despite zero DMA
failures. Combo XIP remaining is 188/196 B Elite/Pro; no pool change.

The optional Q32 range patch applies on top of the combined trial.
Its only input phase is a uint32_t converted to float then scaled
by exactly 2^-32, which makes the separate phase range checks
redundant. Positive binary32 dt up to 0.25 has ordered bit patterns,
so one unsigned check suffices; negative zero and all other original
fallback cases retain the exact two-edge math. The extracted helper
comparison checks 21,267,584 phase/dt/morph cases at each of -O0/-O2,
including wrap boundaries and non-finite fallback inputs. It also
passes the same 906 renders and all directed edits.

## Sustained verification and remaining gap

At phase +5 ms with a 24-second shot, the envelope-only #900 build
also passes the full-tail case on both models: 10,708 us Elite and
10,721 us Pro, 2,006 independently scored refills each, zero failed
edges, zero firmware XRUNs and zero guard activations. Six held notes,
Chicago, both kits, BREAK, and effects were all verified active.
The exact captured stereo PCM SHA-256 matches between the two models.
The control-outline-only comparisons at the same duration and phase
still invoked one guard each and are not winners.

With the Q32 gate, Pro #827 reaches 10,920 us, 631 us below the
paired wet control and 111 us over 10,809. It still invokes guard.
The Pro build recovers 208 B XIP from combined 196 B to 404 B free
and preserves 688 B pool margin. This Q32 variant is not qualified
on Elite and does not displace the envelope-only #900 candidate.
The combined build passes the #900 short case on both models, but has
less flash headroom than envelope-only and does not solve #827.

Two additional exact quiet-half-circle variants passed 7.2 million
host waveform-and-phase comparisons at each of -O0/-O2 but did not
link: the extra copied code violated the RAMHOT/DLYREG boundary.
One keeps a separate plain morph branch; the second fuses the quiet
predicate into the same result arithmetic. Neither is a timing result.
Do not grow the region over the delay ring or cut sample/FX capacity
to fit them. Their closure failure is separate from the corrected
envelope leaf's older relative-call issue.

Next: keep the envelope-only option as the scoped #900 reference.
For #827, target the remaining 111 us plus repeatable margin in the
first fully active low-pass refill, without shrinking tails. Reusing
one exact kind-0 leaf (rather than duplicating more code in the copied
island) or relocating a demonstrably cold closure are narrower
experiments than repeating an enlarged inline quiet path. Verify
candidate and paired reference across phase offsets and both models
before screening #867, #291 and live ARP in the broader matrix.
