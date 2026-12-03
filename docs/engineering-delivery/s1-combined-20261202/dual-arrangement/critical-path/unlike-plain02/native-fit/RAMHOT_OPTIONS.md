# Plain02 RAMHOT displacement, no link

Re-run scanner with python3 -B scan_plain02_objects.py. These are isolated
JieLi r3 native non-LTO object symbols. The baseline non-LTO generic body
is 2664 B versus 3234 B in the actual LTO ELF, so treat absolute results
as option ranking, not linker admission. The unchanged, exact baseline
already had only 12 B permanent RAMHOT and 84 B XIP slack.

| Compared with rejected opt-in non-LTO object | Hot bytes recovered | Total bytes recovered |
|---|---:|---:|
| New pair leaf to absolute XIP only | 188 | -4 |
| Generic minsize and new leaf XIP | 414 | 222 |
| True envelope transitions/cold fallback only | 230 | 12 |
| Envelope split and new pair leaf XIP | 418 | 8 |
| Envelope split and generic minsize, pair leaf remains hot | 456 | 238 |

The linked rejected image needed 400 B hot and 328 B flash recovery.
No measured option safely solves both. Do not rely on modeled additive
numbers, use linked map/closure only if a qualified exact XIP donor exists.

plain02-env-xip.patch is the no-minsize candidate. Only actual attack-to-
decay coefficient changes and unmatched envelope mode/gate conditions
enter XIP via the established FM1_XIP_ENTRY absolute indirect helper. Both
per-sample steady held and steady release remain in the original SRAM
helper; order of ADSR state and amp/filter writes is identical. In the exact
retained Pro #900 live-ARP e460 opcode window (ELF a7af6352…), 2952 entries /
705.2 modeled µs/core entered voice_generic_env_slow, and zero executed
any of the three outlined regions: attack-amp 0x02006bd4..6c26, attack-
filter 0x02006c5e..6c86 or two-envelope fallback 0x02006d00..6d68. The old
d8room #657+#900 e373 charged zero to this entire helper, not evidence for
the current #867 image. Other phase/duration/ARP windows can still use those
paths; no general guarantee about timing. The XIP oscillator leaf itself
executes on admitted #867 every sample and may eat gains; prefetch/hot-
cache behavior cannot be inferred from CPU operation charges alone.

plain02-env-xip-minsize-hotpair.patch is a separate alternative using the
same cold envelope transitions but keeps the new oscillator leaf permanent
and only size-tunes the generic owner. That can affect the instruction
schedule and both lanes. It is not a production candidate until compared.
plain02-minsize-xip.patch is the older alternative, kept for comparison.
Use both explicit flags DNBOX_DIAG_S1_PLAIN02=1 and
DNBOX_DIAG_S1_PLAIN02_ENV_XIP=1 to test an envelope split. Host harness:
PLAIN02_ENV_XIP=1 PLAIN02_PATCH=plain02-env-xip.patch bash run_plain02_bank.sh.
Split+leaf-XIP host hashes match 906 factory and 13 edited runs, retaining
actual #867 engagement and zero #657/#900 contributions. Host proves DSP
equivalence only, no XIP wait, DMA timing or SMP handoff.

Precedent: moving cold UAC capture prime restored 84 B permanent RAM but
used 64 B XIP and changed audio USB capture with the same DAC, despite
closure checks. Do not reuse that donor. On successful future isolated
link, check the absolute XIP load followed by indirect call in final
disassembly and full permanent+leased transfer closure, independent DMA,
zero XRUN/guard, and no ring/reserve changes. Fixed64 donor brings XIP but
on its own regressed one unlike DMA edge; donor-only requires matched
control against original, and any plain02 comparison must use same donor
baseline. Neither XIP location nor gain is yet qualified here.

Separation for next trials if a candidate fits: donor-only -> env split
only -> plain02+env split. Run #867+#900, #657+#900 as unadmitted control
and #900 live ARP, plus one independently ranked costly preset in the
same BLE-off plain0+2 class. Static preset feature membership is not
admission: require measured instantaneous per-lane leaf hits on native,
given moving I1/I2. In each compare exact same geometry and source inputs.
No native link or emulator run was performed for this follow-up.
