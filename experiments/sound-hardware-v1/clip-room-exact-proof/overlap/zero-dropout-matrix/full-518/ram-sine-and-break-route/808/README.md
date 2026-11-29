# Exact 808 open/closed hat render-loop split

Only composed drum808.c changes. hat_init records mode by owned lane (closed
0 and open 1); hat_trigger is the only active setter and sets matching
linear/filtered-envelope family before publishing active. Choke only changes
envelope state. The public interface has no hat-state import. Therefore each
active hat can select its waveform-envelope regime and one/five low-pass
stages at the lane dispatch instead of inside each sample. Every original
recurrence, coefficient, gate crossing and tail quiet check is retained.
No approximations, clocks, changes to other drum voices, cue changes,
features or memory reserve adjustments. Two fixed entries replace the
single dynamic kernel. Native symbols: dynamic 1,086 B; new closed 656 B,
open 842 B; linker total +400 B after optimization and alignment.

## Host differential

At both -O0 and -O2, full differential checks over 23,280 varied
mixed/stereo/mono/subset spans and 3,003,501 complete kit frames match
four buses and all 3,628 mutable kit bytes. Direct hat-only proof tests
trigger, arbitrary finite excitation, chunk sizes 1..32, choke and literal
zero tails in both modes: 4,684,559 executed frames over 284,378 spans and
375 real tail exits at each compiler option, PCM and every state byte exact.
No timing or native release claim follows from these tests.

## Matched native #518s

Standard 360 MHz Pro, same source archive, same project object/asset
hashes, matching controller and starting NOR companion seed, stock panel
SEQPLAY and six actual USB notes. Chicago, both kits, forward BREAK, Delay
and Room positive in terminal state witnesses. Owner preserved by
receipt (not swapped to an easier fixture). A whole repeat interval and
firmware late count are independent measures, so changing them may
also change the rendered timeline and captured PCM.

1. Archived control package 5eddda88, commit-tile prefill+attack,
   DN_START=1, DN_TILE=256, no phase-cache flags. Head e00f689d +
   release-shaped patches, prefix-invert, 909 sample-scalar, LFO worker
   and prefill+attack from archive 63ad1dcc.
2. New paired control package 4a4b03a, quarter sine, DN_START=2,
   DN_TILE=256, commit-tile/prefill/slot-A/RNG/RNG_PREFILL/phase ABI/phase
   cache flags, parent tree used as read-only template. Candidate uses
   no other diff against this source. Both control replays are
   uninstrumented; code changes are contained to isolated scratch.

| Pro stock #518 | Peak µs | Repeated PCM frames | Repeat spans | IRQ late | Completed halves | XIP free |
|--|--:|--:|--:|--:|--:|--:|
| Archived control | 23783 | 92160 | 169 | 159 | 434 | 2276 B |
| Archived fixed OH/CH | 23657 | 90112 | 171 | 166 | 438 | 1876 B |
| Phase-cache 4a4b03 control | 21397 | 89088 | 174 | 175 | 441 | 1844 B |
| Phase-cache fixed OH/CH | 21327 | 89600 | 175 | 176 | 439 | 1444 B |

Both models' source geometry remains unchanged; the tested Pro packages
all leave 27,464 bytes above the configured 8,192 B RAM-pool reserve.
Candidate lowers peak by 70 µs on the more relevant new reference but
actually repeats 512 more frames, has more late events, and finishes
fewer halves. The older control also has worse late events with the
optimization. The results fail acceptance; leave the production DSP,
nightly artifact, and installed hardware untouched.
