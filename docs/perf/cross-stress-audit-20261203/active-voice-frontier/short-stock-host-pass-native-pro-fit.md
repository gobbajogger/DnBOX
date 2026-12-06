# Short stock header display tape: verified host probe

Patch SHA b5059704bfd22b504a31a843695fb2a21def6f3ac22edbac82c5f3de29338ba8.
Default off: DNBOX_DIAG_DISPLAY_TAPE_SHORT_STOCK=1 enables the two short
sizes; DNBOX_DIAG_DISPLAY_TAPE_SHORT_STOCK_CAP=8192/6144 sets tape allocation
only under that flag. No change to stock record sizes or default caps.

- Ordinary records use unchanged stock frame header/explicit length.
  Short RECT10 retains 16-bit packed x endpoints and RGB565, stores the
  original signed small y in reserved. When signed OY cannot fit, original
  RECT12 emitted unchanged. Short BOX14 only matches 11×5/r2/border0, and
  stores exact x/y/colour. For both the hash loop consumes expanded old
  logical words, not their new size or representation.
- 8K candidate vs legacy8K selected dense Bass records: full framebuffer
  and independent ordered actual transfer count+hash and desired DMA
  suffix identical for all 24 warm +24 forced rows.
- 8K candidate vs 6K candidate: complete dense/909 rows and logs identical.
  Dense Bass actual tape 5374 +576=5950 B (194 margin). 909 all-hit actual
  tape 4950 +576=5526 B, both palettes, unchanged warm check 0 LCD transfers;
  owner/theme framebuffer and timing-independent transfer geometry match
  the same authored 909 case in signed-header6. No capture rejects.
- 28 host writer/expansion guard checks in both modes: RECT all tested
  signed boundary/negative values and stock fallback beyond i8; BOX near
  dimension/radius/border misses stock; full-tape error does not advance.
  The original red observer log is a host diagnostic interpreting the new
  RECT representation as old OY; only the observer was corrected.
- Prior 6K ENOSPC linker diagnostic preserved separately. Both final
  executables archived xz + streamed cmp against original and hash kept.
  Generated sources are losslessly archived with tar diff verified.
- Frozen native Pro build **links**, exact opt-in 6144 patch, compared with the pinned stock 8 KiB frozen A/A baseline. Same linker script, same ordered objects outside `x0x.o`, 20 locked settings pass. Pool margin **688 → 2,736 B** (+2,048), XIP free **424 → 92 B**, XDATA/FITTAB images bit-identical. Application 552,580 B. This is an isolated build/fit proof only, not native UI or playback timing, Elite, wider display coverage or hardware. Keep stock 8 KiB as default. Legacy6K dense cap failure untouched.

## Host receipt hashes

```text
77394214ec2a49c814067cbe6b41742fbbc68b675a5b1dbb25e4f3d36a951da6  out-8192/warm.rows
252ecc47344c8adf46ec0484df3239e1d0178b58f1dd85c75f942ee8be9b7d39  out-8192/warm.log
52d49240ee302d3bffe938126cee29fe19111354e648c4471780f1758d74af32  out-8192/force.rows
1e33416487cf084adbfb904f2ef480d3b47507823c92bddcb346d62acd095a66  out-8192/force.log
77394214ec2a49c814067cbe6b41742fbbc68b675a5b1dbb25e4f3d36a951da6  out-6144/warm.rows
252ecc47344c8adf46ec0484df3239e1d0178b58f1dd85c75f942ee8be9b7d39  out-6144/warm.log
52d49240ee302d3bffe938126cee29fe19111354e648c4471780f1758d74af32  out-6144/force.rows
1e33416487cf084adbfb904f2ef480d3b47507823c92bddcb346d62acd095a66  out-6144/force.log
```
