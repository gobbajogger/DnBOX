# Fast DnBOX optimization workflow

Use one verified [PI32 LLVM + native WL82](../../FIRMWARE-DEPENDENCIES.md) baseline per board and workload for new experiments. Vendor/legacy kits below are historical controls; substitute a separately verified combined-profile kit for new work, never relabel the old kit. If that kit is missing, record native qualification as blocked. This is the screening workflow; it does not change the release requirements or enable diagnostic firmware. The root owns integration and emulator admission, works directly with scoped Dot agents, and does not start Work or Codex threads for this effort. Account for both retained outputs and concurrent probes before another run.

## 1. Reject repeats before building

Prepare a patch and a brief containing `hypothesis`, `evidence_refs` (repository-relative files), `projected_exposed_critical_path_ms`, `required_deadline_savings_ms`, and `same_work_falsifier`. If the shipped patch inventory has a related attempt, supply `new_vs_prior` and show the difference in evidence; a keyword match is not semantic proof either way. Exact or normalized duplicates block; do not benchmark an unchanged archived hypothesis.

Budget the time that advances final bank readiness. A 3.930 ms job with 0.308 ms exposed after overlap cannot alone meet a 0.521 ms deficit. An explicitly composable small gain can be reviewed, but cannot be advertised as independently meeting the deadline. The tool prints the shortfall rather than silently treating gross work as removable.

```bash
python3 "$DBG/fast_screen.py" prepare \
  --kit "$DBG/replay-kit-pro-e324.json" --inputs "$INPUTS" \
  --source-root "$REPO" --patch candidate.patch --brief brief.json
```

Exit 0 is **ready for review**, not automatic build approval, proof of novelty, or permission to run a minute.

## 2. Stage one small reusable kit and account for space

The historical `replay-kit-pro-e324.json` example pins the actual original and production-mirrored projects, their 12-event tapes, transport, exact vendor/legacy build/runner, effective arguments/flags, backing assets and the staged NOR/FWSC. Its guest shot is 4,580 ms, through first divergent buffer 324. Reuse the underlying artifact bytes under the listed filenames (verified links are OK); no new private copies are required. Nothing in the manifest uploads or reconstructs private binaries, samples, or audio. Use a distinct verified kit for a different image, board, clock, or fixture; don't change hashes to let a mismatched input pass.

Use the [storage layout and retention policy](REPLAY-STORAGE.md) for new runs: reserve an owned output directory before launching, keep raw evidence separate from rebuildable cache, and write a closure receipt after all writers stop. The layout locks reservations so cooperating runs cannot promise the same free space twice. This does not permit deleting retained evidence.

The root assigns the native emulator slot; other agents can prepare sources and host checks in parallel. Before each batch, check **uncompressed** output and keep a reserve. The observed raw observer log is over 79 MiB for one short pass; estimate all planned outputs, not just the median or compressed result. Bound the observation window to the first implicated callback, reuse control artifacts hashed to the same inputs, and avoid repeating a rehydration/build when the pinned artifact and compile arguments agree.

```bash
python3 "$DBG/replay_kit.py" "$DBG/replay-kit-pro-e324.json" "$INPUTS"
python3 "$DBG/replay_space.py" "$RUN_OUTPUT_DIR" \
  --per-pass-mib 128 --concurrency 2 --reserve-mib 128
```

A capacity check is not an allocation; rerun it between batches and do not start uncoordinated captures against the same space.

## 3. Time real phases and require a short paired verdict

For a new bounded diagnostic, use `replay_job.py` to verify the kit, reserve
storage, run the timed plan, then verify the actual short DMA scope and live
SRAM witness before closing the run. Use a reviewed, trusted local phase plan
following `replay_walltime.py`'s format; omit `cwd`, use `runner` as the guest
executable token, include the kit's exact `--mhz` and `--shot`, and end with a
separate verification command. Select the placement explicitly. Setup stages
regular `run.fwsc` and `flash.bin` files and any observer maps; the launcher
checks the firmware and NOR against that placement immediately before starting
the guest. It supplies the pinned MIDI and transport tapes directly; do not set
`FM1_USB_SEND` or `FM1_BENCH_KEYS` in the plan. Use a separately pinned kit for a
candidate image; do not substitute it into a control run. The input admission
receipt records what was checked, not what the guest ultimately accepted.
The launcher cannot be
used for a minute; failure leaves the evidence under a blocked closure.

```bash
python3 "$DBG/replay_job.py" --root "$REPLAY_ROOT" --run-id "$RUN_ID" \
  --owner dot-root --kit-sha256 "$KIT_SHA256" --placement forward --plan reviewed-short.json \
  --output-bytes "$OUTPUT_BYTES" --reserve-bytes "$FLOOR_BYTES"
```


Use `replay_walltime.py run PLAN.json` to time explicitly named phases: build, boot/setup, guest playback, export, verification. Keep actual guest duration separate. If the launcher combines boot, playback and export, record the combined duration and leave the individual timings unknown. Keep the first nonzero exit or partial capture visible. No whole minute is required to establish baseline comparability.

Stage the two short baseline/candidate contrasts and generate the native score, matching state/tape, audio, and callback witnesses documented by `fast_replay_verdict.py --help`. Set `effective_pins.kit_manifest_sha256` to the verified manifest digest. The wrapper checks the kit again, each matched case's projects/tapes/exact baseline, actual DMA shot duration and target edge, then asks the verifier to rescore the raw runs. Window changes or stale admission evidence are not valid comparisons. Do not promote a same-image route-only diagnostic result as a firmware fix; it tests causality, not the integrated baseline.

```bash
python3 "$DBG/fast_screen.py" minute \
  --kit "$DBG/replay-kit-pro-e324.json" --inputs "$INPUTS" \
  --replay-manifest reviewed-short-pairs.json
```

Only `authorize_minute: true` permits a full-minute comparison. A short pass needs at least one demonstrated meaningful gain and no evidenced regressions in either order; unchanged rows are fine. A missing proof is not a valid fail or a pass. Do not infer changes in same-work missed refills from moved physical edge numbers after audio/timing already diverged. The short verdict never grants release. Keep firmware XRUN, independent DMA coverage, sound/latency and the 10.809 ms release ceiling separate.

## 4. Warm start is off until it proves equivalent

The checked runner can restore flash and export terminal RAM; a complete restore of both cores, pending interrupts, timers/DMA, peripherals and accepted-input cursors is not available in the observed runner. Do not substitute a RAM dump. First measure whether boot dominates wall time. If a complete snapshot becomes available, require repeated cold versus restored runs over the same absolute guest tick window with identical recorded PCM, authoritative DMA, event order and runtime admission. `replay_walltime.py compare` rejects incomplete and mismatched receipts. Until those runs prove parity and net wall savings, use cold starts and report combined phases honestly.

Use the normal refill-debug Python suite and its existing scorer/DMA fixture modules to verify these gates. The workflow touches no firmware release settings or hardware.
