# Phaser exactness plan — written before candidate source

Status: **planned; no candidate test, compiler, or guest has run**. The native build window belongs to the benchmark agent. Request the root agent's execution window before running any test below.

## Frozen reference and scope

- Reference source: Git commit `f4dc922ec54f675852b015ada0fe6500136b743e` in `placement-native-source`.
- Mutable production path for both independent candidates: `firmware/src/dsp/s1c/s1u.c` only.
- Keep the shape agent's `s1c.c` changes separate. Do not infer integrated equivalence or speed from a standalone result.
- Exact native flags remain the existing `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc` flag file. No memory budgets, effect settings, sample rates, or workload gates may be relaxed.
- Compare against actual frozen source compiled as a separate implementation. Do not recreate its recurrence in the oracle.

## Candidates, tested independently first

1. **Shared stereo coefficients:** evaluate the original `expf(-3.14159f * width / sr)`, `g * g`, and `-2.0f * g` once per nonzero-mix stereo call. Leave both channel recurrences, left/right input read order, phase advance, and final mix stores unchanged.
2. **Guarded phaser-stage cosine:** only under `S1C_FASTMATH`, admit a narrow positive-normal binary32 angle interval whose original range reduction is exactly zero and whose post-shift angle cannot enter the cosine fold. Call the existing `fm_sin_pi` polynomial with the exact existing addition. All other bit patterns call the original `cosf` mapping. Non-fastmath builds continue using libm unchanged.

An eventual composition must be checked separately against the same frozen reference after both independent gates pass.

## Gate A — frozen-source and configuration checks

Before compilation, record the reference commit and full SHA-256 identities of `s1u.c`, `s1u.h`, `fastmath.h`, `fm_mac.h`, generated configuration, exact flags, driver, and each candidate patch/source. Verify that all unmodified shared units are byte-identical to the baseline. Require that each patch affects only `s1u.c`.

Build independent reference/candidate host copies with the actual release feature definitions, `S1C_FASTMATH`, `X0X_HOST`, and `-ffp-contract=off`. Also build a plain libm configuration. Do not use unsafe floating-point flags. Record the actual compiler command, not just an intended command. A later native probe must use the pinned R3 compiler and unchanged production flags.

## Gate B — public stereo-phaser behavior

Call the real baseline and candidate `s1u_phaser_run` functions, preserving identical input bit patterns and state bytes. Compare both output words, every byte of `s1u_phaser`, and red zones after **each call**. No pointer fields or state words are excluded.

Cover:

- All-zero and deterministic nonzero histories, both feedback signs, positive/negative input, all meaningful quadrature phases and wrap boundaries, long ring-down sequences, and abrupt parameter edits.
- `pm` at `+0`, `-0`, tiny positive/negative, ordinary wet mixes, one, above one, and NaN where the reference call itself remains defined.
- Sample rates 8,000, 22,050, 44,100, 48,000, 96,000, and 192,000; width/rate/feedback endpoints and adjacent binary32 words; both sign-zero forms where meaningful.
- A run with asymmetric histories and inputs so accidentally sharing either channel's recurrence, input, output, or LFO value fails.
- Distinct `l`/`r`, `l == r`, and legal float aliases into `p->ph`, both `p->out` words, and recurrence cells. Preserve one alias topology in both reference and candidate arenas. The second channel's input is read after the first channel call, and final output stores remain left then right.
- `pm == +0` and `pm == -0` with exceptional controls and poisoned state: return before any arithmetic or dereference, leaving all bytes unchanged. Include null `p`, `l`, and `r` in the zero-mix case, which the original early return permits.

Raw exceptional-control checks must distinguish defined reference behavior from inherited unsupported behavior. `fastmath.h` explicitly excludes NaN inputs and its floor helper converts float to integer. Do not claim NaN/Inf-active-path safety or UBSan cleanliness where the original implementation already has an invalid conversion. Preserve the original fallback and report any such reference limitation separately. Defined active cases such as infinite width with otherwise valid phase/rate/sample-rate must still be compared. No normalization or new clamping may be introduced to make a test pass.

## Gate C — cosine primitive and guarded-domain witness

For candidate 2, compare the actual new helper against the original `fm_cosf`, with no substituted approximation.

- Enumerate every binary32 word in the chosen admitted positive-normal interval. For the proposed `[2^-6, 1]` guard this is **50,331,649 words**, from `0x3c800000` through `0x3f800000` inclusive. Compare exact output words and record a rolling output hash and case count.
- Verify the guard boundaries and neighboring words explicitly. Cover ordinary finite values on both sides and negative values, including `+0`, `-0`, and subnormals in the defined reference domain.
- Witness guard rejection for every exponent/sign class, representative NaN payloads, and both infinities without executing an unsupported original NaN-to-integer path. A rejected exceptional value must reach the unchanged fallback; it must never be admitted to the shortcut.
- On a directed stereo run, record real shortcut hits and fallbacks in temporary instrumented copies only. Exercise both channel stage-angle paths. Do not add counters to production source.
- Native focused checks must cover the admitted endpoints, representative mantissas, the stage angles generated by the actual #660/#893 parameter words, and fallback boundaries. This is separate from the host whole-interval proof.

## Gate D — meaningful negative controls

Run the positive oracle first. Then require normal-completing failures for these temporary mutants:

- Coefficient candidate: derive the shared coefficient from `width + 1.0f` or reuse one channel's feedback state. The asymmetric public-function cases must detect output/state divergence.
- Cosine candidate: extend the fast guard to include an angle beyond the original zero-reduction/fold range while retaining the unadjusted polynomial input. Directed boundary cases must detect the mismatch.
- Preserve the exact failing case and reason. A crash or compile failure is not a useful negative-control pass.

## Gate E — full engine, fit, closure, and matched performance

Only after the focused gates pass, compare complete engine render/state/buffers against the frozen baseline with phaser-active programs, sustained six-voice controls, release/decay, live width/rate/mix edits, and both owners. Compare standalone candidates and the chosen composition separately. Existing full-bank coverage may be reused only if it names the exact candidate bytes and reference.

Compile Elite and Pro sequentially when the root grants the window. Record exact source identities, image sizes and maps; preserve all permanent/lease relative-transfer, idle-entry, pool, and full-ring audits. The frozen placement Elite has **412 bytes of XIP headroom** and **1,060 bytes of permanent headroom**. Root's newly linked shape candidate consumes 288 bytes, leaving only **124 bytes of XIP** and **772 bytes of permanent SRAM** in that composition. These are separate source identities. A source estimate is not a fit result. Reject overflow or an escaped direct transfer; do not change budgets or flags.

Candidate 2 uses one outlined `FM1_RENDER_CODE(phaser_stage_cos)` helper instead of replicating its guard at the four stage sites. The frozen linker already collects `.text.render_permanent.*`. Require the actual new helper to lie within the permanent load interval, and require its direct `fm_sin_pi` / original cosine fallback transfers to stay in that same interval. Run the full independent relative-transfer audit; do not merely check the helper's symbol or suppress an escaped-call failure. The original zero-delta XIP fallback and copied permanent entry must both remain valid.

After root approval, the benchmark agent runs the matched strict #660 owner-B and wet #893 owner-A scenes using the same frozen workload/parameter words. Host elapsed time and primitive native instruction savings are diagnostic only. Keep a candidate only on the actual correctness, fit, and scene evidence; retain guard/tail/clock/peak/DMA failures without relabeling them as passes.

## Current result

No tests executed. No new performance, equivalence, native fit, or physical-hardware result is claimed by this source-only preparation.
