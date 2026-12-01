# Independent source review

Reviewed the gain feature against base `e7333f30f62628a4b11488e4b177bc8be3321eef`, then separately reviewed the compact storage refinement.

## Resolved finding

The initial marker overlapped SMC saved cutoff values. That would corrupt saved cutoffs on first gain edit and clear gains on cutoff save. The marker now occupies spare mixer row bytes 8–11; the five values occupy bytes 12–16. Saved cutoff bytes 0–4 stay intact. The real SMC save/reset regression reproduces the first implementation's failure and passes after correction, including legal legacy cutoff bytes spelling LG01.

## Verified source behavior

- Actual Miami identity selects the fixed ×2 boost for either bass owner.
- Lane trim is applied to dry output, sends and metering using existing gain glides.
- Settled bass mixing and metering remain one sample loop.
- Tagged malformed values are rejected before save and on import. Untagged older bytes remain opaque and read as unity.
- Project format and structure sizes are unchanged. Full load and undo/redo reload the gains, including undo of first marker creation.
- Engine presets, note locks and motion do not overwrite lane gain; ordinary mixer parameter count remains five.
- Compact gain fields and cutoff fields are disjoint. Builtin copies into uint32_t locals are safe for alignment, aliasing and endianness; null is checked before reading.

No unresolved blocking source findings remain. This is source/evidence review, not native timing or hardware qualification. The provisional storage layout never shipped, so it does not need a migration.

## Native relocation review

The strict emulator exposed a separate P1 in the earlier `ea32338f` candidate: `run_job` called `mix_settled_bass` and `mix_gain_factor` by relative transfers, but both targets were outside copied audio code. The linker still selected the old `mix_unity_bass` name and omitted the new gain helper. Applying the copy delta to the first target reproduces the recorded crash PC and return address.

The minimal linker membership repair is commit `c48859111f0eb7bcc5877ad6f7290847a199a93d`. Independent review checked both rebuilt maps and call instructions: the calls at `0x02009a40` and `0x02009a82` now target `0x0201fcc6` and `0x0201fda4`, both below leased code end `0x02021220`. No third gain-related selector omission was found. The remaining gain APIs are cold UI/storage paths.

The existing full native layout audit is RED on both prior ELFs and GREEN on both repaired ELFs. Two decoders agree on 7,046 relative transfers; no target escapes its copied region. The reviewer independently matched ELF hashes to the audit receipts. Host function calls do not exercise SRAM relocation, so the native layout audit is required in addition to host behavior tests. Playback evidence is reported separately in the delivery README.

## Considered behavior

Extra gain can drive existing compression and saturation harder. This is expected; fixed ×2 is an engineering default rather than measured loudness normalization. The normal master path bounds both channels before scope conversion, including when LIMIT is disabled, so the raw-output helper's artificial extreme vectors do not establish a production scope-overflow bug.
