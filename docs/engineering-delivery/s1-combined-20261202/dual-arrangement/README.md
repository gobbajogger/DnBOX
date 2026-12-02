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
