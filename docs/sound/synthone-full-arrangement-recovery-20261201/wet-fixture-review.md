# Explicit wet-effects fixture: source review

**GO for host validation; no blocking source issue found.** This review covers only the proposed `fixture-next/project.c` and `fixture-next/stage.py`, not a completed host or native run.

## Findings

- Existing engine_s1_patch_read/set/pending APIs and s1 extra-row helpers are available with the existing fixture build configuration.
- Each flag edit uses a fresh current revision, verifies queued acceptance, renders one existing engine boundary, checks queue drained, and verifies physical value1.
- Flags37 and41 are one-step 0..1 extra-row controls. The saved edit representation encodes1 as byte2 and marks the selected sound edited.
- Reference changes are applied from the exact owner saved extension rows through s1_part_apply_extra, the restoration path used for saved sounds.
- The all150 binary32 assertion allows only the two explicitly authored flag IDs to differ, each to exact1. Existing positive wet-switch and wet-mix assertions remain.
- The no-option render-call sequence and project authoring sequence are unchanged; only witness capture/assertion position is moved. Byte identity is pending runtime validation.
- The manifest records requested overrides [37,41], not a measured changed-ID set; preset893 is expected to change only41.

## Required follow-up checks

1. Raw preset893 without --wet-effects must still fail the positive wet-effect gate; test both owners.
2. With --wet-effects, preset893 on each owner must yield 150 reference words differing from factory only at id41 (Delay_on), exactly 0x3f800000. id37 (Room_on) already remains 1.
3. Reload each serialized wet project through the real host loader and compare actual live150 target words to the witness. Check correct owner tag/mask and extension rows (ids37/41 contain encoded2, other rows remain unchanged).
4. Without the option, preset660 ownerB with the original staging inputs and mixer delay85 must retain project.objects SHA256 9926549dd616d382487f859e36d470cb95e6aa86e918334a08a35d41a8e4edb1.
5. Exercise option argument forms with and without --mixer-delay; zero positional sentinel must preserve existing mixer send. --wet-effects --fdata-only must reject.
6. Keep prior native660 stage immutable. Any new wet scene is explicitly authored and needs fresh strict replay; it is not the raw factory workload.

## Scope and identities

Exact reviewed source/dependency hashes and the pinned660 input identity are in `wet-fixture-review.json`. No compiler, builder execution, native guest or device job was run. The proposal does not alter the factory pack. The optional scene must be labelled an authored wet stress variant, and existing strict wet/voice/tail/guard/clock/timing gates remain applicable.
