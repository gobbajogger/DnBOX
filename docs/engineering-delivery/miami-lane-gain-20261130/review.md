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

## Considered behavior

Extra gain can drive existing compression and saturation harder. This is expected; fixed ×2 is an engineering default rather than measured loudness normalization. The normal master path bounds both channels before scope conversion, including when LIMIT is disabled, so the raw-output helper's artificial extreme vectors do not establish a production scope-overflow bug.
