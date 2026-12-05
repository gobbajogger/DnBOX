# Muted oscillator with guarded Pro placement: diagnostic only

The two initial native link failures were recovered without changing the
158,400-byte delay ring or 8,192-byte pool reserve: both matched images put the
generic envelope slow leaf in app flash, reached from copied voice code by
absolute XIP entry. Its direct callees still resolve to the linked flash code.
Packages retain each image's own FDATA. Free app flash is 1016 B for
placement-only, 760 B for placement plus oscillator patch; both have 688 B above
the pool reserve. The placements change addresses (including the delay ring),
not just instructions; the timing receipts do not isolate layout effects.

| Pro strict case, 8.5 s | Packed base peak µs / XRUN / failed DMA | Placement only | Placement + waveform skip |
| --- | --- | --- | --- |
| #656/#627 dense full arrangement | 15077 / 176 / 352 | 15097 / 176 / 352 | 15018 / 176 / 352 |
| #867/#900 unlike full arrangement | 12856 / 154 / 307 | 12862 / 155 / 310 | 12499 / 72 / 142 |
| #827+Chicago six-voice clean control | 10138 / 0 / 0 | 10059 / 0 / 0 | 10070 / 0 / 0 |

All dense and unlike cases still trigger guard once; all clean runs are
zero-guard. Exact dense and clean PCM. The unlike combined candidate recovers
194 failures versus the unmodified packed base but introduces **29 new failed
edges** (against placement-only it recovers 198 and adds 30); PCM differs. The
placement-only unlike case adds ten failures and recovers seven. This is not
an acceptable default or release. Each matched pair has the same relative
scheduled-edge cadence, tape and project hashes; the absolute first scheduled
edge differs. Virtual NOR was unchanged.

## Why dense did not improve

A passive observer on the original pinned Pro capture at edge 510 preserved
the complete DAC, DMA, final RAM and virtual NOR bytes. It watched the actual
instruction fusing the two oscillator terms, not terminal state. **0/3,072
samples on each core** meet the exact muted balance condition, all rejected
by the balance guard itself. Therefore the dense 79 µs difference against
the placement donor is not evidence of eliminating the muted waveform; the
difference includes code/link/layout changes. A terminal snapshot elsewhere
in the scene suggested an endpoint, but did not establish eligibility during
this failing callback.

A previously built endpoint-loop version on a different packed baseline also
failed across presets: Pro dual #827 12.887→13.594ms, 152→175 XRUN;
#657+#900 163→175 XRUN; #867+#900 167→175 XRUN; #827+Chicago triggered guard
when the earlier base did not. It used a different loop implementation;
neither generation supports a broad fix. Keep this candidate off. Next
prioritize removing repeatedly measured work on shared, active synth paths
with both unlike lanes and live transitions preserved, rather than trying
another layout solely to enable this endpoint shortcut. No Elite candidate,
full gate, physical device, or publication implied here.
