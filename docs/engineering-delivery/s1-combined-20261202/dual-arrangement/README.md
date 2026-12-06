# Replay two Synth One lanes in a full arrangement

These tools stage the exact pinned 906-preset pack and five BREAKs in
virtual NOR for the direct-refill emulator. **They never contact or write
to a keyboard.** Use the [native toolchain and emulator setup](../../synth-one-realtime-handoff/guarded-dsp/realtime-playback/direct-playback.md).
The versioned controller and virtual sample input are from model-matched
published test packages, not firmware assembled by this case runner.

Copy this directory's shell and Python files into an empty working
directory. Put a checkout of this repo under `src/`. Additional builds
can use peer checkout names without hyphens; scoring associates each
capture with the ELF from its named checkout. Export absolute
`JIELI_TOOLCHAIN` and `AC79_SDK` paths. Set `DNBOX_FM1_LIVE` to the
absolute path of the pinned, witness-patched executable (SHA-256
`591ec2546f9a646379d1947e17c386e29822620318ba45e90d5a146c1065785c`).

Download the two model packages listed for source
`360887d6ed20e288d152401b8ce2e122a53302ec` in the
[nightly manifest](https://gobbajogger.github.io/DnBOX-nightly/versions.json),
as `elite-published.fwsc` and `pro-published.fwsc`. The stage script checks
both package digests and the exact Synth One pack digest before using them.

```bash
python3 stage.py extract
bash fixture.sh
export DNBOX_NM="$JIELI_TOOLCHAIN/pi32v2/bin/nm"
sh src/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/build-layouts.sh \
  "$PWD/src" "$PWD/src/docs/sound/synthone-idle-20261130/native/nightly-direct-flags.txt" "$PWD/layout"
for model in elite pro; do
  bash build.sh "$PWD/src" "$model"
  python3 stage.py stage src "$model"
  bash witness.sh src "$model" p607-518 24000 5
  bash witness.sh src "$model" p518-607 8500 0
  bash witness.sh src "$model" p867-460-six 24000 5
  bash witness.sh src "$model" p867-460 8500 0
  bash witness.sh src "$model" p460-867 8500 0
  bash witness.sh src "$model" p35-38-arp 8500 0
  bash witness.sh src "$model" idle-dual 6500 0
done
python3 witness-score.py

for model in elite pro; do
  tag=smk37; [ "$model" != elite ] || tag=smk37-elite
  elf="src/build/nightly-direct-$model/$tag/x0x.elf"
  for pair in 867-460 460-867; do
    python3 check-load.py layout/target-layout.bin "$elf" "src-$model-p$pair/witness-0-8500/ram.bin" \
      --programs "${pair%-*}" "${pair#*-}" --roots 48 52 55 59 62 65
  done
  python3 check-load.py layout/target-layout.bin "$elf" "src-$model-p35-38-arp/witness-0-8500/ram.bin" \
    --programs 35 38 --roots 48 52 55 59 62 65 --arp-layout layout/live-arp-layout.bin
done
```

A `-six` suffix sends three held notes per lane. The unsuffixed playing
held-note cases send six notes per lane. Those fixtures explicitly disable
both arpeggiators. The separate `p35-38-arp` case uses each preset’s
authored ARP/SEQ settings, sends the same six input notes per lane, and
requires both units to fire. Its sounding polyphony is not the held-note
case's 12 simultaneous voices. The final arguments are duration in
milliseconds and a shared transport/MIDI onset offset. Compare only
phase-matched captures. Check the guard, firmware xruns and independent
DMA edge score as well as peak timing and the PCM hash; one zero counter
alone is not evidence of release readiness.

## Lane-order and live ARP qualification

At firmware head `64626ac690047a28ac4c195c7323eea7194286b8`, the
8.5 s phase-zero workload gave the following. Both programmed effects
were on per lane, all 11 rows of each drum kit triggered, and the BREAK
lane registered output in target RAM. For the held tests the verifier
read six held roots and the correct preset ID on each lane. For the live
ARP/SEQ run it read six roots held at the arpeggiator input and proof of
firing on both lanes, with patches loaded from the pinned 906 bank.

| Scene | Elite peak / overruns / bad DMA edges | Pro peak / overruns / bad DMA edges |
| --- | ---: | ---: |
| 867 + 460, 12 held notes, ARP off | 13,249 µs / 176 / 351 | 13,254 µs / 176 / 351 |
| 460 + 867, 12 held notes, ARP off | 13,865 µs / 176 / 352 | 13,860 µs / 176 / 352 |
| 35 (Upside Arp) + 38 (Rising Sons Arp), live ARP/SEQ | 12,192 µs / 17 / 33 | 12,146 µs / 16 / 31 |

All six runs engaged the unchanged overload guard once. The comparison
used the pinned witness source, separately built at another checkout
path (binary SHA-256 `cd00ed5a4bbad5755c6c50694ebd6a835a7f8e94b6be53abf2bf82733e400eea`).
It reproduced the existing 867 + 460 timings, counters and full raw
capture hashes on both boards. Treat the results as emulator workloads,
not hardware tests or proof of the worst case over all 906 presets.

## Find what crosses the first DMA deadline

On the clean witness-patched emulator checkout, apply
`passive-stage-observer.patch` and rebuild `fm1-live` separately. The
observer logs guest **stores** to named stage fields and snapshots at
the scheduled ALNK flips without changing guest instructions. Its
capture window is 4,300–4,500 virtual ms. The normal witness stays the
source of DMA coverage and remains a separate binary.

With the matching Elite ELF and normal staging above, copy the exact
symbol list to `stage-symbols.txt` and pass addresses and widths in the
same order. The observer expects input words within guest RAM.

```bash
elf=src/build/nightly-direct-elite/smk37-elite/x0x.elf
"$DNBOX_NM" -S "$elf" | grep -E ' (audio_xruns|eng_808_body|eng_c1_mask|eng_c1_next|eng_c1_waited|eng_guard_count|eng_job_arg|eng_stage|eng_do_master|eng_fx_done|eng_fx_n|eng_plan)$' > stage-symbols.txt
export FM1_DNBOX_STAGE_WORDS="$(python3 -c 'from pathlib import Path; print(",".join(a+":"+str(int(n,16)) for a,n,t,s in (l.split() for l in Path("stage-symbols.txt").read_text().splitlines())))')"
export DNBOX_FM1_LIVE=/path/to/separately-built-fm1-live
bash witness.sh src elite p460-867 4800 0
bash witness.sh src elite p867-460 4800 0
python3 stage-read.py src-elite-{p460-867,p867-460}/witness-0-4800
```

The phase-zero 12-voice runs on the same Elite firmware put the 808
and Bass B on core 1 (mask 10). At the first incomplete bank, both
bass mixes were already done, but the **global mixer FX** had published
only part of the second 256-frame stretch. The following genuine late
callback in each lane order was earlier in its work: only the two drum
kit mixes were done, and a synth render still had to finish.

| Held pair | First incomplete bank | Coverage | Global FX frames ready | Next partially written bank, stage |
| --- | ---: | ---: | ---: | --- |
| 460 + 867 | 4,421.625 ms, edge 320 | 2,048 / 4,096 B | 192 / 256 | Edge 322: synth work pending |
| 867 + 460 | 4,433.230 ms, edge 321 | 2,048 / 4,096 B | 120 / 256 | Edge 323: synth work pending |

Mixer FX is where the first deadline expires, not proof it caused the
sustained overload. Later missed refills already run out of time before
both synth mixes finish. These traces are causal diagnostics, not
another playback pass or physical hardware validation.

The separate observer and stock 4.8 s replays had byte-identical stereo
PCM, DMA trace, RAM dump and virtual NOR for each ordering. The observer
alone cannot qualify an optimization.

I replayed three diagnostics for 8.5 s using the unmodified stock
witness on Elite. They retain the same 512-frame refill period.

| Diagnostic | 460 + 867 peak / xruns | 867 + 460 peak / xruns |
| --- | ---: | ---: |
| Baseline, 24-frame FX chunks, automatic paired plan | 13,865 µs / 176 | 13,249 µs / 176 |
| 32-frame global FX chunks | 13,851 µs / 176 | not tested |
| 48-frame global FX chunks | 13,873 µs / 176 | not tested |
| Force Bass A + 808 on core 1 (mask 6) | 13,465 µs / 176 | 14,049 µs / 176 |

The two chunk tests reproduced the baseline failed edge and raw capture
hash on the tested ordering. The forced mask trades a 0.400 ms gain in
one order for a 0.800 ms loss in the other, without stopping overruns
in either. All three diagnostics are rejected. No player, guard,
firmware-build flag, or buffering change is made by this checkpoint.

## Split global mixer delay cost from its RAM code lease

Run the optional fixture with `DNBOX_FIXTURE_DELAY_AB=1 bash fixture.sh` before
staging. It verifies the additional object set differs by just one byte
(909 global delay send 85 → 0). Do not use the send-zero case to qualify
playback: the release reference is the original send-85 case. Stage
and score both with the pinned witness, Elite, phase zero, 8.5 seconds:

```bash
python3 stage.py stage src elite
for case in p460-867 p460-867-noglobaldelay; do
  bash witness.sh src elite "$case" 8500 0
done
python3 witness-score.py
```

For the no-lease diagnostic, use a second checkout at the same firmware
source with only `DNBOX_DIAG_DELAY_CODE_LEASE=0` in a copied direct flags
file, pass its absolute path as `DNBOX_FLAGS` for `build.sh`, then stage
and replay using that checkout's name. This changes link addresses and
start-up work, so it is a cross-check of the two same-image on/off
comparisons, not an instruction-by-instruction split of their peaks.
No candidate in this experiment disables the global delay or removes
the optional lease from the product.

| Elite diagnostic, 460 + 867 at 12 sounding voices | Peak | Firmware overruns | Failed independent DMA edges |
| --- | ---: | ---: | ---: |
| Stock image, send 85 | 13.865 ms | 176 | 352 |
| Same image, send 0 | 13.036 ms | 172 | 343 |
| No-lease image, send 85 | 13.875 ms | 176 | 351 |
| Same no-lease image, send 0 | 13.397 ms | 176 | 351 |
| Stock send 85, global FX built at -O2 without loop unroll | 13.894 ms | 176 | 351 |
| Stock send 85, scalar-unrolled phaser stage loop | 13.865 ms | 176 | 352 |

All cases tripped the guard. The two stock-image 8.5 s RAM dumps
verified the same six held roots and exact preset per lane, both lanes'
own Delay and Room enabled, all eleven rows of each drum kit triggered,
and audible BREAK. The no-lease send-85 peak is within 10 µs of the
normal send-85 peak. The same-image no-lease switch isolates a measured
478 µs peak difference attributable to the global-delay workload, but
separate maxima need not occur on the same refill. Removing that
workload does not cure the sustained synthesis overload. -O2 global
FX cost 112 extra flash bytes without improving overruns; the unrolled
phaser run reproduced the baseline PCM hash and deadline counts. Neither
alternative is adopted.

For lease attribution, use the passive observer as above, widen its
observation interval to 0–4800 ms, and set `FM1_DNBOX_STAGE_WORDS` to
the address of `fm1_delay_code_delta` followed by `:4`. Nonzero
publication was at 702.875 ms. With send 85 the pointer returned to
zero at 3564.322 ms, before the held notes; with send 0 it remained
nonzero past the first missed edges. Each 4.8 s observer run was checked
against the stock witness and matched stereo PCM, DMA trace, RAM, and
virtual NOR byte for byte for its own fixture.

Separate 4410–4530 ms PC sampling (no witness, diagnostic only) attributed
about 14% of each core's window to the generic Synth One voice kernel
and another 6% to its oscillator-pair leaf; the global mixer delay leaf
was about 2% of core 1. The next performance candidates should remove
work in the generic voice hot loop on both cores or overlap proven
independent work rather than reducing the global send or shortening
tails.

### Generic voice control refresh trial

Move the unchanged generic `voice_update_controls(s, v, 0, mono, ft)`
into a noinline `S1_GENERIC_CODE` leaf; call it only at the original KR
refresh point when `DNBOX_DIAG_S1_OUTLINE_KR` is active. The aim was to avoid
the refresh register frame on the other seven samples, as the prepared
path already does. The generic voice function shrank 2,382 → 1,384 bytes,
but its new leaf and padding made the Elite and Pro apps 32 bytes larger.
Both link audits passed at 51,156 B of permanent code, 688 B above the
8 KiB pool reserve, no queue, and 6,999 relative transfers. The route and
state host comparison enabled `DNBOX_DIAG_S1_OUTLINE_KR` on both sides
and matched PCM and voice states across 869 live generic polyphonic blocks
per side.

| Candidate, send 85, 8.5 s | Elite peak before → after | Pro peak before → after |
| --- | ---: | ---: |
| 460 + 867 | 13.865 → 13.843 ms | 13.860 → 13.841 ms |
| 867 + 460 | 13.249 → 13.246 ms | 13.254 → 13.258 ms |

All four cases still had 176 firmware overruns, one guard activation,
and at least 351 failed edges. Each verified both programs, twelve held
roots, both wet synth paths, all drum rows and BREAK. Not adopted: no
reduction in overruns, and the tiny peak movement does not justify the
code-size increase. Further work needs a larger change to the critical
path than moving this control helper or retuning global mixer chunks.

## Bound no-added-latency mixer-tail overlap

Before introducing an alternate mix buffer or changing delivery order,
measure how much of a 512-frame refill could be shortened by starting
its second render stretch during the first stretch's mixer tail. The
generous bound subtracts **all** the first tail's measured time, from
the worker-ready reset to its last 256-frame publication. No time is
charged for preparing the next stretch, preserving master/USB order,
or handing off the worker. Some of that tail already overlaps mastering
in the real implementation. Keep the second tail: it can't overlap a
third stretch in the same DMA half. This is not a speed estimate for
unrelated DSP cuts, or for a queue that adds output latency.

With the same pinned witness and fixtures, apply the passive observer
patch to a separate emulator build and extend its observation window
from 4300–4500 to 4300–8500 ms. Copy the two `fx-overlap-*.py` helpers
to the staging directory. For each model and each held-voice ordering,
run an ordinary 8.5 s witness first and retain its output directory
separately. Then run the observer on the exact same image and phase:

```bash
elf=src/build/nightly-direct-elite/smk37-elite/x0x.elf
"$DNBOX_NM" -S "$elf" | python3 fx-overlap-symbols.py > overlap-symbols.txt
export FM1_DNBOX_STAGE_WORDS="$(awk '{print $1":4"}' overlap-symbols.txt | paste -sd ,)"
DNBOX_FM1_LIVE=/path/to/observer/fm1-live bash witness.sh src elite p460-867 8500 0
python3 fx-overlap-bound.py overlap-symbols.txt src-elite-p460-867/witness-0-8500
```

The scorer takes the cost when `last_us` publishes, after the completed
refill counter increments. The two full-length tail publications belong
to that refill. Partial windows, callbacks containing shorter event
stretches, and unmapped fields are not treated as complete. Measure
only 4440–8350 ms so the actual sustained twelve-voice section is covered.

| Board and lane order | Full two-tail refills | Maximum first-tail window | Worst remaining even if that whole window is hidden | Still over 11.605 ms |
| --- | ---: | ---: | ---: | ---: |
| Elite, 460 + 867 | 71 | 0.521 ms | 13.027 ms | 71 |
| Pro, 460 + 867 | 71 | 0.518 ms | 13.021 ms | 71 |
| Elite, 867 + 460 | 71 | 0.524 ms | 12.308 ms | 71 |
| Pro, 867 + 460 | 71 | 0.524 ms | 12.303 ms | 71 |

All four cases retain the exact 12 held roots, both synth Delay/Room
paths, both kits, BREAK, and global 909 send 85. Matching stock and
observed runs reproduce DAC PCM, the independent DMA trace, RAM and
virtual NOR byte-for-byte. The observer doesn't change guest code.
Even perfect coverage of this overlap window alone would not meet
the DMA period, let alone the 10.809 ms target. In the slowest sampled
case at least 2.218 ms more would still have to come out of the
critical path. This rules out pursuing next-stretch/mixer-tail overlap
as the primary fix; it does not rule out using spare time inside the
two lane-render jobs as part of a larger improvement. No shipping
firmware or effect schedule was changed.

## Exact envelope attack reuse and band-pass cutoff cache trials

The generic path previously cached the ADSR input only when both held
envelopes were already in decay. A long attack also has a fixed target
of 1. Using the existing conservative attack bound, the prototype
reuses the two original input multiplications for a span that cannot
reach the transition sample. Decay still needs its own sustain control
to be at an exact smoothing fixed point. Each envelope is qualified
independently: requiring a fixed sustain even during attack admitted
none in the focused check. No note or envelope timing changes.

The first native build of the broader admission overflowed the
permanent RAM code island. Sharing the existing repeated threshold
predicate as a single noinline function fits and reduces permanent
code and app flash by 208 B per board. The other experiment combines
that change with per-voice reuse of the exact band-pass coefficients
on an unchanged clamped cutoff, only when resonance is bit-stable and
has no attached LFO. It clears the cache every render span and stores
the key in existing prepared-lowpass scratch that is unused for this
band-pass path. The combined variant saves 48 B versus the reference.
Neither changes persistent RAM, queue depth, nor the 688 B pool margin.

These are two **alternative patches**, not a stack. Apply one to a
clean native checkout and use the exact direct flags plus
`-DDNBOX_DIAG_S1_ATTACK_DRIVE=1`. For the combined patch, also add
`-DDNBOX_DIAG_S1_BP_CUTOFF_CACHE=1`.

```bash
git -C candidate apply /path/to/voice-attack-fold.patch
# Or apply voice-attack-bp-cache.patch, with both flags.
sh /path/to/run-voice-attack-checks.sh src candidate s1-906.pack new-proof-dir
# Set S1_ATTACK_BANDPASS_CACHE=1 for the combined host comparison.
```

The host comparison passes on all 906 preset entries including live
control changes and note release: 18,098 generic polyphonic blocks
with exact stereo PCM and voice states (except named scratch keys).
It confirmed 14,820 eligible attack voice-spans and the same 1,186
completed attack transitions against each baseline. Both candidate
images pass the native relocation audit for Elite and Pro.

Results, peak ms / firmware overruns, phase 0, 8.5 s, stock independent
DMA witness:

| Model and arrangement | Reference | Attack reuse | Attack + BP cutoff reuse |
| --- | ---: | ---: | ---: |
| Elite, 460 + 867 | 13.864 / 176 | 13.439 / 176 | 13.478 / 175 |
| Pro, 460 + 867 | 13.843 / 176 | 13.442 / 176 | 13.454 / 175 |
| Elite, 867 + 460 | 13.258 / 176 | 13.179 / 175 | 13.086 / 174 |
| Pro, 867 + 460 | 13.252 / 176 | 13.199 / 175 | 13.151 / 175 |
| Elite, authored ARP 35 + 38 | 12.172 / 13 | 12.142 / 18 | 12.101 / 18 |
| Pro, authored ARP 35 + 38 | 12.162 / 18 | 12.132 / 18 | 12.159 / 18 |

Both variants still engaged the overload guard. The held-note runs
verify six held roots and exact preset on each lane, both lanes' own
Delay/Room active, both kits with all rows and audible BREAK. The ARP
test verifies six input roots and actual authored ARP/SEQ firing per
lane, not twelve simultaneous voices. The lower ARP peak on Elite does
not offset the increased overruns. No candidate is enabled in firmware
or qualified for release. Retain the tested source separately as an
optimization building block; leave the gate, default and Nightly alone.

## Restrict the attack reuse path to four or more held voices

In each generic Synth One span, only enable the new attack admission
when at least four of the six slots are in the held stage. Sparse
spans keep the original decay admission. Compare the separated count
in the delay-backed code area with a count folded into the existing
voice-retirement scan. These are independent alternatives, not patches
to stack. Apply either `voice-dense-attack*.patch` to a clean checkout;
add `-DDNBOX_DIAG_S1_ATTACK_DRIVE=1 -DDNBOX_DIAG_S1_DENSE_ATTACK=1` to the
direct profile and set `S1_ATTACK_DENSE=1` for the host comparison.

Both host comparisons match stereo samples and dynamic state while
varying requested polyphony from one to six across all 906 preset
entries. They exercise 14,981 generic polyphonic blocks, preserve 776
attack transitions and log 5,844 admitted attack voice-spans with
zero admissions below four notes. Both models pass the native copied
code audit, with 1,708/1,716 B XIP free for the separate count and
1,772/1,780 B for the fused count; no change to the pool reserve.

| 8.5 s, stock DMA witness | Reference peak ms / overruns | Separate count | Fused count |
| --- | ---: | ---: | ---: |
| Elite, 460 + 867 | 13.864 / 176 | 13.451 / 176 | 13.464 / 176 |
| Pro, 460 + 867 | 13.843 / 176 | 13.445 / 176 | 13.475 / 176 |
| Elite, 867 + 460 | 13.258 / 176 | 13.167 / 175 | 13.182 / 175 |
| Pro, 867 + 460 | 13.252 / 176 | 13.193 / 175 | 13.202 / 175 |
| Elite, authored ARP 35 + 38 | 12.172 / 13 | 12.152 / 16 | 12.161 / 18 |
| Pro, authored ARP 35 + 38 | 12.162 / 18 | 12.130 / 15 | 12.187 / 17 |

The four-note gate keeps most of the held-note speedup but does **not**
remove the Elite authored ARP regression. Do not equate exact audio
math or no host admissions on sparse spans with timing equivalence in
linked firmware. Both variants are rejected as defaults; their tests
and source are retained. The tables above report the exact current
branch reference, not a result borrowed from an earlier image.

For the coverage check, also set `S1_ATTACK_DIRECTED=1`. The basic
all-906 replay stops at block 42 and thus never ran the original
source's eleven late edits. The directed mode keeps notes held to
block 85, asserts a sounding voice at each of those edits, and
requires all eleven edit bits for each selected program. Both dense
candidates pass that extended state/PCM comparison separately from
the all-bank run.

## Independent follow-up trials

See the [ranked work map](optimization-frontier.md) for all six
optimization areas, which costs remain on the critical path and the
next measurements to avoid guessing. The patches below are
diagnostic alternatives; they are not enabled in the reference.

- `voice-bp-mac.patch`: replace native band-pass arithmetic with the
  existing two-round PI32 MAC primitives, preserving multiply and
  subtract order. Both board layout audits pass and the 906-entry
  host comparison is byte-exact. XIP: +16 B free on both models.
- `voice-square-sub.patch` + `-DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1`:
  square sub uses only the sign, so skip the sine interpolation with
  the equivalent phase predicate. The 906-entry host comparison
  passes. The accompanying `square-sub-boundary.c` verifies 67,108,864
  boundary predicates against the actual table, at O0/O2 without FP
  contraction for both const and boot expanded tables. Both native
  layout audits pass; this costs 48 B of flash.
- `room-committed-closure.patch` + `-DDNBOX_DIAG_S1_ROOM_COMMITTED=1`:
  the flag alone **cannot boot correctly** with this layout. A copied
  caller branches to the XIP helper at the wrong relocated address.
  Move the 50 B admission helper into the permanent copy and rerun
  the audit before running the native witness. The audited version
  retains exact Room parameters. The previously tested host
  geometry/tick comparison is a separate correctness receipt.
- `delay-topology-xip.patch`: move the cold topology/resampling code
  to XIP and use absolute entries from copied callers. It saves
  1,584 B of permanent code RAM on both models (51,124 → 49,540 B),
  spending 16 B of app flash with delay length and pool reserve
  unchanged. Both board audits pass. A separate host run edited
  delay time and feedback while rendering each of the 906 programs:
  exact stereo PCM and voice states. This does not certify target
  timing during live topology edits.
- `delay-topology-xip-hot-mixer.patch`: includes the preceding cold
  change and spends 1,180 B of the reclaimed permanent space on the
  active global delay leaf and its tap, sine and saturation helpers.
  Audited permanent total: 50,720 B. Do not stack the two patches.

### Matched results for the independent trials

Each cell is peak ms / firmware overruns, phase 0, 8.5 s.
All cases retained one guard activation, had failed independent
DMA edges, and their native RAM verified the requested scene.

| Board / workload | Reference | BP MAC | Square sub | Committed Room | Cold delay to XIP | Hot mixer delay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Elite 460-867 | 13.864 / 176 | 13.858 / 176 | 13.884 / 176 | 13.874 / 176 | 13.820 / 176 | 13.872 / 176 |
| Elite 867-460 | 13.258 / 176 | 13.242 / 176 | 13.277 / 176 | 13.235 / 176 | 13.237 / 176 | 13.242 / 176 |
| Elite 35-38-arp | 12.172 / 13 | 12.167 / 16 | 12.158 / 17 | 12.150 / 16 | 12.150 / 16 | 12.173 / 19 |
| Pro 460-867 | 13.843 / 176 | 13.854 / 176 | 13.866 / 176 | 13.835 / 176 | 13.865 / 176 | 13.863 / 175 |
| Pro 867-460 | 13.252 / 176 | 13.234 / 176 | 13.271 / 176 | 13.229 / 176 | 13.236 / 176 | 13.249 / 176 |
| Pro 35-38-arp | 12.162 / 18 | 12.190 / 16 | 12.188 / 19 | 12.141 / 16 | 12.116 / 16 | 12.170 / 16 |

None of these isolates resolves the sustained held-note misses.
Keep code placement available for a larger hot-path improvement,
but do not ship the relocation without live target delay edits
and the full timing gates. Cold-code RAM savings are a capacity
result, not a 1.55 KiB audio buffer gain or a dropout fix.
