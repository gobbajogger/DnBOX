# Signed 6-byte tape codec, default-off host proof

Overlay `signed-header6.patch`, SHA eb5e1ffce807f6443f1bcfaafb0bc77de2162f76ac755c24ce7e3c589baa1a9e.
Applies to the three pinned stock gfx, tape, and tape-replay files. The
default path is unchanged; flag `DNBOX_DIAG_DISPLAY_TAPE_SIGNED6=1`
selects explicit-size signed-i8 records and BOX11×5/r2/border0 and only
then `DNBOX_DIAG_DISPLAY_TAPE_SIGNED6_CAP=6144` reduces the tape.

- Stock 8192 vs signed 8192: full framebuffer and independent ordered
  actual LCD geometry equal for all dense Bass cases (both palettes and
  owners, 24 warm +24 forced). No rejects. Raw logical record reconstruction
  matched the original aligned canonical payload bytes including colors
  for 1,956 measured records, 448 being converted BOX shapes.
- Signed 8192 vs 6144: complete rows/logs equal, both modes; 5722 B peak
  command + requested DMA on Bass (422 B margin), 5080 B on real all-hit
  909 on both palettes, unchanged warm frame zero transfers and forced
  frame 230. This authored 909 signed↔legacy cross-check is not present.
- 793 deterministic writer/parser guards passed in each cap/mode, including
  every signed-i8 Y offset, no wraparound at −129/+128, all four BOX shape
  near misses, odd-size header and invalid TEXT pad rejection.
- Frozen native Pro link with the exact opt-in patch at 6144: **RED**, XIP overflow **592 bytes** in `.c1_text`. Stock reference has 424 B free. Kept the exact stock linker script and ordered objects outside `x0x.o`, verified the baseline receipt before compilation, and passed all 20 locked settings. No native image/timing, physical validation or release qualification.
- Stock-format 6144 remains RED. Keep stock 8192 as the default. Do not hide this result by widening XIP or sacrificing features.
- `receipts.sha256` and out-cap logs are retained. Each executable was
  archived and streaming cmp checked with its SHA before removal; generated
  input sources were tar/xz archived and tar diff checked.

## Host receipts

```text
c82250b7e903993506eee38f8992a234507599be071a616fdc02ce0a76c490d4  out-8192/warm.rows
44716ac0417820a9a34410f08d44acd3706e2237a769e0404e37b773c2f86da8  out-8192/warm.log
2d6652dd991c70267b5c64c20c04d29c1c22e6dd8f77900c95aa21df1013a44f  out-8192/force.rows
a59fa65765d14fe24b6594a29f1c119247abbdedfa6a75bf3d2d6a71d9ee3b56  out-8192/force.log
c82250b7e903993506eee38f8992a234507599be071a616fdc02ce0a76c490d4  out-6144/warm.rows
44716ac0417820a9a34410f08d44acd3706e2237a769e0404e37b773c2f86da8  out-6144/warm.log
2d6652dd991c70267b5c64c20c04d29c1c22e6dd8f77900c95aa21df1013a44f  out-6144/force.rows
a59fa65765d14fe24b6594a29f1c119247abbdedfa6a75bf3d2d6a71d9ee3b56  out-6144/force.log
```
