# Share only the exact oscillator edge correction

All experiments start from the previous Q32 candidate, onsetfewer, and use
its same `onset-fewer-flags.txt`. Apply one named patch at a time after
reconstructing onsetfewer. No default build or safety threshold changes.

- onsetlean: shared noinline kind-0 shape without the integer quiet skip.
- onsetleaf: shared noinline shape with the quiet skip fused with mixing.
- onsetloop: use one loop body with the fused quiet skip, rather than
  duplicating the cached oscillator loop.
- onsetsplit: inline the inexpensive waveform and call a shared leaf only
  if a real BLEP edge could be in range. Call the same operation ordering
  at positive/negative edges and unmodified fallback for large steps.
- onsetlikely, onsetwrap, onsetorder: retain the split structure and test,
  respectively, an edge-branch layout hint, a shorter exact wrapped
  subtraction, and a kind-0 dispatch layout hint.

The selected integer criterion folds both half-circle endpoints via raw
phase doubling. It retains the established 1024 phase-word allowance,
checks the maximum step, and never skips correction for uncertified
widths or phases. Extracted `kind0-fused-check.c` comparisons passed 7.2
million waveform-and-phase cases at each of -O0 and -O2 on onsetsplit.
The wrap layout variant separately compares all 8,388,609 rounded
binary32 shifted intermediates in [1,2] bitwise at both levels.

Use the existing 906-preset host digest harness with the same candidate
flags as onsetfewer, then the matched two-model native DMA witness.
Peak render time alone is insufficient: the CPU guard's instantaneous
check is based on floor(us * 100 / 11609), firing above 92%.
Its first possible trigger is 10,797 us, below the 10,809 us target.
No guards, recorded XRUNs, or independently missed refills are allowed.

## Result

onsetsplit is the best exact variant measured in this set. Pro #827 at
phase zero drops from the prior 10,920 to 10,806 us, a 114 us improvement;
Elite #827 reaches 10,817 us. Pro phase +5 ms reaches 10,810 us.
All three have zero failed edges and zero firmware XRUNs but one
instantaneous guard, around 4.547 s. The rolling load at the trigger
is only 70.8–71.1%, ruling it out as the cause of those activations.
The immediate time improvement needed just to fall below the 93%
guard is 10 us Pro and 21 us Elite at phase zero; do not equate that
to robust headroom or release qualification. Pro #900 in the same
candidate passes the 8.5 s mixed case at 10,693 us and zero guard,
zero XRUNs, zero missed DMA writes.

All seven variants match 906 host renders and directed edits.
The best split restores 304 B Pro free XIP relative to onsetfewer
(708 B free Pro, 700 B Elite) and reduces permanently copied hot code
by 300 B. No drop in the 688 B pool margin, no delay-ring change and
no physical writes. The alternatives are slower in this native case;
retain their negative evidence instead of advancing one without DMA.
