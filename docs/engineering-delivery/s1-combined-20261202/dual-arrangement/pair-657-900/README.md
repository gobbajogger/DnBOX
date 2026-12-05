# Measure #657 and #900 without #867, including the swapped lanes

Held-note arrangement, phase zero, 8.5 seconds, pinned 360 MHz emulator and
independent DMA witness. A and B each sounded six held notes verified in
native RAM (48, 52, 55, 59, 62, 65). Both retain their authored Delay and
Room; both kits trigger all 11 tracks, with BREAK playing and the same five
loops installed. ARP is off for these two *held* workloads; these are not
authored-ARP qualification. NOR is byte-identical after each run.

| A + B | Elite base → attack | Pro base → attack |
| --- | ---: | ---: |
| 657 Lost in Space + 900 Parallel Sitcoms | 13.587 → **13.572 ms** | 13.593 → **13.576 ms** |
| 900 Parallel Sitcoms + 657 Lost in Space | 14.224 → **13.997 ms** | 14.219 → **14.013 ms** |

All eight runs activated the guard. Each had 176 firmware XRUNs and
352 failed DMA edges of 669 independently scored refills. The attack
change helps some peaks, not the primary failure. The swap costs 0.425 ms
on Elite and 0.437 ms on Pro in the attack candidate; it changes no XRUN
verdict. The individual #657 and #900 controls next to Chicago cannot be
added to estimate this workload, because that arrangement changes the
worker map as well as the work.

## Which synth was last

Separate passive Pro replays with identical DMA JSONL and PCM to
unobserved runs map existing publications to the scheduled DMA edge.
On the attack candidate, all 353 complete long spans (128 or more
frames) in each order's 176 failing callbacks used peer mask 0x0A:
core 1 does 808 then B, core 0 does 909 then A. Across those spans B's
render publication followed A's mix publication in 294/353 and
313/353 respectively. Median gap was +0.142 and +0.219 ms. This is a
readiness difference, not measured idle time. The first miss (edge 320 on Pro,
both lane orders) has 256+256 frames and B publishes
about 0.39–0.47 ms after A mix in both lane orders.

The peak in both Pro orders is edge 546, 24+232+256. In the two long
spans, #657 is the later synth publication in **either** slot: when A,
#900 has already returned before the A mix publication; when B, #657
arrives 0.636/0.714 ms after the A mix. A perfect counterfactual that
removes every positive B-after-A-mix gap still leaves 175/176 failing
callbacks above the physical DMA period in *each* order. This bounds
a B-only handoff change, not every possible scheduling change. The
guard first fired around 4.424 seconds from instantaneous render
time, not average load. The long-run deficit needs DSP cuts, not
moving the release limit or removing effects.

## Shared exact square sub experiment

Both synth programs use square sub-oscillators. Applied only the
already checked `../voice-square-sub.patch` and
`-DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1` on top of the attack candidate. Pro
peaks improved **13.576 → 13.459 ms** and **14.013 → 13.909 ms**, but
both still recorded 176 firmware XRUNs, 352 failed DMA edges and one
guard activation. Native Pro audit: 916 B XIP free, 688 B pool margin,
50,440 B permanent and 84,736 B delay-backed code, no extra queue.
All 906 host PCM/state digests and 13 directed live-edit cases match
the attack-only reference. The guarded native runs are timing tests,
not a complete sound-parity claim.
No shipping change. Even the best case remains 2.650 ms above the
10.809 ms release target. Preserve full sound when targeting both
lanes' generic oscillator/filter work and #657's wet path.

## Reproduce

Use the candidate source recipes in [solitude-residual](../solitude-residual/)
and existing tools, with project arguments
`DNBOX_FIXTURE_PRESET_B=900 project-scan 2 2 2 OUT s1-906.pack 1 657 85`
and reversed presets. Use the non-mixed `witness.sh` (two MIDI channels),
then `check-load.py --programs A B --roots 48 52 55 59 62 65`.
For observation, export the symbol words from `guard-words.py` and
point `pair-callback.py` at the passive run. Baseline and candidate
native evidence is in the two witness receipts. No distribution,
device writes or changes to defaults.

## Grouped renderer: unlike pair still misses on both models

Replayed #657 A + #900 B for 8.5 seconds at phase zero with the same
native grouped binaries as the sustained #827 + Chicago control.
Terminal native RAM confirmed programs and all six roots per lane,
Delay and Room on both lanes, both kits at 11/11, and five BREAKs loaded
with a nonzero BREAK mixer peak. ARP disabled for this held-note row.
Virtual NOR matched each input byte for byte.

| Model | Peak | Firmware XRUNs | Independent failed edges | First failed edge | Guard |
| --- | ---: | ---: | ---: | ---: | ---: |
| Elite | 12.964 ms | 168 | 335/669 | 323 | 1 |
| Pro | 13.019 ms | 170 | 337/669 | 322 | 1 |

Versus the earlier attack candidate, peak falls by 0.608/0.557 ms
and XRUNs by 8/6 on Elite/Pro, but the grouped candidate still misses
10.809 ms by 2.155/2.210 ms. This unlike pair does not depend on #867
or the dual #827 workload to reproduce the failure. Failed runs cannot
establish PCM parity; no implementation or release status changes here.

Independent DMA JSONL SHA-256 (Elite, Pro):

- `7e899832620ce2d305e18422577575077150c38b7310c17d3caeeac0f098cab4`
- `ee1852c9fa1d9417b3349cd5b24ba7abe70cb64636af32f8cdd39e02217ca950`

## Same-build Pro hot-path comparison

The passive stage replay for #657 + #900 and the passive instruction
profiles for #657 + #900 and dual #827 each matched their own ordinary
runs byte for byte in PCM, DMA trace, terminal RAM and NOR. The two
profiled peaks both partition 184 + 72 + 256 samples and use route 0x0A
(909 then A on core 0; 808 then B on core 1). Edge 378 reaches 13.019 ms
with #657 + #900 and 13.510 ms with dual #827.

| Grouped Pro workload | Generic voice fetches C0 / C1 | Room finish C0 / C1 | Phaser channel C0 / C1 |
| --- | ---: | ---: | ---: |
| #657 + #900 | 1,000,833 / 951,618 | 182,606 / 241,895 | 119,808 / 119,808 |
| #827 + #827 | 999,774 / 999,774 | 241,943 / 241,943 | 119,808 / 119,808 |
| #867 + #900 (prior control, route 0x06) | 951,541 / 836,628 | 241,582 / 241,622 | 119,808 / 119,808 |

The #657 and #827 core-0 generic function histograms share 999,205
fetches at identical instruction addresses (minimum multiplicity per
address); only 2,197 absolute fetch-count differences across the whole
function. #900 in unlike pair B vs prior #900 at a different route
shares 951,361, with 437 absolute differences. This is a shared
executed instruction footprint, not equal DSP inputs, state, or audio.
Generic stack memory instructions account for about 9–10% of these
fetches. Fetch counts rank code, not processor cycles or wall time.

For #657 + #900 the sum of positive B-publication-after-A-mix
intervals is 1.010 ms at this peak. Even deleting those intervals alone
would leave 12.009 ms vs 10.809 ms required. The equivalent dual
#827 bound is 1.005 ms. This does not bound all conceivable rescheduling,
but excludes simply advancing the existing B publication as a complete
fix. The common generic body is the next shared target; no code enabled.

## Paired band-limited triangle-to-square experiment (not enabled)

The shared two-oscillator leaf admits the live, smoothed waveform kinds
once, preserves the original ordered sample math and effect state, and
uses the previous general renderer for other waveform combinations.
[Exact tested patch](bl-k0-pair-frame.patch) is an opt-in diagnostic
on the grouped source with `-DDNBOX_DIAG_S1_BL_K0_PAIR=1`, not an enabled
firmware change.

Initial variants exceeded fast RAM; outlining the general fallback and
sizing both leaves brings it inside all Pro memory limits. The first
size-fitting image contained a relative call escaping the copied
renderer region and failed early boot. Forcing the refresh helper inline
removed the escaped call; vendor and independent decoders agree on
6,951 relative transfers. The fixed ELF SHA-256 is
`60e75c68d23d0c22dd700e0d489d5b0d369b1a1d0d6ed4df923266021065d9dd`.
468 B XIP free, 688 B above pool reserve, 50,880 B permanent code,
84,736 B delay-backed code, unchanged delay ring, zero audio queue.

Host PCM, voice state, RNG and LFO digests matched grouped reference
for all 906 presets and 13 live edits, with 5,340,287 and 140,166
paired-path admissions respectively. The 8.5 s Pro strict replays
verified actual presets, roots, FX, both kits and BREAK load, as well
as active/fired authored ARP for the #900 row. Virtual NOR unchanged
on all; clean #827 + Chicago DAC bytes match baseline exactly.

| Pro workload | Peak baseline → pair | XRUNs | Independently failed DMA | Guard |
| --- | ---: | ---: | ---: | ---: |
| #657 + #900 held | 13.019 → 13.404 ms | 170 → 176 | 337 → 352 / 669 | 1 → 1 |
| Dual #827 held | 13.510 → 13.366 ms | 175 → 175 | 350 → 349 / 669 | 1 → 1 |
| Dual #900 authored ARP | 13.743 → 14.275 ms | 165 → 166 | 329 → 332 / 668 | 1 → 1 |
| #827 + Chicago | 10.650 → 10.557 ms | 0 → 0 | 0 → 0 / 671 | 0 → 0 |

Do not enable this candidate. It makes the homogeneous held workload
slightly faster, but loses much more on unlike and live-ARP workloads.
The next diagnostic keeps the existing inline fallback and isolates
the exact quiet-phase simplification rather than moving general
oscillator execution behind a call. No physical hardware or release
changes.

## Preserve the inline renderer: exact quiet-phase mask only

[Isolated patch](bl-k0-quiet-mask.patch). Only
`-DDNBOX_DIAG_S1_K0_QUIET_EXACT=1` was set in this timing run.
Retain the entire grouped dispatcher and general waveform path.
Dividing both even unsigned-compare operands by two makes the phase
mask equivalent; the existing step bound ensures no compare limit
overflow. Directed and randomized quiet-guard proof: 182,000,000 matches.
The separate reflected triangle was host-exact across 268,435,457
binary32 candidates plus zero, but the combined native image exceeded
permanent SRAM, so it was not enabled in the measured image.

Measured Pro ELF SHA-256
`696dcf7e5e5e88a728bf51b39f8cd3a622928e579d0f29e78f23739722b5b615`.
164 B XIP free, 688 B pool margin, 51,196 B permanent and 84,736 B
delay-backed, zero queue; 6,977 independently verified transfers.
Host digests matched 906 presets and 13 directed live edits, with the
direct kind-0 path exercised 15,717,505 and 893,028 times respectively.

| Pro workload, 8.5 s | Peak baseline → mask | XRUNs | Independently failed DMA | Guard |
| --- | ---: | ---: | ---: | ---: |
| #657 + #900 held | 13.019 → 12.983 ms | 170 → 168 | 337 → 334 / 669 | 1 → 1 |
| Dual #827 held | 13.510 → 13.524 ms | 175 → 175 | 350 → 350 / 669 | 1 → 1 |
| Dual #900 authored ARP | 13.743 → 13.753 ms | 165 → 165 | 329 → 329 / 668 | 1 → 1 |

All three retained native replays completed after scratch copies were
deduplicated. Actual presets, roots, effects, both kits, BREAKs, authored
ARP when applicable, and unchanged virtual NOR were checked. No
meaningful net throughput gain; do not activate. No release or hardware
changes.

[Cycle-attributed three-pair comparison](cycle-attribution/README.md)
shows the dual #827 selected DSP work alone needs 11.281 ms even under
ideal equal two-core allocation of the same operations. Wait-only
rearrangement cannot qualify that case at 10.809 ms in this model.

## Isolated native minsize on the original generic body

[Opt-in source patch](generic-minsize.patch), only
`-DDNBOX_DIAG_S1_GENERIC_MINSIZE=1` added to grouped flags. No waveform,
routing or C arithmetic changes. Native Pro ELF:
`159dd79feb80e88d4d4d903e1629299450894bbe0e9b411c3ad839d160c51b01`.
The generic body shrinks 3,370 → 2,652 B; XIP free
148 → 868 B. Permanent copied code 50,484 B, delay-backed 84,736 B, no
audio queue, 688 B pool margin, 6,940 checked relative transfers.

| Pro 8.5-second workload | Baseline → minsize peak | XRUNs | Failed independent refills | Guard |
| --- | ---: | ---: | ---: | ---: |
| #657 + #900 | 13.019 → 13.196 ms | 170 → 175 | 337 → 350 / 669 | 1 → 1 |
| Dual #827 | 13.510 → 13.731 ms | 175 → 176 | 350 → 351 / 669 | 1 → 1 |
| Dual #900 authored ARP | 13.743 → 13.981 ms | 165 → 166 | 329 → 332 / 668 | 1 → 1 |
| #827 + Chicago | 10.650 → 10.692 ms | 0 → 0 | 0 → 0 / 671 | 0 → 1 |

All four runs verified actual load and virtual NOR unchanged. The clean
control's PCM differs when the guard changes state, so do not infer
native sound parity. The 720 B XIP recovery is real but the runtime
tradeoff is rejected. No defaults, release or hardware changes.

## Independent exact 808 and Room state cuts

Both are isolated diagnostics. No combinations, defaults, thresholds or
deployment are implied by these independent results.

### 808 cymbal high-pass state

[Two-stage patch](d8-cym-hp1-stage.patch) keeps the two hot recurrences
in their private body and combine loops. The third sustain stage
remains unchanged because its standalone register allocation spilled,
and the all-three native image exceeded XIP by 72 B. Exact host kits
matched output and DSP state across 8,404,765 frames and 6,336 forced
quiet-boundary cases in each of three configurations. Native body and
combine no longer call the per-sample high-pass helper; sustain still
does. Pro/Elite ELF SHA-256:

- `e95721476a0c36378e6a5f7053c5b41a116af1e8b2485742e5c68d494a9ac214`
- `be89343f2c51a90c0b22275cf960cbf8166ede2fcdd976e1f8a45e6c6065a7a7`

XIP free 68 / 60 B on Pro/Elite; pool margin 688 B, 51,200 B permanent,
84,816 B delay-backed, full delay ring and zero extra queue. Both
relocation checks passed for 6,976 transfers.

| Exact 8.5 s load | Pro baseline → candidate peak / XRUN / bad DMA | Elite baseline → candidate peak / XRUN / bad DMA |
| --- | --- | --- |
| #657 + #900 held | 13.019 ms / 170 / 337 → 12.889 ms / 161 / 322 | 12.964 ms / 168 / 335 → 12.931 ms / 162 / 323 |
| Dual #827 held | 13.510 ms / 175 / 350 → 13.443 ms / 175 / 350 | 13.487 ms / 175 / 350 → 13.453 ms / 175 / 350 |
| Dual #900 authored ARP | 13.743 ms / 165 / 329 → 13.683 ms / 163 / 325 | 13.769 ms / 165 / 329 → 13.684 ms / 163 / 325 |
| #827 + Chicago control | 10.650 → 10.663 ms / 0 / 0 | 10.660 → 10.663 ms / 0 / 0 |

The held cases score 669 independent edges per run, ARP 668 and clean
control 671. The three heavy rows invoke the guard once on each model;
the clean controls have no guard and identical raw PCM to their
controls. Actual load and unchanged virtual NOR verified.

### Room decimator state in place

[Room patch](room-direct-state.patch) retains all Room coefficients,
smoothing, network and arithmetic. It avoids copying six private float
words into and back from each single-frame helper call, without new
state or scratch. Red test caught no admissions; with the patch, host
PCM, voice, RNG/LFO and four Room decimator state fields matched for
906 presets and 13 live edits, with 6,698,058 / 245,024 admitted frames.
Pro ELF is
`1de3d20e4d9167e64846391071e9f9240659eb9d75e9796170c0c1d1541ff160`.
XIP free 260 B, pool margin 688 B, permanent 51,096 B, delay-backed
84,736 B, no queue, 6,977 relative transfers checked.

| Pro 8.5 s load | Baseline → Room peak | XRUN | Bad independent edges |
| --- | ---: | ---: | ---: |
| #657 + #900 held | 13.019 → 12.899 ms | 170 → 162 | 337 → 323 / 669 |
| Dual #827 held | 13.510 → 13.444 ms | 175 → 176 | 350 → 351 / 669 |
| Dual #900 authored ARP | 13.743 → 13.664 ms | 165 → 162 | 329 → 324 / 668 |
| #827 + Chicago control | 10.650 → 10.661 ms | 0 → 0 | 0 → 0 / 671 |

Strict replays used complete artifacts after an out-of-space capture
was discarded. All loads and unchanged virtual NOR verified. Clean
control guard stays zero and PCM matches exactly. All three heavy
rows still invoke the guard. Room alone is not a universal improvement;
a two-board combined experiment is separate. No physical hardware or
shipping changes.

## Combine exact 808 and Room changes on both models

Apply [the two-stage 808 patch](d8-cym-hp1-stage.patch) and
[the Room direct-state patch](room-direct-state.patch) to the grouped
source with Room's diagnostic flag. No other DSP or policy change.
Native Pro/Elite ELF SHA-256:

- `487fb39392aa2c7286f4d153ab3eac79c49dfdd5197fef578f5063ba7f570d8e`
- `8a3b846cc63fb5687b709aac2b6c5e7eed73ace8ed6c4180eff3969a3d1539e0`

Pro/Elite XIP free 180/172 B, 688 B pool margin, 51,096 B permanent
copied code and 84,816 B delay-backed, zero audio queue and the full
delay ring. Both copied-code verification passes included 6,976 checked
relative transfers. Virtual NOR unchanged. All 8.5-second tests verify
actual preset load, roots, Room and Delay, both kits, BREAKs, and ARP
where authored.

| Phase-zero 8.5 s | Pro baseline → combined peak / XRUN / bad DMA | Elite baseline → combined peak / XRUN / bad DMA |
| --- | --- | --- |
| #657 + #900 | 13.019 / 170 / 337 → 12.838 ms / 163 / 324 | 12.964 / 168 / 335 → 12.872 ms / 162 / 322 |
| Dual #827 | 13.510 / 175 / 350 → 13.394 ms / 175 / 350 | 13.487 / 175 / 350 → 13.396 ms / 175 / 350 |
| Dual #900 authored ARP | 13.743 / 165 / 329 → 13.641 ms / 161 / 321 | 13.769 / 165 / 329 → 13.644 ms / 160 / 319 |
| #827 + Chicago | 10.650 → 10.635 ms / 0 / 0 | 10.660 → 10.632 ms / 0 / 0 |

Dual held cases independently score 669 edges/run and dual ARP 668.
The control scores 671, with zero guard and byte-identical DAC output
on both boards against the exact grouped reference. Each hard row
still invokes the guard once. Failed output is not parity evidence.

### Matched 24-second, +5 ms shifted #657 + #900

| Model | Peak baseline → combined | XRUNs | Failed independent DMA edges |
| --- | ---: | ---: | ---: |
| Pro | 12.974 → 12.874 ms | 809 → 783 | 1,613 → 1,566 / 2,004 |
| Elite | 12.971 → 12.867 ms | 806 → 784 | 1,611 → 1,568 / 2,004 |

Full load and unchanged virtual NOR verified separately for every run;
one guard each. The longer run confirms a small savings on both models,
but the worst callback remains 2.065 ms over the release limit and
misses many refills. Combined remains diagnostic. No release, hardware,
sample, or installer writes.

Raw independent DMA SHA-256 (Elite baseline, Pro baseline, Elite
combined, Pro combined):

- `e8d594535f4df027343f8f67de84807f7551d0774f5228248770f5870243a314`
- `e23eeb466c856c1368555ab8072fb97ae47d29bfef5e41f6837b74b9b20f7523`
- `9e675c3f1add4103b95cc0cdaa25198135d39556a8ec9ed4e2ae77cd2b0159cd`
- `995ad8605879ee37aacc8612d3f42fe70e5b4876d7d051aaf2f136c4079c02ef`

## Predict quiet kind-0 phases across the existing eight-frame control interval

[Opt-in patch](bl-k0-horizon.patch), `-DDNBOX_DIAG_S1_K0_HORIZON=1`
on grouped baseline only (not combined with 808/Room). For a small
constant phase step, test whether the full eight-sample interval stays
in the stock quiet range without crossing the half-period wrap. Cache
only those two derived booleans in the spare voice byte, clear at
render entry or prepared updates, and keep the stock per-sample test
for every false hint. No PCM buffering, layout, control-rate or audio
algorithm change. Worker copies carry the hint with phase and countdown.

An independent math test checked 336,000,000 windows and all
502,423,680 samples on admitted intervals. Host tests required actual
hint use and compared against the old check on 15,353,212 bank and
799,547 directed samples. All 906 preset and 13 live edit audio/state
digests matched after normalizing only the derived byte (alongside
the existing baseline normalization).

Pro ELF `d316c526c3cdd49bf187fe027de621fc72225df9c9d49bcc7e8d98a016cab7e6`,
276 B XIP free, 688 B pool margin, 51,084 B permanent, 84,736 B
delay-backed, zero queue, 6,978 checked copied-code relative transfers.

| Pro 8.5 s | Baseline → horizon peak | XRUNs | Bad independent edges |
| --- | ---: | ---: | ---: |
| #657 + #900 | 13.019 → 13.034 ms | 170 → 168 | 337 → 334 / 669 |
| Dual #827 | 13.510 → 13.492 ms | 175 → 175 | 350 → 350 / 669 |
| Dual #900 authored ARP | 13.743 → 13.799 ms | 165 → 164 | 329 → 327 / 668 |
| #827 + Chicago | 10.650 → 10.655 ms | 0 → 0 | 0 → 0 / 671 |

Actual load, unchanged virtual NOR and byte-identical clean PCM
verified. Guards unchanged. Gains are small, two hard peaks grow,
and the release gate fails. Do not activate or treat it as a better
base than the independently checked 808/Room combined experiment.

## Broaden the combined load comparison and isolate the Pro route regression

The previously checked six hard peaks do not cover all reachable
combinations. Same phase-zero 8.5-second strict replays, full kits,
effects and BREAKs. Each run scored 669 independent edges; guard one
in every row. Virtual NOR unchanged. Both authored #35/#38 ARPs fired
with six held roots each; terminal active counts are 1 and 6, not
a dual six-voice steady-hold substitute.

| Workload | Pro grouped → 808+Room peak / XRUN / bad DMA | Elite grouped → 808+Room peak / XRUN / bad DMA |
| --- | --- | --- |
| #35 + #38 authored | 12.154 ms / 11 / 22 → 11.879 ms / 6 / 12 | 12.147 ms / 14 / 28 → 11.905 ms / 7 / 14 |
| #867 + #900 held | 12.726 ms / 153 / 305 → 12.876 ms / 156 / 311 | 12.975 ms / 167 / 333 → 12.873 ms / 156 / 311 |

The Pro #867 + #900 peak regression reproduces with either change
alone under normal planning (808-only 12.925 ms / 155 / 310;
Room-only 12.908 ms / 157 / 315). Read-only stage replays on both
natural variants match all four ordinary files including full PCM,
independent DMA, RAM and NOR. The original peak edge 373 runs
184+72+256 with mask 6 (808 and #867 on core 1); combined edge 372
uses the same geometry but mask 10 (808 and #900 on core 1).
They are different edges, so that observation alone does not
establish causation.

For a controlled routing test, the [existing force-only switch](force-dual-plan-combined.patch)
was applied to the exact combined source, scoped to the legal dual
synth selector. The two linked native app images have identical
symbols and code layout (besides the build-generated link ID); the
only five changed app bytes are that four-byte ID and the single
read-only mask. Both passed load, relocation and NOR verification.
The fixed clock, FX, notes and guard are unchanged.

| Pro diagnostic mask | Worst | XRUN | Bad independent / scored |
| --- | ---: | ---: | ---: |
| 6 | 12.611 ms | 139 | 276 / 669 |
| 10 | 12.844 ms | 155 | 309 / 669 |

Thus worker selection can account for the direction and more than
the 0.150 ms natural peak regression on this fixture, without
pointing to changed audio arithmetic. It is not a release fix:
mask 6 still misses the deadline and guard, and there is no evidence
that globally forcing a route is safe across paths. Keep both as
diagnostic only and retain the full-load release hold.
