# Phase-floor independent host result

**Host PASS; native behavior, image fit and performance remain unmeasured.** The authorized sequential run exited zero, and the compute window was released immediately afterward. This task changed no production source, candidate source, patch, or flags. It invoked no target compiler or emulator.

## Exact source boundary

| Role | SHA-256 |
|---|---|
| Reference compact engine | `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76` |
| Phase-floor candidate | `36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1` |
| Frozen patch | `bf8138b120975d9b445d903504a5f6f1d08c2cfb08c4f647cb6237a463f235f6` |
| Identical combined phaser on both integration sides | `8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f` |
| Extra recipe flags | `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc` |
| Successful receipt | `e1515c8b3ec3dd3c43583830f9acd2ac196decfdf3fa9aea95726632749e205e` |

Shared headers and engine units were verified against Git source `f4dc922ec54f675852b015ada0fe6500136b743e`. Required base DSP definitions came from that image's recorded native unit command, in addition to the extra recipe flags. Actual preprocessor output confirms `PROBE_SPLIT 1` in both configurations and `PROBE_FLOOR 1` / `0` respectively. Every compiler command and every source identity is recorded in `../host-verification-02/receipt.json`; copies of the exact input and test sources are under that run's `inputs/` directory.

## Numeric and routing evidence

The oracle invokes actual `ph_inc` and `prepared_phase_inc` from separate DSOs containing the reference and candidate sources. It compares their final unsigned phase words. Floor checks use the actual old `fm_floorf` and existing host `fm_floor_whole`, without independently recreating either algorithm. Numeric executions are restricted to finite magnitude below `2^31`, plus the defined excluded `-2^31` value.

| Check | Flag enabled | Flag disabled |
|---|---:|---:|
| Numeric input cases | 21,643,037 | 21,643,037 |
| Exact actual phase-function comparisons | 43,286,074 | 43,286,074 |
| Floor output comparisons | 21,643,037 | 21,643,037 |
| Exhaustive signed `[0.5,1]` input words | 16,777,218 | 16,777,218 |
| Seeded raw finite input cases | 4,194,304 | 4,194,304 |
| Safe arbitrary raw-word routing cases | 1,065,005 | 1,065,005 |
| Ordinary versus instrumented witness cases | 5,088 | 5,088 |

The remaining numeric cases cover both signed zeros, subnormal/minimum-normal boundaries, integer neighbors, every admitted exponent with fixed and seeded mantissas, and magnitude boundary neighbors. With the flag enabled, four repeated occurrences of the same negative-zero input produced the expected **internal** floor difference: old floor `00000000`, whole floor `80000000`. All final phase words were identical. There were no other floor-bit differences. With the flag disabled, every tested floor bit and phase word matched directly. This does not claim exhaustive coverage of the complete admitted float domain.

Routing witnesses include finite out-of-range values, both infinities, and NaN payloads. The wrapper substitutes only the floor function names in a separate test translation unit. In safe mode, its spy records the raw input and immediately `longjmp`s before calling either floor helper or reaching the final integer conversion. Thus no unsupported baseline conversion was executed. The independent expected classifier decodes exponent/magnitude instead of copying the candidate's shifted-bit expression.

For the enabled generic path, safe routing observed 657,349 whole-floor admissions and 407,656 legacy fallbacks in the arbitrary-word corpus. The original generic path always entered the legacy helper. Both prepared paths had the same admission/fallback counts. With the flag disabled, reference and candidate retained identical generic and prepared routing, including the prepared path's existing floor-free interval.

## Source call-count witness

The separate counted wrappers delegate to the unchanged real helper on defined inputs, and their phase outputs were checked against the uninstrumented DSOs before accepting counts.

| Configuration and path | Legacy floor calls | Whole-floor calls |
|---|---:|---:|
| Enabled reference generic | 5,088 | 0 |
| Enabled candidate generic | 1 | 5,087 |
| Enabled reference prepared | 1 | 5,087 |
| Enabled candidate prepared | 1 | 5,087 |
| Disabled reference / candidate generic, each | 5,088 | 0 |
| Disabled reference / candidate prepared, each | 1,006 | 0 |

The single enabled fallback in this defined witness is `-2^31`. Counts establish the source-level routing change; they are not native instruction or callback-time measurements.

## Integration and negative controls

With each flag state, the compact reference plus combined phaser and phase-floor candidate plus that **same** combined phaser produced identical **9,116,528-byte** traces. All four traces have SHA-256 `1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663`. This changes only `s1c.c` between each pair.

Both negative controls failed normally with exit code 2 and a specific mismatch:

- Removing the Q32 left shift failed input `3e800000` (0.25): expected `3fffffc0`, actual `1fffffe0`.
- Widening the candidate guard to include the magnitude boundary failed safe routing at `4f000000` (+2^31): expected legacy route 1, actual whole-floor route 2. The spy stopped before conversion, including for this mutant.

The initial attempt `host-verification-01` stopped before any candidate comparison because its log recorder tried to parse a preprocessed C brace line as JSON. Its original partial receipt, snapshots, and `SETUP-FAILURE.json` are retained. The runner was corrected to recognize JSON object output, and the complete fresh attempt `host-verification-02` passed without changing any candidate or reference arithmetic.

## Independent source review and limits

No source-level arithmetic blocker was found. The guard admits exactly absolute values below `2^31`. For admitted values below magnitude `2^23`, integer truncation is exactly representable, and negative nonintegral inputs receive the same floor adjustment. Larger admitted binary32 values are already integers. The known negative-zero floor difference disappears in the unchanged final signed integer conversion. The original `2147483520.0f` scale is retained, including tiny negative inputs whose wrapped fraction rounds to one. Excluded values retain the original function, and `-2^31` remains a defined tested fallback. The flag-off source paths and tested behavior remain unchanged.

Primitive DSOs used GCC 14.2, strict non-fused arithmetic, and nonrecovering UBSan `undefined,float-cast-overflow`; no runtime sanitizer errors occurred. GCC emitted the retained firmware attribute warnings (`minsize` ignored and `always_inline` without `inline`), including the candidate's new inline request. These host warnings do not prove target inlining or placement. Actual R3 code generation, math semantics and closure audits remain required.

The host `fm_floor_whole` is the existing builtin-floor implementation; this is not a native `ftof (floor)` proof. The inherited engine integration is not sanitizer-instrumented, masks its documented pointer fields, renders 17 frames per 906 presets plus INIT, and models worker callbacks synchronously. It additionally exercises directed owners, worker recovery, envelopes and delay changes. It is not sustained full-bank, complete pointer-state, actual dual-core, or full-arrangement qualification. Host elapsed times are diagnostic only.

## Reproduction

From the workspace root, with the pinned source and external inputs present, the successful invocation was:

```sh
python3 -B phase-floor-recovery/host/verify.py \
  --source placement-native-source \
  --reference shape-compact-recovery/candidate/s1c.c \
  --candidate phase-floor-recovery/s1c.c \
  --patch phase-floor-recovery/candidate.patch \
  --phaser phaser-recovery/composed-preview/s1u.c \
  --flags recovery-runtime/placement-native/recovery-placement-fixed-elite/flags.txt \
  --native-commands recovery-runtime/placement-native/recovery-placement-fixed-elite/native.commands.jsonl \
  --engine-driver dsp-recovery/exercise.c \
  --pack dsp-recovery/factory.pack \
  --output phase-floor-recovery/host-verification-02
```

The runner refuses an existing output directory. Coordinate any future execution and choose a fresh output path; preserve the completed receipt. The successful input snapshots retain the required exact sources, recipe, selected native command and factory pack. The matching shared source/header checkout remains an explicit dependency.

Verify the frozen evidence without executing the test programs:

```sh
cd phase-floor-recovery
sha256sum -c HOST-SHA256SUMS
```
