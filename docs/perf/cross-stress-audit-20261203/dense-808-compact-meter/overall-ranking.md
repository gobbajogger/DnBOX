# Overall performance priorities after the dense Pro profile

Success still requires the exact same controls, 12 requested sounding
voices where applicable, normal tails and ARP, native fit, zero guard /
XRUN / independent DMA failures, and worst refill <=10.809ms. Do not
promote a gain spotted only on one case.

1. **Per-voice Synth One work is the biggest repeated CPU cost.** The
   measured generic body alone charges about 3.42ms on C0 and 4.06ms on
   C1 in both unlike #656/#627 traces (dense plus thinner), not 7.48ms
   of addable wall-time savings. Exact cross-voice shared control work
   admitted by current code fits only about 45us/core before bookkeeping;
   pressure on filter-state traffic proved only a 176us gross ceiling.
   Keep these falsified approaches out. A substantive replacement needs
   a different exact computation or native execution structure, and
   enough permanent code space; no such gain is verified.
2. **Percussion is the biggest extra dense cost.** The dense stress
   exposed +688us of 909 tom-path charges on C0 and +409us of selected
   808 tom/rim charges on C1 compared with the thinner window. These
   are named active functions, not gauge ticks or subtractable entire
   kernels. The previous thin test didn't exercise all of that work.
   Removing only dispatch, repeated state stores, or meter passes
   cannot alone close a multi-ms gap; the compact meter A/B demonstrates
   actual small gains but fails general no-new-failures. Combine verified
   savings only after strict parity in a range of loads.
3. **Create flash/RAM headroom without reducing features.** The built
   candidate has 28/36 bytes XIP free for Elite/Pro. Additive DSP tuning
   needs more room. Do not count already-used 2,240-byte closure as new.
   The pinned native build already uses a boot-packed 909 tanh seed and
   cold Delay relocation; neither can be counted again. Keep required RAM
   reserve and pools. A separate [boot-copy trial](../boot-pack/linked-result.md)
   reclaimed 932 bytes on both boards without changing that audio processing.
4. **Treat routing, master/FX and control service separately.** On the
   dense edge, perfect redistribution of existing selected compute is
   still 11.504ms before overhead. Removing all observed shared FX,
   master and BREAK charges gives only about 1.31ms gross in the strict
   model and does not solve the late B producer. UI or Remote response
   improvements are worthwhile but not audio deadline credit.

The flag for the compact 808 trial is not enabled in production. No
hardware write, publication, threshold change, or qualification claim.
