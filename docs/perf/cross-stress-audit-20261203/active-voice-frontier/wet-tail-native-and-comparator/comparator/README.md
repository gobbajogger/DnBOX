# DnBOX logical onset comparator v1

Pure Python, standard library, offline. This joins observed callbacks on a real
logical rendered-frame cursor (not physical flip, half counter, or wall-clock
time). Timing comparisons require the entire ordered span geometry, chosen masks,
named state signatures, complete markers, and any supplied paired FIFO metadata
to agree. No timing comparison is produced for missing/partial/repeated/state-
drift rows. A missing observation is not a claim that no callback ran.

## Historical fixture and reproduction

```sh
q=${TAG33_FIXTURE:?set to the retained logical-match fixture directory}
TAG33_FIXTURE="$q" python -B -m unittest -v
python -B tag33.py "$q/fallback-hard" fallback > base.json
python -B tag33.py "$q/observe-hard" shortcut > candidate.json
python -B compare.py base.json candidate.json \
 "$q/fallback-hard/run/dma.jsonl.gz" "$q/observe-hard/run/dma.jsonl.gz"
```

Adapter is deliberately pinned to the tag33 ELF and validates the actual DMA
trace SHA from its retained score. It joins hash observations by **(marker
tick, cursor)** before grouping callbacks. It does not overwrite repeated logical
cursors. In e410 the paired physical refill targets are 447 (fallback) and 410
(shortcut), both failed; e426 agrees in geometry but not state signatures.
Nine of the ten archived nominal pairs meet logical signature comparison.
Both entire failed-edge sets agree with the existing independent scorer.
The observer captured selected windows, not all 671 callbacks.

## Protocol for new images

Export one JSON document per image with:
- `schema`: `dnbox-logical-onset/v1`. `workload`: identity of profile, exact input
  fixture, persisted scene/seed, and sample rate. `capture_scope`: comparable
  selected ranges or full capture. `cursor_domain`: counter semantics/rate.
- `signature_scheme`: common definition of named canonical regions/serialized
  data on **both** images, not addresses. Dereference symbols from each ELF;
  normalize known pointers, padding, or physical addresses, or explicitly omit
  them in the common schema. Equality covers only the named sampled fingerprints.
  It does not imply identical PCM, hidden state, or all bytes.
- `dma_sha256`: SHA256 of uncompressed raw schema-1 DMA JSONL. `image`: source
  image/variant identity. `callback_frames`: 512. `expected_emits`: 2.
- `callbacks`: array, unique capture-local `id`, `open_tick`,
  `close_tick`, ordered array `emit_ticks`, ordered array `spans`.
  Every span has `cursor`, `frames`, `mask`, `stage0_tick`,
  `stage4_tick`, `signatures` (object of named scoped digests), optional
  `fifo` (object). Optional `issues` records producer-side capture limits.
  Retain observed partial rows and use null for missing markers rather than
  inventing stamps. Tick values must be in the independent DMA witness clock.
  Preserve duplicate cursor observations with distinct IDs; they are deliberately
  ambiguous unless a future protocol supplies an independent logical epoch.
- FIFO snapshots are opt-in, and elapsed/read/write counts are not a substitute
  for a consumed event digest. Prefer normalized event hashes for cross-image
  tests. If omitted/partial, report remains qualified, not proof of equal events.

The comparator reports attempted lease and all crossed physical edges for each
side, with independent witness geometry, bytes, and same-lease failure flags.
Active-bank mutation is attributed back to the edge that started its playback.
An attempted deadline witness does not infer ownership of every bank write.
Stage deltas use each callback's own open (plus a separate phase delta) and
must not be used as a physical qualification. The original strict scorer,
full PCM where valid, and hardware tests remain required for release.

## Verified Pro light relocation whitelist

`normalize.py` implements the pairs verified against exact ELFs 2c05d9ee…
and 459ffac5…. `verify_pair(left_elf, right_elf)` checks identities and actual
canonical target bytes. For new phase observations of these exact two images,
use `sample_state(ram_view, elf_sha, span_name="stage0")` for a snapshot
from the same quiescent marker on each image; it includes the mutable ring
lease bytes. Use `normalize.SCHEME` as the comparator signature scheme. This
helper does not retroactively normalize old hashes and should fail closed on
a different mode, nullable pointer, unexpected model or ELF. It is not a
claim there are no additional external state buffers. Do not instrument
reads of 158,400 bytes inside real audio callbacks; keep this sideband/passive.

Each slot must name a specific field and must contain that target at the
address verified in the corresponding ELF. This is not general address
masking. The actual light fixture's terminal relocation-normalized state
matches for five captured structures and the global delay backing; d909 and
d808 remain different and are not ignored despite identical captured PCM.
