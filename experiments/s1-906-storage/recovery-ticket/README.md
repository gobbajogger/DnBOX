# Offline transaction-bound split-bank recovery

This is an isolated prototype, not part of the nightly installer. Apply
`loader-ticket.patch` after `installer-path.patch` and `final-confirm.patch`.
The split loader carries a 32-byte read-only transaction identifier; other
loaders retain their existing behavior. The first-stage updater can transport
the identifier using its existing stage operation without adding any writes
outside the already reviewed loader staging area. The identifier is not an
authentication secret or a substitute for approving the original artifact.

## Reproduce

1. Build the Elite and Pro loader packages with the split diagnostic flag and
   exact factory pack, using the profiles `split-ticket-elite` and
   `split-ticket-pro`. Confirm their app binaries match `split-confirm-*`.
2. Run `python3 check-packages.py SOURCE SOURCE/build EXISTING_OUTPUT`. Four
   tickets per model leave lengths, non-loader entries, and all decoded loader
   bytes outside the 32-byte field unchanged. Both wrappers and file tables
   are rechecked and regenerated. Retagging a transport image a second time
   is rejected. Only the verified canonical package should ever be an input.
3. Compile the existing `tests/ota_test.c` with `-DBOARD_SMK37=1` and
   `-DT_MODEL=1` for Elite or `-DT_MODEL=0` for Pro. Run against each
   generated `*-ticket.fwsc`. The existing stage must commit the entire
   tagged body to its original area and pass host timeout controls.
4. Compile and run `tests/ldr_test.c` with `-DBOARD_SMK37=1`,
   `-DDNBOX_INSTALL_S1_906=1` against the two full candidate packages and
   matching test BREAK slots. The read-only ticket query must not modify
   flash and the same staged identifier must survive repeated queries.
5. Run `node test_recovery_receipt.mjs`. An exact package, backup, model and
   loader identifier are jointly required; a different same-model install has
   a different identifier.

The tests do not prove an emulated SPL boot or WebMIDI round trip. Do not enable
resume until the browser can store, read back and verify a durable receipt,
send the temporary transport image only while staging, re-query after
re-enumeration, and fail closed on target ambiguity. See TESTS-NEXT.md.
