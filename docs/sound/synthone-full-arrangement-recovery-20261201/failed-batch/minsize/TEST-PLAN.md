# Generic batch minsize: source-only revision and test plan

The first native batch build failed before producing an application: clean source commit `5ae26d6264ca777c82f4d1b4c93bc6c2a171eee0`, Elite XIP overflow 208 bytes. Preserve its original map, logs, receipts and host proof. No audit or guest ran for that failed build.

## Measured cause

Comparing retained native maps with the compound base:

| Input section | Base bytes | Batch bytes | Delta |
|---|---:|---:|---:|
| Generic body | 2,660 | 2,878 | +218 |
| Main renderer | 4,626 | 4,716 | +90 |
| Worker renderer | 414 | 478 | +64 |
| All changed text sections | | | **+372** |

No other `.text` input section changes size. The reported final image growth is 364 bytes; layout/alignment therefore contributes a net -8 bytes. The body is the largest single contributor. At least 208 bytes (about 7.2% of its 2,878 bytes) must be recovered to fit the unchanged base. This is a required saving, not a prediction.

The failed linked ELF and temporary LTO machine object no longer exist. The retained `original/s1c.o` is LLVM bitcode (magic `4243c0de`), so this analysis does not establish the batch body's new native stack frame.

## One proposed revision

Add only `minsize` to the existing noinline generic batch function. Preserve the complete loop, scalar/sum/store modes, active/root predicates, call sites and all original DSP expressions. Do not create a second scalar kernel, remove controls, add caches, or change global build flags.

Code-generation hypothesis: a function-specific size preference may reduce duplicated control flow and instruction selection enough to fit, while keeping the measured source entry-count reduction. It may also introduce extra branches, increase stack spills, outline helpers outside the permanent closure, or undo timing gains. Size, closure, stack and timing are explicitly unknown.

## Verification plan

The original meaningful batch semantic and entry-count corpus remains available without weakened assertions. Its private instrumentation anchor was adapted before the attribute edit so it recognizes the function independently of the attribute spelling, but it has not run for this revision. The parent subsequently directed that the large host corpus not be repeated merely for an attribute that the host compiler may ignore.

Instead, pin the exact one-attribute diff to the previously host-proven source `d2683b3a`. Removing the added `minsize` attribute restores that source byte-for-byte. Its prior host receipt is `dd486f22d6e7d854329e641bb573f592914d662b8cbab4e116c25e1b6f03f586`: 9,623,328 PCM/state/arena/term bytes exact, four scalar negative-zero assertions valid on both sides, and six-to-one generic entry count. This is the unchanged C-operation relationship; it is not native proof for the new attribute.

Native compilation requires a separate serialized grant. Require both models' fit, complete closure audits, inspection of emitted helper calls and the single generic body, actual frame size and native sound/state proof. Only then compare matched full arrangements. Retain the failed first build and any revision failures. No compiler, test or guest has run for this revision during preparation.
