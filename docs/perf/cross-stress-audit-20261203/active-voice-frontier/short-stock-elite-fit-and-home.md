# Short-stock Elite native fit and full HOME Patterns control

Frozen Elite opt-in native build with the same 6 KiB patch, unchanged linker script and all frozen ordered objects other than `x0x.o`, and 20 locked settings passing. XIP **480 → 148 B free**, pool margin **688 → 2,736 B** (+2,048), guarded pool reserve still 8,192 B, XDATA and FITTAB bit-identical. Native Pro previously linked with 92 B XIP free and the same pool win. Elite playback timing is not yet measured.

Host production HOME Patterns comparison, stock 8 KiB vs short-stock 6 KiB: all 80 occupied/glyph cells P17–32 with five live and queued cues and spanning chain; both palettes, cold, unchanged, changed cue hidden and reblink phases. All 8 warm + 8 forced rows per cap reproduce full framebuffer and ordered x/y/w/h transfer count/hash and band bits, including cue/current/chain pixel checks; no capture rejects. Max **5,500 + 576 = 6,076 B** stock vs **5,340 + 576 = 5,916 B** short-stock, leaving 228 B. These are host draw results, not physical LEDs. The draft default remains original 8 KiB; next verify real loaded BREAK and further timed Elite/stress cases. No installer, Nightly or hardware changes.

```text
db6708090142a944932aa676c401815fe16c173b063dc9f0b05eaa2c9c7c9efe  out-stock8192/warm.rows
9d7f659a7c57c0b6f0ca1032f2f6d2ddd29108e434c5f10e557c011edffb9e14  out-stock8192/warm.log
10993a531cbfd8e4cb4951690bb3d617a4b65760370392ae73a73c2d9c9c1876  out-stock8192/force.rows
021a87ce1ae255250b63b5c34928237809374c71a0d8a9b8ce059c9239e1435a  out-stock8192/force.log
e175ff6b00fffa99b3817fb04e420db67624816d882175ad10a87ee917a03fd7  out-short6144/warm.rows
9d7f659a7c57c0b6f0ca1032f2f6d2ddd29108e434c5f10e557c011edffb9e14  out-short6144/warm.log
606305ec2a60243a2aec55808fd99af56e948ea5104fc507bc85af326f46b5c7  out-short6144/force.rows
021a87ce1ae255250b63b5c34928237809374c71a0d8a9b8ce059c9239e1435a  out-short6144/force.log
```
