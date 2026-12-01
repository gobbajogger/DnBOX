# One-attribute size experiment

The first generic batch native build did not fit: Elite overflowed XIP by 208 bytes. The failed source and all original failure evidence remain unchanged. Map attribution is:

| Section | Original | Batch | Growth |
|---|---:|---:|---:|
| Generic kernel body | 2,660 | 2,878 | 218 bytes |
| Main renderer | 4,626 | 4,716 | 90 bytes |
| Worker renderer | 414 | 478 | 64 bytes |
| Total changed text | | | **372 bytes** |

The image grew 364 bytes, with a net -8-byte layout/alignment difference. No other text input section changes size. The final failed application ELF and LTO machine object are absent; no batch stack-frame size was inferred from the retained LLVM bitcode.

This revision adds **only `minsize` to the existing noinline generic batch function**. Removing that exact addition restores prior host-proven source `d2683b3a11b71a2c1ba91eb9ddf910365b64f36282c36eee40614cde1dc5cae9` byte-for-byte. There are no arithmetic, control-flow-source, call-site, predicate or state changes.

- Revised source SHA-256: `cd546b4cbbdbe83aca5212aad61d760bae93d284e4d2bde72504055771e2d84b`.
- `revision.patch`, against the failed batching source: `551eb28375626228dcd8aba1a5c92b1759fe63656df7cde4b0f8a089b04e054d`.
- `candidate.patch`, cumulative against compact shape source `038a617b`: `e08e180a6543032c731555a1015eee0456f6166c25cf1e9c32cb65ed3615125c`.

The earlier batch host receipt, SHA-256 `dd486f22d6e7d854329e641bb573f592914d662b8cbab4e116c25e1b6f03f586`, records exact 9,623,328-byte equivalence and a six-to-one entry-count witness. The parent directed that this large host corpus not be repeated for the unchanged C operations. That prior result does not prove the native compiler's new code generation.

**No compiler, test or guest has run for this revised source.** The expected size reduction is a hypothesis. It must save at least 208 bytes to fit its unchanged base, and could introduce branches, spills or outlined helpers. Native fit, complete closure audit, actual function/frame inspection, linked sound/state equivalence and full-arrangement timing are required. A smaller binary can still run slower and undo batching's potential benefit. The independent phase-floor experiment is not included.
