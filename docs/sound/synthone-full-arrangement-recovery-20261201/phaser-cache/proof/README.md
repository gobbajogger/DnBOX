# Linked compact phaser-cache proof

The phase-floor and compact-cache Elite images are pinned in preflight-both.json. Run in this directory with a fresh output directory and a granted compute slot.

```sh
python run.py --candidate-archive ../../recovery-runtime/phaser-cache-compact-native/recovery-phaser-cache-compact-elite --candidate-sha256 2b77dcd6247c1a352b7d8bcacae35545ac619a31041de24427784022fd3f212a --execute "$PWD/run01"
```

The 26 paired scenarios use actual linked render, worker and phaser entries. Public cases compare engine state and backing arrays, checkpoints, PCM, idle and launch/fallback outcomes, including alias restrictions and a 257-frame span. The zero-frame case calls the actual engine directly. Direct ABI cases compare the 108-byte phaser state after each frame, input/output aliasing, positive and negative zero mix with poison inputs, and two independently primed width/rate blocks. Right and left alias for the second owner. For the coefficient-pair check, separate calls to the reference/candidate ELF's own exponential compute expected rounded coefficient values outside the measured production phaser body.

The exp counter qualifies only actual fm_expf entries whose return address is inside the linked and appropriately relocated phaser routine. Fixed active spans must drop from sixteen such entries to one. Moving, overlapping, and 257-frame cases must retain every one. Public wrapper and explicit NULL cache must remain uncached. The Direct group with two coefficient lifetimes must require two misses over 32 active frames. Engine-state pointer/backing normalization and synchronous worker seams follow the earlier placement probe. The lease-retirement routine clears the leased ring prefix; the already-zero suffix is verified unchanged. Elapsed time from this instrumented fixture is not a callback performance measurement.

## Executed result

Run02 passed on both linked Elite binaries. All 26 pairs (two owners per pair) matched bit-for-bit across 736,528 compared bytes. Fixed 16-frame spans issued 16 reference and one candidate phaser-local exponential call in each of three copy modes. Moving and output/state-overlap cases issued 16 each; 257-frame spans issued 257 each; zero-frame spans issued zero. Direct cold/warm sequences with two coefficient lifetimes issued 32 reference and two candidate calls. Public and explicit NULL entries issued 32 each. Actual exp return PCs in SRAM were reference 0x01c140f8 and candidate 0x01c11f40.

Run01 stopped before execution when the isolated overlay linked a struct-copy call to an unavailable memcpy symbol. Run02 uses the overlay byte-copy helper for the same 108-byte snapshot. Assertions, input matrix and production code stayed unchanged. Receipt run02/receipt.json SHA-256 c733002b0d4d9a2f4ed0553311fa046cd3abb2f132e15800b849d8b2cc539d88. This result covers linked arithmetic/state and cache admission. Strict full-arrangement timing is a separate experiment.
