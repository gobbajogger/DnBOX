# Compact admission host proof

## Verdict

**HOST_EXACTNESS_PASS_NATIVE_UNMEASURED.** The first actual-engine execution
passed all gates without changing source or repairing a fixture. Only the
deliberately wrong interval/engine mutations and the original16-call cost
witness returned their expected rejection codes. The compute window was
released afterward; no native build, probe or full guest ran here.

| Receipt | SHA-256 |
| --- | --- |
| Direct shifted-distance interval proof | `737c298dbb940450d921d9e10785de874c1d0d18c2d70e92bdaa81a30001b06d` |
| Shared-origin interval proof used by production | `44a11ccaa519d925838b4636deb4abb940a608d5fb1044d944df9d67e4428fb8` |
| Actual-engine and shared-unit proof | `1a7742a40d893078de140b718adc127e0cbdf013a1efd035b2d713f0f63371ee` |

The receipts are respectively in `interval-verification-01/`,
`interval-shared-base-verification-01/` and `host-verification-01/`.

## Integer interval proof

Each formulation passed the same6696040-case matrix against an independent
widened endpoint oracle and the previous two-distance predicate:

| Address arithmetic | Cases | Wrapped subtractions | Overlaps | Adjacent spans |
| --- | ---: | ---: | ---: | ---: |
| Exhaustive8-bit model | 3928288 | 1967960 | 269920 | 30528 |
| Actual32-bit unsigned | 1383876 | 638130 | 224320 | 81221 |
| Actual64-bit unsigned | 1383876 | 637521 | 224319 | 81221 |

The32/64-bit sets cover every admitted frame count, multiple engine-object
sizes, starts near zero/half-range/address limit, containment, both adjacency
boundaries, one-byte overlaps and one million deterministic random cases per
width. The admitted frame predicate also matches1–256 exactly for the tested
zero/small/high uint32 boundaries. Both oracles use undefined-behavior
sanitization and build with all enabled warnings treated as errors.

Three mutations returned normal mismatch code3 in each run: using L instead
of L−1 as padding, replacing the inclusive disjoint comparison with a strict
comparison, and failing to wrap a32-bit addition at32 bits. The last mutant
incorrectly admitted a span starting at address0 and covering a state byte
at address1; the independent reference and old predicate rejected it.

These two runs test equivalent expression forms on the same case matrix;
they are not described as twice as many unique interval scenarios.

## Fresh three-way actual-engine comparison

Phase-floor271f4960, original cache sourcea6ba9f5e and compact source0508df3e
were separately compiled with pinned real translation units, headers,
complete033e production DSP definitions, `-fno-fast-math` and
`-ffp-contract=off`. Every extended trace is **9599712 bytes**, SHA-256
`c97871996fd088d39e426a191277c145cb78ead197c91d59696b22ee0e29ee19`.
It also equals the previously retained original-cache trace.

Ordinary uninstrumented phase-floor and compact traces each retain
**9116528 bytes**, SHA-256
`1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663`.
They match the corresponding prefix of the counted extended trace.

The original baseline cost witness still fails with16 coefficient exp calls
against target1; the compact candidate passes with1. All52 added cases and
their exact call-count gates pass. These include both owners, every worker
mode, fixed current widths unequal to targets, n0/1/2/16/32/257, moving width/
rate/mix, channel overlap, output planes overlapping PHW, zero mix with unused
NaN width, and sample-rate/control edits between calls.

The original wrong-target, moving-control, overlap-omission and pre-bypass
work mutations are all rejected normally. The bypass mutation remains a
work-count witness with an unchanged finite-input DSP prefix, not a claimed
numerical mismatch. The overlap mutation was adapted only to the new
predicate's source location; its real two-frame engine alias still differs.

## Shared-unit and cache initialization evidence

The shared-unit source and header are byte-identical to the original cache
candidate. Fastmath and host-libm each passed223282 paired public cases,
33045736 compared bytes and all10 alias layouts, retaining every byte of
the108-byte phaser state. Each direct cache oracle passed1280 blocks,
40960 active frames and6062080 compared bytes with32→1 actual host exp calls
per block.

Before each block's first active call, the second cache float contains a raw
NaN sentinel. Two signed-zero mix calls receive unused exceptional controls
and must leave the whole phaser/audio arena and both cache words unchanged,
with zero exp calls. This adds2560 paired priming bypasses per math family.
Subsequent active frames still match the baseline exactly, confirming that
the first miss overwrites the poisoned second value before using it. Four
separate poison-pointer cached-ABI bypass invocations per family also pass.

## Limits

The host engine still normalizes its documented pointer fields and uses
synchronous workers. The factory corpus is906 entries plus INIT at17 frames
each, followed by directed cases; it is not sustained coverage of every
preset. Public/shared-unit comparisons retain complete raw phaser state.
Fastmath and libm are independently compared within each configuration,
without claiming equality between their different math implementations.

The source proof establishes why a second-float initialization is unnecessary
on this caller path; the poisoned-memory test supports that argument. It is
not a general memory-sanitizer qualification. Actual native code size, stack,
placement and scheduling are unmeasured here. No clock, voice, effect, tail,
delay-ring, DMA or guard criterion changed.
