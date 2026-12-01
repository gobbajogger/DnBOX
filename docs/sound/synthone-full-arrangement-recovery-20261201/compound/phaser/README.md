# Two independent exact-phaser proposals

**Status: host differential checks passed; native fit and performance remain unmeasured.** Both proposals are based on `f4dc922ec54f675852b015ada0fe6500136b743e` and change only `firmware/src/dsp/s1c/s1u.c`. The test plan was written before the candidate files. See [HOST-RESULTS.md](HOST-RESULTS.md) and `host-verification-02/receipt.json` for the completed host checks, exact commands, source identities, and coverage limits.

The coefficient-only, cosine-only, and combined phaser sources passed the independent public-function oracle. The combined phaser source plus exact compact shape source `038a617b…` also matched the frozen f4dc engine trace. These results establish the tested host cases; they do not establish native equivalence, image fit, callback timing, or physical qualification.

## Files and identities

| Proposal | Patch | Full proposed `s1u.c` SHA-256 |
|---|---|---|
| 1: shared stereo coefficients | `coefficients/candidate.patch` | `171abf6a5da1c553337c86940c584673b4d68004089ffbf6a3a33dcbd6207da8` |
| 2: guarded stage cosine | `cosine/candidate.patch` | `a890de613031cecd05b5a08ea2309498ab6c9423b29f74268522e2f70722c89e` |
| Tested composition | `composed-preview/s1u.c` | `8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f` |

Frozen baseline `s1u.c`: `33278c40a568181546e2e7bcf311f58628806c4d2b879f0851403384f2d84aca`. `preparation.json` retains the historical source-only status, patch hashes, generator/test-plan hashes, and frozen shared-source identities. It has not been relabeled as a test receipt. `prepare_candidates.py` reproduces the source extraction and independent diffs. Its check that the two text transformations commute is source bookkeeping, not a behavioral test.

## Why investigate this path

The completed placement diagnostic assigns `phaser_ch` **2.487%** and `s1u_phaser_run` **0.704%** of CPU0's weighted span, before shared math callees. The old native channel helper calls cosine four times and exponential once; a stereo sample calls it twice. The actual full-shot workload was verified but its final guard was active and tails were shed. These profile shares identify work to investigate; they do not predict callback savings or qualify a full-tail deadline.

Profile receipt: `recovery-runtime/diagnostics/placement-fixed-p660-owner-b-6000-6500ms-8s/analysis/profile-analysis.json` in the parent workspace. Source-bound profile ELF: `509951f7a92a0fff3cd55b0fda8bbc13987ffdaf89d9536ade1930755c7933c7`.

## Proposal 1: compute the same coefficients once for the stereo pair

The original `phaser_ch` calculates:

```c
float g = expf(-3.14159f * width / sr);
float f4 = g * g;
float f5 = -2.0f * g;
```

Both calls receive the same by-value `width` and `sr`. No channel state participates in these expressions. The proposed public function calculates these exact expressions once, after the existing zero-mix return, LFO reads, phase advance, and phase wrap. It passes `f4` and `f5` to both channel calls.

The channel's frequency expression, all four cosine arguments, every multiply/add/subtract in the recurrence, history-store order, feedback assignment, phase update, and final mix expressions are unchanged. The first channel call still completes before the second input is read; final output stores remain left then right. There is no `restrict`, input prefetch, history copy, new state, or layout change. This preserves the source ordering required for `l == r` and legal float aliases into the phaser object; the planned oracle must still verify those cases.

`pm == +0` and `pm == -0` still return before any dereference or arithmetic. Width/sample-rate arguments are not clamped or normalized. Exceptional active inputs follow the existing helper behavior. In particular, `fastmath.h` explicitly excludes NaN inputs and `fm_floorf` contains a float-to-integer conversion: this patch does not establish new safety for already unsupported active paths. Defined exceptional cases and zero-mix raw inputs remain part of the test plan.

The exactness argument concerns DSP outputs/state under the existing deterministic binary32 helpers. It does not claim equivalence of observations that count libm calls or trap on individual floating-point operations. The reviewed DSP path has no such observer. Native and host tests must still establish the actual output/state bits, including signed zero and relevant NaN payload behavior in defined calls.

### Source and ABI hazards

The helper now takes eight scalar/pointer arguments rather than seven. Moving pure operations into the caller changes register pressure and stack argument traffic. It can save work while increasing code size, or offset some speed benefit through spills. The compiler may have scheduled the original `g*g` / `-2*g` late; that scheduling is not itself a semantic dependency. The actual R3 body and public call sites must be inspected after compilation.

## Proposal 2: bounded cosine with the original polynomial

The new local `phaser_stage_cos` is used only for the four stage cosines. The quadrature `sinf(p->ph)` / `cosf(p->ph)` calls remain unchanged. Under `S1C_FASTMATH`, the helper reads the angle's binary32 word and admits exactly:

```text
0x3c800000 <= bits <= 0x3f800000
1/64      <= angle <= 1
```

The source uses unsigned subtraction and a single interval comparison. Unsigned wraparound rejects values below the lower endpoint; all words above the upper endpoint also reject. Consequently every zero, subnormal, negative value, NaN payload, and infinity reaches the unchanged `cosf(angle)` fallback. The guard itself performs no floating-point conversion or arithmetic on these rejected bit patterns.

For each admitted angle:

1. The exact frozen `fm_wrap_pi` first computes `fm_mac_add(0.5f, angle, 1.0f / FM_TWO_PI)`. The positive reciprocal is less than `1/4`. With `angle` in `[1/64, 1]`, the rounded result remains in `[0.5, 0.75]`, safely below one. Its `fm_floorf` result is **positive zero**.
2. Each of the original three `fm_mac_sub` reductions multiplies that positive zero by a finite positive constant and subtracts positive zero from a positive normal angle. Each intermediate is exactly the original angle. This holds both for the non-fused C helpers and the native two-rounding multiply/subtract operation used by this firmware.
3. The original cosine then computes `angle + 0.5f * FM_PI`. The proposed helper uses that identical expression. Its maximum is about 2.571, with ample distance below `FM_PI`, so the original `if (r >= FM_PI)` fold does not execute.
4. Both paths call **the same `fm_sin_pi`** on the same binary32 argument. No coefficient, polynomial, arithmetic order, or approximation is introduced.

The normal 44.1 kHz phaser stage angles are expected inside this interval for the supported LFO range; the guard does not rely on that expectation for correctness. Other sample rates, malformed state, or unusual controls may simply take the original path. No broader input-domain guarantee is inferred from the guard.

Without `S1C_FASTMATH`, `phaser_stage_cos` is a preprocessor alias for the original `cosf`, so the libm path does not receive a new math implementation.

### Placement and size hazards

One outlined helper is used instead of four inlined guard/fallback copies. `FM1_RENDER_CODE(phaser_stage_cos)` binds it to `.text.render_permanent.phaser_stage_cos`; the exact f4dc linker already collects `.text.render_permanent.*`. `phaser_ch`, `fm_sin_pi`, and the original `fm_cosf` closure are already in the permanent island. This avoids introducing a direct copied-code call to an unrelocated XIP helper.

The later audit must verify the actual helper and every relative transfer, including the original fallback. This proposal adds no linker or audit-policy changes and must not be used to suppress an audit failure. Zero hot delta still uses the linked XIP addresses for the entire island; the nonzero-delta copy must remain closed.

The baseline functions occupy 362 bytes (`phaser_ch`), 188 (`s1u_phaser_run`), 42 (`fm_cosf`), 56 (`fm_wrap_pi`), and 74 (`fm_sin_pi`). Those are existing linked sizes, not candidate estimates. Proposal 2 adds a bit-range guard, one constant/add path and one fallback around calls to existing outlined helpers. A rough instruction-count estimate is **40–80 added bytes** for its outlined helper, before compiler spill, inlining, alignment, and layout effects. It is not a measured bound. Proposal 1's net size change is **unknown**: the removed helper calculation reappears once in its caller and the ABI changes.

The frozen placement has 412 bytes of Elite XIP headroom and 1,060 bytes of permanent headroom. Root reports the shape candidate consumes 288 bytes, leaving **124 bytes of Elite XIP and 772 bytes of permanent SRAM** in that composition. The phaser changes therefore need a real fit check. Any polynomial duplication, extra spills, or alignment growth could exhaust the remaining flash. No budget, pool reserve, or delay-ring size may change.

## Next verification step

The authorized host window is complete and released. The next gates in `TEST-PLAN.md` are native focused proof, actual image fit and full relative-transfer/idle closure audits, followed by independently measured scene pairs under root coordination. The compact-only native image has 204 bytes of Elite XIP headroom and 848 bytes of permanent headroom; the added phaser code still needs an actual fit check. Preserve the distinct individual and combined source identities.

To regenerate this source-only preparation from the existing frozen Git object:

```sh
python3 -B phaser-recovery/prepare_candidates.py --source placement-native-source
```

This command only extracts source and writes proposals/metadata. It invokes no compiler, emulator, or behavioral test.
