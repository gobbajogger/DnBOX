# Phaser coefficient cache host results

## Verdict and identity

**HOST_EXACTNESS_PASS_NATIVE_UNMEASURED.** The first execution completed all
prepared gates. No compiler or fixture repair was needed. The only nonzero
returns were the intended baseline cost rejection and three mutation-control
rejections. No native build, linked probe or full firmware guest ran here.

Reference: `271f496044bbb7162da0dc0b20111c51a4375a7c`.

| Input | SHA-256 |
| --- | --- |
| Patch | `ee3258e2cc3eee35562d58ce777cf70dfafea512b2a8790a9f111ac17f3cf7c8` |
| Candidate s1c.c | `a6ba9f5e2ea7e2cc8f525e5ca2d3766d1e423dc0c0a51ad7e3ca688331229847` |
| Candidate s1u.c | `1af516d7d065bd8e16105f83b1d152c1690ced4b21f4a8e25b1648d4501afb2d` |
| Candidate s1u.h | `331bd528c5eb7cfcfb02ae664c370a9561d84d101777d846225b09b0b0c6e463` |
| Native definition file | `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc` |
| Host receipt | `c6f0ad7bac0116e96424dbee93428c6ff7d2d6842555aab317ec6db7819610c2` |

Receipt: `host-verification-01/receipt.json`. It records the actual compiler,
commands, complete native DSP definitions, pinned translation units and
headers, source-only counter insertion, return codes and output hashes.
All floating-point host builds use `-fno-fast-math -ffp-contract=off`.

## Actual-engine evidence

The baseline16-frame cost witness executed16 coefficient exponentials and
returned10 against the requested one-call criterion. The candidate executed1
and returned0. This counts the real shared-unit coefficient expression;
it is not a native instruction or callback measurement.

The complete extended engine traces are byte-identical:

- **9599712 bytes**, SHA-256
  `c97871996fd088d39e426a191277c145cb78ead197c91d59696b22ee0e29ee19`.
- Both ordinary, uninstrumented inherited traces retain **9116528 bytes**,
  SHA-256 `1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663`.
- The ordinary trace equals the complete inherited prefix of the extended
  counted trace, checking that the exp counter did not alter observed state.

The inherited corpus includes906 factory entries plus INIT,17 frames each,
both owners, live note/control transitions, full/partial/no/declined worker
publication, output aliases, envelope progression and delay retiming.
Fifty-two additional cases check both owners with fixed current widths
unequal to targets, all five worker modes, n0/1/2/16/32/257, channel overlap,
output spans starting at current PHW, moving width/rate/mix, signed-zero mix,
unused NaN width and edits/sample-rate changes between render calls.

The actual candidate exp count remains32 for moving-control32-frame calls,
2 for the two-frame output-state aliases,257 for the oversized call and0 for
all zero-mix cases. Eligible16-frame blocks use1, including after edits.
Every case's count and expected value are recorded in the counted logs.

## Independent shared-unit evidence

The existing public phaser oracle compares the original public signature,
all108 phaser-state bytes, surrounding canaries and output storage across
all10 alias layouts. Each math configuration passed:

| Comparison | Paired cases / frames | Compared bytes |
| --- | ---: | ---: |
| Public API, fastmath | 223282 cases | 33045736 |
| Public API, host libm | 223282 cases | 33045736 |
| Optional cache, fastmath | 1280 blocks /40960 frames | 6062080 |
| Optional cache, host libm | 1280 blocks /40960 frames | 6062080 |

Each public corpus includes192000 trajectory cases and reports1024 idle
cases plus2048 null-pointer bypass invocations. Each optional-cache corpus
requires32 baseline exp evaluations versus1 candidate evaluation for every
32-frame constant-width block. Width, rate, sample rate and alias layout
vary between blocks; each block receives fresh caller-local cache storage.
Four additional cached-ABI invocations per math family use positive/negative
zero mix with poisoned state/channel/cache pointers and unused exceptional
controls. They return without evaluating the coefficient expression.

These are equivalence comparisons within each math configuration. They do
not assert that host libm produces the same output as the firmware fastmath.
The unit libraries were built with undefined-behavior and float-cast-overflow
sanitizers. The active corpus remains within the baseline supported domain.

## Mutation-control evidence

| Mutation | Detection | First differing trace byte |
| --- | --- | ---: |
| Substitute target width on cache use | Completes normally; exact trace comparison rejects | 9116528 |
| Reuse while controls move | Normal return10 at1 exp versus expected32; DSP bytes also differ | 9265204 |
| Omit output-state overlap admission | Normal return10 at1 exp versus expected2; DSP bytes also differ | 9191908 |
| Evaluate exp before zero-mix bypass | Normal return10 at16 exp versus expected0, with finite inputs | None required |

The bypass mutation is a work/early-return witness: its finite-input PCM and
state prefix stays identical, so it is not presented as a numerical mismatch.
The passing candidate separately exercises the poison-pointer bypass cases.
No mutant was credited because it failed compilation, crashed or hit an
unsupported active conversion.

## Limits and remaining gates

The host engine oracle normalizes its documented pointer fields and models
workers synchronously. Factory coverage is a short smoke, not sustained
rendering of every preset. Shared-unit comparisons retain every phaser-state
byte. Host compiler warnings concern existing `minsize` and `always_inline`
attributes; native code generation and placement still require separate proof.

The candidate still needs both model builds, copied-code closure checks,
native ABI/body/frame inspection and actual-linked state/audio comparison.
Only then can the same strict full-arrangement scenes establish timing.
Current source-space headroom is small; this host pass does not establish
that the ninth argument, wrapper and overlap guards fit. No FMAC rebase was
included, and no performance improvement is claimed.
