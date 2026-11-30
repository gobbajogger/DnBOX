# Reproduce the frozen implementation checks

Implementation commit: `a161895db982d2bc58e0f559e95b0bcbba2c8974`.
Complete tree: `6802338aafc41a6d5cb7c8997710047bb949f58c`.
The integrated host run used local commit `218e4317` with this identical tree.

These five Python scripts are unchanged copies of the previously qualified
native/composition/replay runners. Their hashes and dependency identities are
in [`../native/prerequisites.json`](../native/prerequisites.json). Run from a
separate working directory so generated packages, fixtures and captures stay
outside the source repository. They perform no network or device operations.
The additional `observe_replay.py` helper only records host memory and process
RSS while invoking the unchanged replay runner; it does not change its gates.

## Host tests

Use a clean checkout of the implementation commit. Supply the authenticated
owner bank directory and the pinned 906-program pack from your available build
inputs. The historical bank and source fixtures are tracked in the repository.

```sh
X0X_S1C=0 \
X0X_TEST_JOBS=2 \
X0X_TESTS='synthone-sequence-arp synthone-mod-factory synthone-mod-law synthone-mod-wheel ui-arp-keybed ui-arp-seq ui-arp-engine-compact ui-synthone-direct ui-synthone-tape ui-performance-controls ui-seq-piano-roll perf-wheel-motion rec-37-physical-keys freeplay-live-keys chicago-modulation-controls chicago-drive-controls ui-pattern-field-dispatch chicago-modulation-hoist' \
S1_MOD_STOCK_BANKS=/absolute/path/to/authenticated-banks \
S1_MOD_STOCK_PACK=/absolute/path/to/s1-906.pack \
bash tests/run_tests.sh
python3 -B tests/host/synthone_mod_native_audit_test.py
```

The global `X0X_S1C=0` is required by an older fake-engine arp UI fixture. Tests
that exercise the shipping compact Synth One engine set `X0X_S1C=1` themselves.
The requested-suite result must contain all 18 names, zero failures and zero
not-run results. `../host/run.sh` retains the exact successful invocation and
source/input checks. The isolated reporting-only tape follow-up is recorded
separately from the unchanged 18-suite receipt.

## Native prerequisites

The native input directory contains the exact pinned toolchain, SDK,
`nightly-direct-flags.txt` and `nightly-payloads/` files. Their names, sizes and
SHA-256 values are enforced by `run_native.py` and retained in
`../native/native-build.json`.

Composition additionally needs the two pinned published 0.0.31 packages, the
unchanged Elite/Pro 1 MiB virtual-NOR seeds, and the runnable pinned emulator.
`candidate_artifacts.py` identifies their hashes and required directory layouts.
The emulator SHA-256 is
`ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9`.
These external binaries and private preset inputs are not included in Git.

## Native builds, composition and strict playback

Copy the `.py` files from this directory into a new validation directory.
Set the following paths to your checked inputs; do not point the validation
directory inside the source checkout. The native runner creates and verifies a
fresh shared clone of the exact commit, and refuses to reuse existing evidence.

```sh
DNBOX_VALIDATION=/absolute/path/to/new-validation
DNBOX_SOURCE=/absolute/path/to/DnBOX
DNBOX_INPUTS=/absolute/path/to/pinned-native-inputs
DNBOX_PACKAGE_ARCHIVE=/absolute/path/to/published-package-archive
DNBOX_FIXTURES=/absolute/path/to/pinned-emulator-fixtures
DNBOX_EMULATOR=/absolute/path/to/pinned-fm1-live
DNBOX_COMMIT=a161895db982d2bc58e0f559e95b0bcbba2c8974
DNBOX_TREE=6802338aafc41a6d5cb7c8997710047bb949f58c

python3 -B "$DNBOX_VALIDATION/run_native.py" \
  --source-repo "$DNBOX_SOURCE" --commit "$DNBOX_COMMIT" \
  --expected-tree "$DNBOX_TREE" --inputs "$DNBOX_INPUTS" --build

python3 -B "$DNBOX_VALIDATION/compose_candidate.py" \
  --run "$DNBOX_VALIDATION/runs/$DNBOX_COMMIT" --commit "$DNBOX_COMMIT" \
  --archive "$DNBOX_PACKAGE_ARCHIVE" --fixtures "$DNBOX_FIXTURES" \
  --emulator "$DNBOX_EMULATOR"

python3 -B "$DNBOX_VALIDATION/run_emulator.py" \
  --run "$DNBOX_VALIDATION/runs/$DNBOX_COMMIT" --commit "$DNBOX_COMMIT" \
  --emulator "$DNBOX_EMULATOR" --workers 1
```

Run each stage only after the previous stage passes. Do not use Python `-O`:
package inspection requires assertions. Composition verifies the exact newly
built application and tail, original controller/loader/fonts/bank/sample content,
package geometry, embedded source stamp and preserved fixture contents. Replay
uses strict/no-skip mode, 360 MHz, 24,000 simulated milliseconds and a finite
900-second wall timeout per model. Models run sequentially to limit host memory
pressure; the original concurrent Pro attempt was killed before completing.
The scorer requires complete timely DMA
refills, zero late/xrun/guard counts, a peak render no greater than 10,809 µs,
valid fonts, both complete kits and audible loaded output.

## Native dispatch placement audit

Run the tracked audit on each built ELF, supplying the exact clean source clone
and the pinned toolchain. Write results outside that source clone.

```sh
python3 -B "$DNBOX_VALIDATION/runs/$DNBOX_COMMIT/source/tests/host/synthone_mod_native_audit.py" \
  /absolute/path/to/the/model/x0x.elf \
  --toolchain /absolute/path/to/jieli-linux-toolchains-20260730.1 \
  --source-root "$DNBOX_VALIDATION/runs/$DNBOX_COMMIT/source" \
  --json /absolute/path/to/model-dispatch-audit.json
```

The machine audit deliberately reports indirect transfers. Its retained manual
supplements resolve the five existing register-call sites and five guarded TBB
tables for each final ELF. Do not treat an unresolved indirect-transfer list as
proof of full call closure without that review.
