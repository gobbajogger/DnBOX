# Shared-control placement guard: focused proof plan

Status: authored before the guarded source revision; execution is withheld until root grants a window.

## Problem and boundary

The shared candidate `7825da6971152576656eee6f19898c1abe8c1d1cb2fe16ff5702abcd27a7cb8a` enables direct calls whenever OUTLINE_KR and STEADY_VOICE are true. Native `S1_GENERIC_CODE` in `s1u.h` only places that helper in the copied SRAM island when SETUP_SRAM is true and `DNBOX_S1_GENERIC_XIP` is undefined. INLINE_DISPATCH is additionally required to keep the generic caller in its explicitly placed leaf. The prepared wrapper is separately copied, so a direct relative call can leave the copied closure in excluded layouts.

Use one `S1C_SHARED_CONTROLS` macro. Sharing requires the original outline/steady flags and, on PI32, SETUP_SRAM, an undefined GENERIC_XIP macro and INLINE_DISPATCH. Non-PI32 hosts keep the original shared selection under outline/steady. Native GENERIC_XIP defined to zero is excluded as well as defined to one, matching the actual section macro. Preserve the original inline prepared and generic calls when sharing is excluded.

This changes only compile-time selection. Preserve the original tested candidate, its host/native evidence and all retained/root worktrees. The new private directory contains old candidate, original FMAC reference, guarded candidate and both incremental and FMAC-relative patches.

## Test-first fixtures

`check-selection.py` extracts the actual control declaration, mode decode, prepared call and generic dispatch directives from each source. It also extracts the actual S1_GENERIC_CODE conditional from the pinned `s1u.h`. It substitutes a tiny empty arithmetic body and a typed dispatch wrapper solely to make selection syntax-checkable with the host compiler. No replacement guard logic is embedded in the extracted source.

The expected result is independently stated in the test driver: OUTLINE && STEADY && (host || (SETUP && GENERIC_XIP absent && INLINE)). The matrix covers all 96 combinations of host/native, outline, steady, setup, inline dispatch and GENERIC_XIP absent/0/1.

For every row:

1. Preprocess the actual guarded fragments and count the shared declaration plus two call sites: three occurrences if admitted, zero otherwise.
2. Check the selected shared helper's native SRAM section when admitted on PI32.
3. Syntax-check the selected typed fragments with implicit-declaration errors enabled, ensuring callers name the selected definition.
4. Compare whitespace-normalized preprocessed tokens with the old shared candidate when sharing is admitted, or with original retained FMAC when excluded. This includes the original prepared wrapper call and generic fallback.

The old candidate is a negative control for four excluded native cases: SETUP_SRAM off, INLINE_DISPATCH off, GENERIC_XIP=0 and GENERIC_XIP=1. It must be rejected specifically because it still selects the shared helper. A compile failure is not a substitute for this named rejection.

Separately load production flags from `recovery-runtime/nightly-direct-flags.txt`, pinned SHA-256 `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc`, and define native PI32. The guarded and old candidates must select sharing and produce identical preprocessed declaration/call fragments under these actual flags. The common arithmetic body and prepared postlude are compared directly as unchanged source. Original mono/filter captures before envelopes are also compared directly.

Finally preprocess the complete old and new sources with the host preprocessor: once using the pinned default native command's define/include inputs with explicit PI32, and once with the prior host proof's inputs. Compare the full whitespace-normalized selected translation units. This directly checks that default arithmetic and call paths remain identical, without rerunning the large PCM corpus. It is a selected-source identity proof, not a native compiler or linker check.

## Limits and follow-up

This is a focused preprocessing and syntax-selection proof. It does not compile or link complete alternate native images, execute native instructions, prove every flag dependency valid, or measure timing. Some alternate settings are independently forbidden by existing late-fold or prepared-block checks. Do not describe the matrix as proving those images build.

The previous host PCM/state/arena proof remains tied to source 7825da69. The revision has no changed arithmetic; an unchanged selected host body/call path will establish the relationship to that proof, while native default output and final adoption gates remain with root/BM/DSP. Preserve failures and receipts rather than overwriting them.
