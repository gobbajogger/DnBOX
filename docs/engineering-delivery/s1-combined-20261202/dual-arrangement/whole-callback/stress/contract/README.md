# Sustained unlike stress contract: executable now, honest scope

Recommended first new baseline: existing factory #656 A / #627 B (and exact
reverse), both Elite and Pro, 24 s +5 ms. Use one fresh staged image at a
time, the existing pair-656-627 project objects and no factory edits. Before
execution, hash full intended recipe, object, immutable staged seed, ready
ELF and actual runner. No change in note timing/FX/guard relative to short case
except phase +5 ms and duration. A later broader expansion must use matching
short/long settings and pin any other phase separately.

Run after disk/runner coordination, using existing one-case staging (and
an output name matching the case) from ../pair-656-627/README.md. Keep
$pre_run_seed as immutable original seed, not emulator-mutated output.

    bash "$R/witness-mixed.sh" "$cfg" "$model" p656-627-directpair 24000 5
    python3 -B contract.py "$model" 656 627       "$elf" "$runner" "$project" "$pre_run_seed" "$run"

Given actual artifacts, contract.py reads positive lane state from exact
ELF+RAM, checks the project wrappers against seed, independently rescores
raw DMA and PCM, reads timing/guard/XRUN metrics from exact symbols, and
requires at least 1,950 scored halves and the full 24 seconds. Measured
failures preserve a result labeled held_timing_pass=false. Malformed/missing
evidence fails closed; even a passing held result is never a release pass.

## Audit findings: what has been tested

The 178-row manifest specifies 24 s +5 ms #607/#518 and #657/#900 (six
held per lane), twin #827, multiple Chicago controls and additional
three-voice-per-lane cases. This is not 24-second qualification of the
most expensive newly known unlike cases in both orders. #656/#627,
#655/#460 and explicitly wet #627/#827 are present as 8.5-second phase-zero
cases only. #659/#867 short Pro evidence is not in the 178 manifest.
On the exact current #656/#627 image the short forward Pro/Elite peak
13.788/13.753 ms with 176 XRUN and 352/669 failed each; reverse Pro/Elite
13.201/13.195 ms with 176 and 351/669 failed each. These are not extrapolated
to 24 s. Existing #655/#460 paired 'sustained' subspans are sampled within an
8.5-second run, not proof of long clip or moments with XRUNs.

- Existing fixture: sequenced 808/909 and BREAKs, six held external notes,
  one Play keypress/release, some observed LCD traffic. Native terminal
  settings/meters prove requested load was active, not exact per-window
  concurrent contribution or nonzero wet returns.
- Authored #900+#900 and #35+#38 use distinct pinned authored presets and
  playback state; ARP readback and fired state can pass. ARP held roots
  and sequencer note count are not simultaneous audible voices. No added
  native accepted-event ledger or dedicated long authored release row yet.
- Existing witness-mixed.sh never sends Note Offs; therefore no separate
  retrigger/wet-tail qualification. Run held, authored, and transition cases
  separately rather than hiding cheaper stage duty cycle in a single average.
  Transition requires physical note-off and retrigger actually consumed,
  wet signal attributed after key-up, and overlapping kit/BREAK work.
- --usb --lcd-only and incidental display traffic are not a workload for
  user editing, incoming MIDI traffic, USB service, or concurrent external
  host/UI updates. A separate fixture must pin an actual edit/event stream
  and prove each response reached firmware (accepted USB ingress, processed
  MIDI, LCD command/frame changes and timestamps) during named heavy windows.
  Do not infer such load from runner flags, host-send tape, or incidental
  TIMER interrupt accumulation.

Raw observations are still required for the existing no-regression and
release parity gates; no new releases/stages/run were executed here.

## Complementary authored ARP/SEQ stress

Use the pinned, unmodified existing #35/#38 authored fixture on the same
strict baseline, 24 seconds at +5 ms, both boards, separately from held
and external-clock tests. The regular run may reuse the face-Play and
six held roots timeline. Generate the exact tape via:

    python3 -B authored.py plan pro > authored-35-38-24s.json

Historical terminal native evidence on both boards contains six held
root inputs and fired ARP per lane. #35 reports one active sequencer note
and one rooted voice at that snapshot; #38 reports six sequencer entries
but one rooted voice (factory mono). Even if the six-note gate is open, it
must not be reported as 12 simultaneous audible voices. Use dual #900 as
the distinct actual six-root-per-lane authored case, not as a substitute
for the #35/#38 clock modes/timelines.

Read base native terminal evidence with existing check-load.py using
target-layout.bin, actual ELF and terminal RAM, --programs 35 38
--roots 48 52 55 59 62 65 --arp-layout live-arp-layout.bin. Feed its output
to 'authored.py terminal'; this validates authored wet and terminal load
only, deliberately cannot promote to progress. At arbitrary endpoints
a legitimate gate-closed snapshot may need a verified native in-window
snapshot rather than changing the fixture/tape to make the terminal pass.

For actual sustained progress, first compile and A/A validate the existing
exact-Pro accepted backend observer overlay. Observe the interval from first
early callback to last late callback in ONE native run, using the pinned
FM1_DNBOX_ACCEPTED_ARP flags in its README. Preserve actual milestone
callback IDs and DUT timestamps rather than guessing from host elapsed
time. Select an early established window (around 5–9 seconds) and a
later established window (around 17–23 seconds) from same-run pinned
strict DMA/refill state. Then use:

    python3 -B authored.py progress <raw-observer-log> <exact-Pro-ELF>       <early-first> <early-last-exclusive> <late-first> <late-last-exclusive>

This reuses actual ledger parsing (512 contiguous logical render frames
per lane/callback, accepted synthesis backend returns only), requires
multiple distinct on/off samples in both windows on both lanes, and proves
logical native progress only. On both failing and clean firmware, presentation
DAC alignment, actual simultaneous sounded voices and FX returns remain
separate. No corresponding exact Elite observer port is claimed. Exact
Pro observer ABI note: original_runtime_arp sequencer structure at lane
+3808 with mStepCounter at +3816 (sequencerLastNotesCount +3829), nheld
+3876/fired +3878; step+accepted event tracing is stronger than snapshots.

External USB MIDI clock is supported by the runner and firmware, but
run as a distinct controlled profile. 'authored.py plan pro --clock
external-usb-candidate' outputs an exact 125 BPM, 24 PPQN tape (20 ms
period, Start/Stop, no local Play). Do not run it as qualifying evidence
against an unverified global clock source setting. Stage and pin the
actual saved Clock Source = EXT (or demonstrably locked AUTO) setting
and no TRS/BLE competing sources. USB ingress token/source acceptance
must be observed, including seq_clk_take USB source lock 1, queued + consumed
clock counts/start/stop, actual SEQ/ARP transport position and accepted
both-lane backend notes in early/late windows. USB 'out' trace alone is
sender intent; mode INTERNAL drops those messages. Include a separate
clock-stop/restart variant only with explicit applied transport evidence.
