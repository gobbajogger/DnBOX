# Phaser host verification

**PASS for the tested host cases. Native fit, native arithmetic parity, full-scene timing, and physical qualification are not established by this receipt.** The exclusive host window finished and was released after `host-verification-02` exited zero. No native compiler or emulator was invoked by this verification.

## Frozen inputs and result

Reference Git source is `f4dc922ec54f675852b015ada0fe6500136b743e`. The recorded external recipe is SHA-256 `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc`; required base DSP definitions were extracted from that image's recorded `s1u.c` compile command. The receipt includes the complete actual host commands. The effective split is LOWER1 because `DNBOX_DIAG_SPLIT_LOWER=1` overrides the base `DNBOX_S1_SPLIT_START=2` token in the unchanged header.

| Input | SHA-256 |
|---|---|
| Frozen original `s1u.c` | `33278c40a568181546e2e7bcf311f58628806c4d2b879f0851403384f2d84aca` |
| Coefficients-only source | `171abf6a5da1c553337c86940c584673b4d68004089ffbf6a3a33dcbd6207da8` |
| Coefficients-only patch | `d2a2eda6a23be2edcd47a4dd783e04f4b22cf1ca04f56f7e1f1d5600f74e87c5` |
| Cosine-only source | `a890de613031cecd05b5a08ea2309498ab6c9423b29f74268522e2f70722c89e` |
| Cosine-only patch | `dc30b51db35cd59125c4b71b1e39c5044b520b9cd3440989f8d6e124727589bf` |
| Combined phaser source | `8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f` |
| Compact shape source used in integration | `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76` |
| Independent public-function oracle | `eaf7f3f42dcb497e935e30e33f898c37d2648a8004993189b0852c61933a03f2` |
| Runner used in successful execution | `af1efb2e03910ee8278439ce6371eb8705e0086cb1c0b439c9c1a361103db3a4` |

The baseline, each single candidate, and the composition were separate hidden-symbol DSOs. The oracle invokes the actual public phaser function and compares every byte of a 148-byte arena: the entire 108-byte phaser state, stereo samples, and red zones. It excludes no state words or NaN payload bits. The original source is the behavioral oracle; the harness does not reimplement its recurrence.

| Check | Verified result |
|---|---|
| Public fastmath matrix | 223,282 calls per variant, all three candidates exact; 99,137,208 compared bytes across candidate comparisons |
| Pointer aliases | Ten layouts, including distinct stereo, `l == r`, channel feedback/output fields, phase field, same history word, and cross-channel history |
| Zero-mix early return | 1,024 arbitrary poisoned-state/control calls per variant, both signed zeros, state untouched; 4,096 total null-state/null-output early returns across four variants |
| Stable and edited trajectories | Four 48,000-frame tracks per variant; 192,000 calls, changing rate/width/feedback/mix, input silence for later decay, distinct and aliased outputs |
| Bounded cosine | All **50,331,649** input words in `0x3c800000..0x3f800000` exact; plus 1,000,000 seeded defined raw inputs and 22 directed boundaries, **51,331,671** total |
| Actual cosine branch witness | Instrumented test copy, byte-equivalent public result: **1,525,424** guard hits and **64,144** original fallbacks |
| Non-fastmath fallback | Original and all three candidates compiled with the libm path: same 223,282-call matrix, exact outputs/state within that configuration |
| Compact-shape integration | Frozen f4dc engine + original `s1u.c` versus compact shape + combined phaser: **9,116,528 identical bytes**, SHA-256 `1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663` |

The fastmath public result FNV64 is `34dba563715a7e3e`; the independent libm result is `7429daf25f515f42`. These are two separately exact comparisons, not a claim that fastmath equals libm. The cosine sweep FNV64 is `d821fb8d4eaf7af7`. Public-function DSOs used GCC 14.2, `-O2 -fno-fast-math -ffp-contract=off`, and non-recovering UBSan `undefined,float-cast-overflow`; successful executions produced no sanitizer diagnostics. The integration executable uses the same strict arithmetic flags, but is not sanitizer-instrumented.

## Negative controls and setup history

Both mutants completed normally with exit code 2 and a concrete differential mismatch, after the baseline self-comparison passed:

- Sharing a coefficient calculated from `width + 1.0f` failed directed case 0 at arena word 6: expected `bc358494`, observed `bc35791a`.
- Widening the cosine guard beyond its proved interval failed directed angle `0x3fc90fdb` at case 14: expected negative zero `80000000`, observed positive zero `00000000`. This verifies signed-zero sensitivity.

`host-verification-01` remains a separate failed setup attempt. Its focused checks passed, then the engine reference failed compilation because the external recipe omitted base-profile split/fixed-control definitions. No integration comparison ran in that attempt. The successful fresh `host-verification-02` extracted those definitions from the actual recorded native unit command. Candidate source bytes were unchanged. No mismatch was hidden by changing the candidates or reference.

## Coverage limits and source argument

The standalone matrix covers finite phase/rate/width/feedback/sample-rate boundaries, signed zeros, defined exceptional single-call controls, and arbitrary raw controls on the early-return path. It deliberately does not invoke baseline active phase NaN/Inf, NaN width, or zero sample rate where existing fastmath float-to-int conversion can be undefined. The cosine guard preserves the original fallback for every rejected bit pattern, including NaN/Inf, but this is not a new promise that the original fallback is defined for those inputs. All admitted words are positive normal values; the unchanged reduction computes positive zero, leaves the angle exact, and the unchanged `angle + 0.5f * FM_PI` remains below the fold boundary. The same `fm_sin_pi` implementation and arithmetic order are used. The proof and individual patches are described in `README.md`.

The engine trace is a supplemental composition check: all 906 factory entries plus INIT receive 17 rendered frames, followed by directed owner/worker/envelope/delay cases. The inherited harness zeros its documented pointer fields before serialization and models worker callbacks synchronously. It is **not** a pointer-offset oracle, sustained 907-preset proof, actual dual-core scheduling test, or complete all-effects/full-arrangement qualification. Whole phaser state in the separate public oracle is compared without exclusions. Standalone phaser candidates were each covered by the public oracle; the engine comparison covers the chosen composition only.

Deduplicating a libm call can change observations that count calls or trap on individual floating-point operations. Such observations are outside the DSP output/state contract tested here. Host execution times are diagnostics and do not predict R3 callback savings. Native argument-register pressure, spills, exact target math, image fit, helper residency and relative-transfer closure still require the existing native gates.

## Exact successful command

Run from the workspace root, preserving the named frozen inputs and using a new output directory:

```sh
python3 -B phaser-recovery/verify.py \
  --source placement-native-source \
  --flags recovery-runtime/placement-native/recovery-placement-fixed-elite/flags.txt \
  --native-commands recovery-runtime/placement-native/recovery-placement-fixed-elite/native.commands.jsonl \
  --compact-source shape-compact-recovery/candidate/s1c.c \
  --engine-driver dsp-recovery/exercise.c \
  --pack dsp-recovery/factory.pack \
  --output phaser-recovery/host-verification-02
```

The successful output directory is immutable evidence; the runner refuses an existing directory. For another execution, change only the output path and coordinate the exclusive compute window. `host-verification-02/frozen-inputs/` preserves the runner, oracle, integration driver, compact engine, flags, and exact selected native command; the receipt retains the original locations and hashes. The required baseline Git object, matching shared source/header files, and factory pack remain explicit dependencies.

Verify this evidence snapshot without compiling or executing firmware:

```sh
cd phaser-recovery
sha256sum -c SHA256SUMS
```
