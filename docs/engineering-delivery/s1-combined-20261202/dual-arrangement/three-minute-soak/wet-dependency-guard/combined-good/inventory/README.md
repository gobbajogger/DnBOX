# Playback optimization inventory and duplicate audit

Scope: **every .patch and .diff in the checked-in DnBOX tree** at `bc9cfa64671a543b8e415478762e175d4847b94f`, plus the playback-source commit index from a depth-350 fetch of the same draft branch. It does not claim visibility into uncommitted changes or separate repositories. Some recorded patches are observer or layout controls, not proposed speedups.

- **274** archives parsed; **204** touch playback code or its native build/layout. [Individual files, work family, affected sources and exact fingerprints](optimization-inventory.csv).
- **5** exact duplicate groups, **47** additional groups with a repeated substantive code hunk, and **82** shared-function groups to review for semantic overlap. [All names and groups](duplicate-groups.json). Changing the same function is not itself proof of a duplicate.
- The combined profile requests **112** on-flags. **105** have a reference in the native source tree; **7** did not. A reference is not proof of admission/execution. [Full flag references](duplicate-groups.json) and [source-history index](audio-history.tsv).
- Read-only reverse patch checks confirm five standalone archives' complete contexts are already included in the audited source: integrated oscillator + effects, the oscillator shortcut nested within it, compact 909 specialization, exact global reverb, and the shared-table change. A failed reverse check does **not** mean absent: later code can change context. [Both directions for all 204](patch-reachability.json).

## Exact copies counted once

| Archive names | One edit, not two savings |
| --- | --- |
| `integer-edge.patch` + `intedge-base.patch` | Same exact edge-test delta; hot/cold/compact variants are competing implementations. The integrated version includes the XIP fallback it needs to fit. |
| Two `env-split-only.patch` files | Same envelope split. Also included in a larger plain-oscillator/layout trial; don't count it again. |
| `attack-drive.patch` + `voice-attack-fold.patch` | Same held-attack drive edit; related dense-attack and BP trials reuse parts. |
| `force-dual-plan-combined.patch` + `force-dual-plan.patch` | Same routing override, not less DSP work, and not a general playback win. |
| `compact-meter.patch` + `compact.patch` | Same 808 compact meter delta under two audits. |

## Other overlap that changes what to keep

- **Oscillator:** integer-edge, general edge-free and one-edge kind-0 trials cover overlapping correction work. `DROP_FP_EDGEFREE` explicitly removes a now-redundant float admission check; the current source has no such float check to remove. The existing plain-pair specialization, pair unroll and waveform decoding cache are already in the branch. Keep these separate from same-input caching that did not activate on heavy unlike pairs. Standalone general edge-free/one-edge layouts had authored workload regressions, so do not sum their historical peaks with current integer-edge.
- **Room/Phaser:** the archived Phaser guard patch **includes** the straight-line unroll; these are not two additive gains. Inline Room high-pass is distinct from the dependency gate, but the older `wetjoined` profile already stacked that inline high-pass with the guarded Phaser. The combined profile did not actually contain these three flagged implementations. Restoring Room-only links at **551,704 B** (968 B app space, +48 B over the combined build); the restored Room version improved both matched Pro lane orders by 83–87 µs with identical PCM and unchanged missed-edge counts, and has been integrated into the opt-in profile. Restoring guarded Phaser alone or alongside Room hits RAMHOT/delay/queued-audio assertions at this source pin. Do not weaken them; both the standard recurrence and full tails remain.
- **Working code already present:** source history includes held envelope drive, exact plain oscillators, shared morph decoding, idle/quiet render skips, original effect guards, drum sample/carried reads, 808 compact control, BREAK forward decode and native layout passes. Some depend on the exact profile, workload or peer availability. Match flags to executable source and verify the actual workload rather than replaying their old numbers.
- **Alternatives, not proved additions:** generic control outlining moved charge rather than reducing total and regressed a Pro peak. Noise-LFO sharing improved several held peaks but regressed Pro authored ARP; it stays a candidate to rework, not an automatic merge. The 808 tom and 909 diode-coordinate candidates improved some held counts and regressed part of the authored run. Tom stick/coordinate variants and frame cache variants share target work; test in matched groups rather than adding estimates. The many wide-reverb/stock-delay/909/XIP diagnostic patches share copied-code and RAM-layout hunks; they are not dozens of independent DSP savings. The 4 KiB Bluetooth SRAM bus placement is a separate memory improvement seen radio-off, not a timing gain or license to use that region in a legacy-controller build.

## Reproduce

Extract all .patch/.diff files from the exact pinned tree, verify the count against its archive listing, then run `python3 -B optimization-inventory.py ARCHIVE_ROOT COMBINED_SOURCE_ROOT COMBINED_FLAGS --csv optimization-inventory.csv > inventory-full.json`. Run `python3 -B patch-reachability.py ARCHIVE_ROOT COMBINED_SOURCE_ROOT inventory-full.json` for context checks. Exact delta hashes ignore hunk line offsets and timestamps, retain order and line text by source file, and are not a semantic oracle. Same-source literal blocks, flags and function contexts are cross-checks, not claims about the rate of native use. Run `python3 -B test_inventory.py` for aliases and removal parsing.

Keep changes as actual code in the [combined diagnostic profile](../README.md) once they help the integrated build with exact sound. Attach isolated comparisons so the next bench can tell gain from layout or duplicate work. Do not reset the accumulated baseline to stock for every new candidate.
