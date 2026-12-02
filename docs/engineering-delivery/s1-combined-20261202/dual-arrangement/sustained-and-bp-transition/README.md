# Sustained #900 proof and reject same-tick BP coefficient sharing

## Twenty-four-second phase +5 direct playback

There is no new release or candidate qualification. These are four
exact archived model/workload baselines, not the full required set.

| Full-arrangement scene | Exact variant | Elite | Pro |
|---|---|---:|---:|
| #900 + Chicago | inline + exact quiet oscillator helper | 10.350 ms | 10.421 ms |
| #627 + Chicago | same plus exact 808 peak-meter pass fusion | 11.137 ms | 11.168 ms |

#900 addresses all checks in this test: zero guard, zero firmware
XRUN, zero independent failures among 2,006 scored refills on each
board and byte-identical stereo PCM across boards. #627 still guards
once per board despite zero firmware XRUN or failed refill among
2,007 scored per board, and its guarded DAC differs across models.
Do not use the latter as sound parity. The pinned patch is #627
Solitude with its authored Delay off and Room on, not reduced for the
experiment. Both sets verify six intended sustained S1 roots, 11/11
triggered rows per kit, all mix contributors, BREAK/five loops, exact
physical DMA cadence, full-duration independent witness and no writes
to virtual NOR. Neither an installable nor a real-device claim.

## Exact same-tick band-pass reuse, not promoted

This separately tests whether a scalar generic BP voice can reuse the
preceding held voice's coefficients on the same owner's same control
tick, when its cutoff is equal and the shared resonance and sample
rate are the same. It does not use the reordered or peer-worker paths.
Generic BP samples temporarily store an exact negative cutoff in
the otherwise unused folded-pole scalar, clearing it before return.
Do not combine with bit-30 pitch/BP/quiet experiments.

Independent review caught a real bug in the initial diagnostic: a
positive scratch cutoff could become a prepared LP pole on a held
BP→LP switch before the next tick. The old positive revision fails
the guarded directed sample comparison (not a compile failure).
The negative representation and cleanup fix it. A follow-up test
also exposed NaN scratch persistence; the final diagnostic patch
does not write a key on that input, preserving the original math.
The final host proof passes 906 bank/13 directed playback digests
with 239,147/44,112 real same-tick hits and the explicit LP transition.
No extra persistent storage. The file `bp-same-tick.patch` includes
the final **host-only** NaN hardening; the native tested source
is the separate negative-sentinel patch.

Native comparison with isolated whole-pair inline on Pro, phase-zero
8.5-second — negative-sentinel build only: #867 + #900
12.978 → 13.397 ms; #657 + #900 13.219 → 13.351 ms.
Clean #900+Chicago within the timing bar, but reuse did not improve
the stressed paths. Reject even after correcting sound behavior.
No loose DSP shortcut, fixed plan, or narrowed gate selected.
