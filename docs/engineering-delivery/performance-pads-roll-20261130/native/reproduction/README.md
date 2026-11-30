# Candidate native validation

This workspace belongs to the performance-pad / piano-roll validation task. It
uses shared local Git objects, SDK/toolchain inputs and immutable payloads. Source
owners and previous validation outputs are read-only. Nothing is published and
no device is accessed. This is native build and memory qualification, not a full
product or physical-hardware gate.

## Prepare an exact commit

```sh
python3 -B /tmp/dnbox-pads-roll-20261130/validation/run_native.py \
  --source-repo /workspace/scratch/cb8a2877b4fa/firmware \
  --commit FULL_40_CHARACTER_CANDIDATE_SHA
```

This materializes a fresh sparse shared clone at `runs/<full-sha>/source`, links
read-only inputs, verifies their pins, and checks original inputs and locked
hardware settings. It does not compile firmware. The source tree includes the
direct-profile build script/settings and all documentation needed by retained
package/emulator recipes.

## Build after candidate handoff

Repeat the command with `--build`. It accepts a prepared directory for the same
commit, but refuses any run directory that already contains native build results.
To rerun a candidate, supply a new `--output` path inside this validation directory.
Both models use the retained direct profile and exact 0.0.31 version convention.
Source SHA/tree and all relevant artifact hashes are recorded in
`native-build.json`; `source-files.json` hashes the materialized tracked closure.

`native_trace.py` records the actual compiler and linker invocations, including
the actual application feature definitions. Both application linker maps are
retained. The source and input hashes must remain identical after validation.

Outputs include `logs/native-{model}.log`, `logs/memory-{model}.log`, native maps,
command traces, ELF/application/tail/package hashes, and the complete source pin.
The build is checked with `tools/engine_memory_report.py`: XIP free >= 0 bytes,
ordinary RAM free >= 0, pool margin >= 512 bytes above its 8192-byte reserve,
and no XDATA overflow. No thresholds are relaxed.

The previous qualified native proof remains at
`/workspace/scratch/97e11fc05be8/validation-final`; no baseline rebuild is needed.
Its actual Elite and Pro ELFs contain the Miami division-pad handlers and state,
confirming the old final build enabled the original-engine rate-pad UI. The
runtime owner condition still required `ui.freeplay[bidx()]` for both V_SEQ and
V_PART. The previous `miami_mw_wobble_test.sh` uses a separate legacy WBL1 path.

## Compose and replay the exact candidate

After both native models pass, run the new adapted procedures with the same
full candidate SHA and native run directory:

```sh
python3 -B /tmp/dnbox-pads-roll-20261130/validation/compose_candidate.py \
  --run /tmp/dnbox-pads-roll-20261130/validation/runs/FULL_40_CHARACTER_CANDIDATE_SHA \
  --commit FULL_40_CHARACTER_CANDIDATE_SHA
python3 -B /tmp/dnbox-pads-roll-20261130/validation/run_emulator.py \
  --run /tmp/dnbox-pads-roll-20261130/validation/runs/FULL_40_CHARACTER_CANDIDATE_SHA \
  --commit FULL_40_CHARACTER_CANDIDATE_SHA
```

Both procedures reject a prepared-only or failed native receipt, a different
commit/tree, changed source closure, changed artifacts, and existing output
evidence. Candidate identity and app/tail sizes come from the actual native
receipt and files. There is no embedded old candidate SHA or old measured app
size. Imported source package utilities require assertions: do not use Python
`-O`.

The composer retains the final validated recipe's complete freshly built
application **and fresh tail**, bundles the pinned controller, and preserves
the pinned OTA loader, fonts, FITTAB, sample banks and other non-application
bytes. It verifies exact protected-flash equality with native-plus-controller,
reopens the durable output, and builds local emulator stages by replacing only
the protected image and XDATA in each pinned seed. No old display-only composer
is used. Packages and their byte-preservation receipts go in `packages/`, and
`package-manifest.json` ties them to `native-build.json` and the exact source.

The emulator performs one finite 24,000 ms strict/no-skip replay at 360 MHz for
each model, with a 900-second wall timeout per run and at most two simultaneous
processes. The same pinned six-note Synth One, Chicago, kits and BREAK fixture
is used. Per-model `emulator/{model}-play24/` directories retain invocation,
ELF symbol identities, log, RAM, PCM, DMA trace and screenshot. The scorer must
verify every scored refill, exact cadence and shot coverage, zero firmware
late/xrun/guard counters, peak render at most 10,809 us, valid fonts, both sets
of 11 drum rows, and nonzero loaded output banks. New results and hashes are
recorded in `emulator-results.json`; no prior measurements are copied.

Shared inputs can be checked without building or composing:

```sh
python3 -B /tmp/dnbox-pads-roll-20261130/validation/compose_candidate.py \
  --check-inputs \
  --report /tmp/dnbox-pads-roll-20261130/validation/composition-inputs.json
```

The retained package/seed/emulator pins have passed this read-only preflight.
The scripts have passed syntax checks and reject the prepared-only baseline
before composition. Native compilation, candidate composition and emulator
execution await the integrated candidate handoff. This finite emulator proof
does not establish physical keyboard boot or latency, a full product gate,
remote publication or production promotion.
