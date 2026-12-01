# Compact phaser-cache admission

## Scope and initial failure

Original candidate `f56bcc68de82700a6140bea8c577ab2138b62cca` failed the
Elite linker by48 bytes. The packaged image would require four more CRC
bytes. Preserve its source, host pass and failed map. This revision changes
only cache admission/local initialization in `s1c.c`; leave `s1u.c`, `s1u.h`,
the public wrapper, all math and all acceptance gates unchanged.

## First prove the interval identity

Before drafting the production revision, run a C oracle on both32- and64-bit
unsigned arithmetic. Reference overlap uses widened integer endpoints of
valid nonwrapping intervals, independent of either optimized expression.
Compare the previous two-distance test and the proposed shifted-distance
test on each case. Include adjacency, one-byte overlap, containment, starts
near zero and UINTPTR_MAX, wrapped subtraction/addition, all admitted frame
counts, several state sizes and deterministic random cases. Add exhaustive
small-width coverage. Deliberately wrong pad, endpoint comparison and
missing32-bit wrap variants must fail normally before accepting the correct
predicate. Do not count compiler/sanitizer failures as rejected mutants.

Let M=2^w, D=sizeof(s1c), L=n*sizeof(float), pad=L−1, and
d=(out−state) modulo M. D and L are positive and D+L−1<M in the actual
bounded1–256-frame domain. Overlap occurs exactly when
d is in [0,D−1] or [M−pad,M−1]. Adding pad modulo M maps this union to
[0,D+pad−1]. Therefore disjointness is
`(out-state+pad) mod M >= D+pad`.

Both objects must have valid nonwrapping address spans, as the original API
already requires. The frame gate remains `n-1u < 256u`, excluding0 and all
larger values. No endpoint pointer arithmetic is performed. For adjacent
output immediately before state, shifted distance is M−1; immediately after
state it equals the bound. Both must pass. One-byte overlap on either side
must fail.

## Other two simplifications

The unchanged sample helper checks `pm == 0` before any cache read or exp
evaluation. A nonnull, unused local cache on a mix-bypassed call is therefore
safe; remove only the redundant main admission test of PHMIX.

Only initialize coefficient[0] to−1. Before a cache hit is possible, the
unchanged miss branch writes both coefficient[0] and coefficient[1]. A
zero-mix call leaves the negative sentinel untouched; a later active call
still takes the miss. A NaN square never admits a hit. The cache is local and
unaliased, so there is no observer between its two stores. Add a direct helper
test with a poisoned second coefficient and negative first coefficient, and
preserve the existing poison-pointer zero-mix tests.

## Actual engine and source gates

After the predicate test, draft the minimal revision and cumulative patch,
pin all identities, and compare against both the original cache candidate
and phase-floor271f4960 using complete033e definitions and actual source
translation units. Keep the already-passing9599712-byte extended trace and
ordinary9116528-byte trace as immutable reference artifacts. Preserve52 added
cases, both owners, worker modes, aliases, fixed current width unequal to
target, n0/1/2/16/32/257, moving controls, bypasses and edits between calls.

The original16→1 exp witness remains required. Repeat the public/raw108-byte
state and direct-cache oracles using unchanged actual shared-unit source;
poison the second cache float before each first use. Adapt only the overlap
mutation's source location to the compact predicate and keep its real
output-state alias rejection. All four original mutation controls must still
fail normally. Preserve failed attempts instead of changing gates.

This grant is host-only. Release compute after the proof. Native fit,
placement, frames/ABI, linked numerical parity and full-scene timing remain
separate gates; no claimed byte saving can precede the next actual build.
