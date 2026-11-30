# Synth One legacy preset migration proof

This experiment is a read-only host test. It does not change the firmware,
expose new flash write ranges, or remove the factory pack. Source and timing
context: `bb3173fbd2c52e84fff19229c3c52d72f0a2e4b7`.

Saved Synth One sound cells encode a legacy **one-based program number**,
not a preset name or a UUID. Zero explicitly means INIT. The 694-program
legacy catalog and the 906-program downloadable catalog do not share ordinal
positions. A name-only or UUID-only migration would also be unsafe: some
UUIDs repeat, and matching a UUID does not prove matching behavior.

`reconcile.py` orders both inputs exactly as their packer does and compares
UUID, name, compiled application settings, and every ordered binary32
parameter write. It generated 694 exact aliases: 689 to the full catalog
and five to a legacy compatibility supplement. A missing dependency raises
an error instead of returning INIT. INIT still works with no pack. Duplicate
exact matches prefer the original bank and then the lowest ordinal. The
host migration proof is limited to the preserved firmware preset name and
parameter behavior, not a claim of full original-app data parity.

`verify_native.py` checks the 906-program image and encodes the legacy-only
supplement with the existing S1PK packer. It decodes both against the real
firmware C reader under UBSan. All 906 downloadable programs and all 694
legacy aliases passed (230,400 ordered parameter writes, zero mismatches);
all 694 missing-dependency cases refused resolution. Three focused unit
tests cover remapping, duplicate preference, exact float and command-order
comparison, and missing or invalid references.

| Component | Payload |
|---|---:|
| 906-program S1PK | 85,380 B |
| Five-program compatibility S1PK | 1,432 B |
| 694 aliases as 16-bit entries, if implemented | 1,388 B |
| Total before allocator and journal overhead | 88,200 B |

The sum is 88 KiB if tightly packed at 4 KiB erase-sector granularity; this
is a lower bound, not a validated on-flash payload layout. The 906-program
S1PK is monolithic and is **not** yet a downloadable per-bank container.
Encoding all 12 legacy banks as standalone S1PKs took 78,916 B total or
100 KiB sector-rounded individually, versus 61,208 B for the existing
single image. The segmented production format should retain a shared
dictionary rather than replicate that cost for every bank. These figures
do not include BREAK samples, directory or atomic replacement reserve.

## Run

```sh
cd experiments/s1-preset-migration
python3 -m unittest -v
python3 verify_native.py \
    <legacy-bank-directory> <legacy-compiled-commands.json> \
    <full-bank-directory> <full-compiled-commands.json> <full-S1PK>
```

The compiled commands are the outputs of `tools/compile-synthone-factory.py`
run with their respective legacy or complete authenticated source corpora.
The authenticated full S1PK used for this test has SHA-256
`d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`.
Neither original bank files nor compiled preset or sample bytes are added
by this checkpoint.

## Production safety gate

1. Add authenticated, independently installable banks to the shared pool
   and bind each legacy reference to immutable content. Verify project
   dependencies, including rollback copies, before deleting any bank.
2. Read both layouts during transition. Keep the currently installed S1PK
   as fallback until the new location and every required project reference
   verify. Missing dependencies must be visible and must not save back INIT
   or mutate the project. Do not trust ordinal equality on the new catalog.
3. Make the installer capture and hash all affected sectors and samples.
   Disable new ownership on downgrade unless the old layout was restored
   and verified. An old updater treats the FDATA address as its own; shipping
   a new app flag alone is insufficient.
4. Prove space with actual five BREAK samples, sector and rollback budgets,
   and exact allocator placement. Before admitting the firmware change, run
   torn-write, backup and downgrade tests, both native links, and strict
   heavy-load direct playback. No storage, build or device claims are made
   by this host prerequisite.
