# Reject cheaper-instructions Phaser recurrence on the real-time gate

On the exact grouped binary base, replace only the recurrence's separate
multiply and add with the strict PI32 model's existing non-fused MAC.
The cosine coefficients, number of filter stages, feedback update order and
effect/control settings are unchanged. This is separate from the rejected
paired cosine/Horner experiment and is not enabled by default.

For finite members, the ordered operations have the same binary32 rounding
points, including cancellation/signed zeros. Three inner additions swap
operand order, so host parity is not claimed for arbitrary NaN payloads.
Physical MAC semantics have not been checked on the two keyboards.
The 906-entry host and 13 directed live-edit PCM and state receipts match.
The native phaser_ch shrinks 490 to 452 B and contains nine non-fused MACs.
Compiled Pro spare app flash rises from 148 to 196 B. Two decoders agree on
6,977 relative transfers, permanent code shrinks from 51,200 to 51,160 B, the
84,736 B delay lease stays unchanged, no audio queue, and the same 688 B
remains above pool reserve. No installer or shipping artifacts.

Same phase-0 8.5 s strict native Pro #867 + #900 preset pair, six held roots
per lane, Delay and Room on, 11/11 rows on both drum kits, BREAK looping:
peak **12.726 to 12.935 ms**, firmware XRUNs **153 to 159**, independent
unsafe/failed DMA edges **305 to 315 of 669**, guard **1 to 1**. Virtual NOR
unchanged. Neither run matches the 10.809 ms/no-guard/no-dropout gate.
Do not infer native PCM equivalence from different dropped DMA streams.

Reproduce by applying rec.patch to the grouped candidate and enabling
rec.flags. Run host-run.sh with grouped and candidate source roots plus
the pinned pack and a fresh output directory. Run a strict replay with
the exact same fixture, and audit the grouped inline build without expecting
a separate osc_pair symbol (the closure and native decoder checks stay on).
The test changes no defaults. Keep the ordinary grouped version for timing;
do not promote this instruction-count optimization on host proof alone.
