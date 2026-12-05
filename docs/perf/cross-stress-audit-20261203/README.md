# Cross-stress coverage audit (not a release receipt)

Input firmware draft: 386fcdbe51984fc9804da8cfb9396d5fbfcdb4d2.
The inventory checks actual manifest definitions for both boards. It cannot
infer activity from a case name, nonzero lifetime counts, or a terminal
snapshot. No existing release or paired comparison row is removed.

| Subsystem | What is measured | Missing decisive cross-load witness |
|---|---|---|
| Synth One / wet DSP | Both-board held 12-voice unlike pairs, lane reversals, some long phases; #656/#627 hard long run has #627 Delay off. Both-wet #655/#460 has short captures in both orders. | Both-wet sustained both boards/orders; real continuous 6+6 sounding roots, time-local Room and Delay render activity; post-release wet attribution rather than wet knobs or isolated terminal state. |
| Note timing / ARP | Both-board forward #656/#627 accepts four same-owner releases and restrikes; authored #35/#38 24s Pro accepts early and late backend events, but misses 76/2,004 DMA and lacks physical note onset alignment and simultaneous 12-voice proof. | Both-board long authored tests, high-cost unlike orders, accepted note events bound to actual playback windows and expected polyphony; terminal ARP flags are insufficient. |
| Drums / BREAK / mix | 11/11 hit counters across some captures. In witnessed critical callbacks the 909 rim/clap bodies were absent, three sample lanes rendered, and part insert was inactive; five loop IDs in bank is not decoder activity. | Repeat a dense event burst with each of the five shipped loop identities, checked for decoder progress during high S1 activity. Apply actual sequencer accent bits, as opposed to only MIDI velocity; assert intentional hat choke ordering rather than impossible steady simultaneous hats. Observe real render state before/after both kits, BREAK and FX/insert. |
| UI / MIDI / transport | Pro #656/#627, USB+physical navigation: native views changed, DNR replies 21/21→18/21; independent audio 352/669 failed in both. Local play and raw MIDI note inputs don't prove external clock acceptance. | Combine native release/retrigger with accepted USB/UI in the same physical windows; split USB failures from audio results. Verify external ownership/F8/start/stop/continue against an internal-mode rejection control. Test UAC IN separately if supported; no UAC OUT or hardware claim. |

## Next diagnostics, in execution order
1. Record the 24-second +5ms wet #655/#460 before optimizing, using the
   unchanged input image and release clock, first Pro then other order/board.
   Do not inflate terminal witness into per-refill wet activity.
2. Combine the existing pinned USB/UI/transition tapes without duplicating
   Play or initial note-ons. Require exact expected replies, native panel
   changes, and each intended same-owner release/reattack. Use the same tape
   before/after any candidate. Do not treat the 18/21 old baseline as healthy.
3. Test dense drum/BREAK activation with both hard synth lanes. GM trigger
   channels are 10/11 and source states from the actual kit decoder and
   renderer must validate. The existing source fixture uses two tracks per
   step, all 16 BREAK steps, and slot zero in both banks. Add per-loop fixture
   variants and sequencer accents. Pick physical pressure points from exact
   observation, not the guest millisecond event timestamp. Preserve both
   independent phase cases and retain all meaningful tails after Note Off.

## Candidate comparison
For each proposed optimization, hold board, program order, preset data,
scene, event tape, phase, renderer semantics, and exact DMA cadence constant.
Bind the observer, image/ELF, tape, NOR, observed event/state trace, PCM, and
DMA results. Validate same-image observer A/A before relying on its timing
or state. Declare physical callback windows before scoring. Require actual
active voices, wet work, kit hits, and BREAK progress to overlap in the
specified windows, not just independent positives across a full run. Compare
event order, DSP output and state; where the baseline dropped DMA, don't
mistake the physical failed PCM for a correct audio reference. Score each
point individually: no new failing edges, no worse guard/XRUNs or service loss.
Final gate remains <=10,809 microseconds, zero XRUN, guard, and independently
failed DMA; no app or Nightly change.

The audited pair of manifests defines 182 release rows (91 recipes) and 38
comparison rows (19 recipes). Event family presence is not enough to prove
admission or overload. Releases still require the former suite and
separately qualified hard scenarios; this audit does not pass or weaken
either gate.

## First new run: unlike both-wet Pro, 24 seconds
On #655/#460 forward at +5 ms the strict emulator reports 12.030 ms,
99 firmware XRUNs, 196 of 2,004 failed independent DMA refills and one
guard activation. Checked native terminal state holds six roots per lane
with Delay and Room enabled and nonzero mix in both; each kit has all 11
historical hits. These are not claims every kit lane, loop, or wet path ran
simultaneously throughout the run. The simulator's redundant final NOR
writeback temp ran out of scratch; it reported zero flash writes, and the
retained NOR matched the input byte for byte. The completed, independently
parsed DMA/PCM streams and RAM were verified, then losslessly archived.
No candidate or release passed.
