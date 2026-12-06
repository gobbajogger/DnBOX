# DnBOX replay storage

Keep one verified input kit per manifest hash. Give each run a fresh output directory. Keep the result and the raw evidence that backs it separate from anything rebuildable.

## One root per replay filesystem

Pick a private root on the actual large-output filesystem, outside the source checkout. Prefer a persistent work volume to `/tmp` for evidence. Use this structure for new runs; don't migrate or merge existing trees as part of a launch.

```text
$REPLAY_ROOT/
  kits/<manifest-sha256>/manifest.json     verified immutable inputs alongside manifest
  cache/                                 rebuildable outputs only
  runs/<run-id>/reservation.json          run owner, input identity, capacity at admission
  runs/<run-id>/raw/                      DMA/PCM and required raw witness data
  runs/<run-id>/logs/                     finite runner and observer logs
  receipts/<run-id>.json                  compact closure receipt
```

Use `replay_kit.py` against the kit manifest and its artifacts, then stage those **exact files once** under the manifest hash if not already installed. Stage them in a private directory on the same filesystem, verify the staged kit again, then publish it as a new hash directory without replacing an existing kit. Do not mutate a published kit or symlink its inputs. If the hash directory already exists, verify and reuse it. Reserve stores only a relative reference and checks the manifest bytes; it does not replace `replay_kit.py` verification of the artifacts. For a candidate build keep only its specific changed artifacts and their checksums. Do not clone the checkout, copy a whole prior run, re-extract a bundle per pass, or use mutable hardlinks to kit files.

```sh
python replay_layout.py --root "$REPLAY_ROOT" init
# Verify and stage/reuse the kit as above. Use manifest_sha256 from replay_kit.py.
python replay_layout.py --root "$REPLAY_ROOT" reserve \
  --run-id pro-e324-baseline-001 --owner dot-refill \
  --kit-sha256 "$KIT_SHA256" \
  --estimated-output-bytes "$OUTPUT_BYTES" --reserve-bytes "$FLOOR_BYTES"
# Point all runner outputs at the raw_dir/log_dir returned in the JSON.
# Only after ALL writers have stopped and results have been recorded:
python replay_layout.py --root "$REPLAY_ROOT" close \
  --run-id pro-e324-baseline-001 --owner dot-refill --outcome finished
```

Use a fresh run ID for each invocation (including failed retries) and the same coordinating owner label on close. `finished` means writers stopped, **not** that a timing, audio, or DMA gate passed. Other closure outcomes are `blocked` and `aborted`. The coordinating owner must confirm writers are stopped; the tool does not watch processes or authenticate the owner label beyond matching it. It never launches the runner, stops a process, or deletes raw evidence.

## Admission and bounded output

- Set a positive upper estimate in **bytes**: all simultaneous pass outputs inside this run, including raw PCM/DMA, traces, diagnostic log caps, and peak uncompressed/intermediate products. Use measured output sizes for the same scope or a conservative cap per stream; do not budget using archive size. Add a separate positive free-space floor for the host and unrelated work.
- The helper uses `replay_space.py` to admit against current free bytes on the runs filesystem: new estimate + all open estimates + the largest open/requested floor. Each open estimate is counted in full even if it has partly been written. Calls on the same root serialize; a refusal leaves existing files untouched and doesn't open a run. This is a cooperative reservation, not allocated disk blocks, a quota, or protection against other writers or roots. Keep estimates conservative and stop admissions if actual output outruns the plan.
- Turn off verbose observer streams by default. For a diagnostic observer, bound both the event/window scope and bytes (one finite file or a fixed rotation count and size); record the cap, dropped-line count, and whether the cap was hit. Never silently rotate or truncate exact DMA/PCM witness streams. If a required stream can't be captured within budget, mark it incomplete, retain what was recorded, and narrow only the **diagnostic** scope or move to a larger approved volume. Never relax the qualified run or its witness.
- Init refuses an unrelated nonempty location. Operations reject symlinks in traversed paths and refuse separate-device subdirectories. Don't mount over or replace directories while a run is active. If interruption leaves malformed metadata, admissions fail closed. Inspect the run and its writers; do not delete incomplete evidence to recover. Close a verified-stopped run with valid metadata or use a newly approved, sufficiently sized root while investigating corruption.

## Retain, archive, or rebuild

| Item | Rule |
|---|---|
| Active run, unknown provenance, or sole copy | Keep in place. No cleanup, repack, rotation of required witnesses, or relocation while writers are active. |
| Raw results behind decisions, including failures/regressions | Keep under the owner until a verified archival handoff. No age-based deletion. Review completed run space weekly, without changing it. |
| Compact results/receipts and kit identities | Keep with the performance record for the life of the investigation. The closure receipt is bookkeeping; also retain the exact build/kit/source identity, board and workload, command/input hashes, result/verification output, raw hashes and sizes, and the archive locator when available. Link evidence in the result rather than duplicating it. |
| Verified reusable kit | Keep one immutable hash-addressed copy while any live work depends on it, then review for approved archival. |
| Cache and transient diagnostics | Only classify an item as rebuildable if the source, inputs, command, and successful regeneration are known and no result relies on that copy as evidence. Review cache at the next capacity refusal and weekly. Reclaim only a separately authorized, exact closed/unused cache scope; no wildcard cleanup and no automatic purge. |

For archival, inventory a closed run with per-file sizes and SHA-256 plus its owning result/receipt. Confirm the destination, visibility, exact scope, and separate removal authorization with the owner before relocating private evidence. Copy to that approved destination, verify counts and digests from the **destination**, and prove the archived witness/receipt can be read or restored. Save the archive location, verification, and owner confirmation with the compact result. Only then consider an explicitly approved removal of the old copy. A same-name archive, a size estimate, a successful copy command, an expired reservation, or age alone is not enough. Do not publish or delete private evidence when archival or confirmation is missing.
