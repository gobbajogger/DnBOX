# Compact phaser-cache admission

**Host proof passed. Native fit and timing remain separate gates.** The
original phaser-cache candidate exceeded the Elite linker limit by48 bytes,
plus the four CRC bytes required by packaging. Its source and evidence remain
unchanged in `phaser-cache-recovery/` and `recovery-runtime/phaser-cache-native/`.

This revision changes only the main renderer's cache admission and local
initialization. The shared phaser unit, public wrapper, header, all math,
output-state alias protection and frame bounds remain intact.

## Three changes

1. The main admission no longer reads PHMIX. The unchanged helper returns on
   either signed zero mix before reading cache or evaluating coefficients.
   A nonnull but unused local cache therefore triggers neither a coefficient
   calculation nor a cache read. Main admission's integer work can differ;
   its native cost remains unmeasured.
2. Only coefficient[0] is initialized to−1. The helper's first miss writes
   both floats before any cache hit can read the second. Bypass preserves the
   negative sentinel; a NaN square cannot admit a hit. The cache is local and
   cannot alias engine state or output storage.
3. Both output-span checks share a shifted state origin and one bound,
   replacing four distance comparisons with two. Frame admission remains
   `n-1u < 256u`, excluding zero and every call larger than256 frames.

The implementation computes `pad = n*sizeof(float)-1`,
`base = (uintptr_t)s-pad`, and `bound = sizeof(*s)+pad`, then admits an output
only when `(uintptr_t)out-base >= bound`. Calculations for excluded frame
counts remain defined unsigned arithmetic; short-circuit admission prevents
their bounds from enabling cache reuse.

## Why the overlap test is equivalent

Let the uintptr modulus be M, state length D, output length L and
d=(out−state) modulo M. Both objects have valid nonwrapping byte spans, and
D+L−1<M. The latter holds for the actual engine object and the bounded
1–256-frame calls on both32- and64-bit address domains.

The overlap distances are exactly `[0,D−1]` and `[M−(L−1),M−1]`.
Adding `pad=L−1` modulo M maps their union to `[0,D+pad−1]`.
Consequently disjointness is `(d+pad) mod M >= D+pad`.
Computing `out-(state-pad)` is the same unsigned value and permits both
outputs to share the adjusted origin. No pointer endpoint addition or
relational comparison between unrelated C pointers is introduced.

An output ending exactly at the state start maps to M−1 and passes. An output
starting exactly at the state end maps to the bound and passes. One-byte
overlap on either side maps below the bound and fails. Wrapped unsigned
subtraction/addition is part of the proof, not an exceptional fallback.

## Evidence and identities

`TEST-PLAN.md` and both integer-oracle runs precede the production revision.
The interval proof compares the old and new tests to widened linear endpoints,
which avoid address-width overflow. The actual32/64-bit operations, boundary
cases, exhaustive small-width matrix and three rejected mutations are retained.

The host engine runner freshly compiles phase-floor271f4960, the original
cache candidate and this compact revision. All three extended traces match
exactly. It keeps every original cost, alias, transition, worker and bypass
gate and adds poisoned second coefficients plus zero-mix calls before first
cache initialization. Detailed counts and receipt hashes are in
[HOST-RESULTS.md](HOST-RESULTS.md).

| Source | SHA-256 |
| --- | --- |
| Cumulative phase-floor patch | `66703d0cb92f345261bca4b0584d93841fcf7436916ba1192fad5d88ab967323` |
| Admission-only revision | `8a611dbf4224f55ed7d943633a061fa21f3406338905717e1340b7d36e117aaa` |
| Compact s1c.c | `0508df3ea54cb2cea59f210a181a570d091006d2a051be93dd654b3c4b4fc4b1` |
| Unchanged cache s1u.c | `1af516d7d065bd8e16105f83b1d152c1690ced4b21f4a8e25b1648d4501afb2d` |
| Unchanged cache s1u.h | `331bd528c5eb7cfcfb02ae664c370a9561d84d101777d846225b09b0b0c6e463` |

The revision applies to original cache commit
`f56bcc68de82700a6140bea8c577ab2138b62cca`. The cumulative patch applies to
phase-floor `271f496044bbb7162da0dc0b20111c51a4375a7c`. No FMAC composition is
included. Initial source-preparation status in `identities.json` remains a
record of that stage; the later host receipt supplies the completed verdict.

## Remaining gates

The objective is to recover at least52 packaged bytes without changing sound
or relaxing the original gates. This source change and host pass do not
establish that saving. Native linker layout, ABI/frame inspection, complete
copied-code closure, linked-native equivalence and strict full-arrangement
timing remain necessary. No native command ran during this host task.
