# Synth One native idle evidence — 2026-11-30

**Current results:** the [final native packet](final/README.md) records the
completed subnormal-tail fix and native call-boundary correction. This parent
packet retains the earlier cold-only checkpoint and the post-note case that
motivated the extension. The [blocked native checkpoint](blocked-3141134/README.md)
preserves the intervening target fault and its diagnosis.

The reviewed change reduces cold, silent callback time on both shipping targets.
This packet measures the unchanged native callback counters in the strict
360 MHz emulator. It does not qualify physical hardware or the full performance
workload.

A separate post-note capture remains expensive after its output becomes silent.
The reviewed change therefore establishes the cold-idle improvement below; it
does not establish low idle cost after a played note.

## Source and profile

- Baseline commit: `2743ed2dd109fb4ae555466b6134ef437923bef7`.
- Reviewed `firmware/src/dsp/s1c/s1c.c` SHA-256:
  `b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e`.
- Build: existing Nightly 0.0.31 direct-DMA development profile, compact Synth One,
  patch controls, split 906-program bank, in-app FITTAB, and no pad-calibration
  development mode. The version was replayed locally; no version was allocated.
- Native toolchain: JieLi Linux 20260730.1 / Clang 4.0.1, targeting
  `pi32v2 -mcpu=r3 -mfprev1 -ffp-contract=off`.
- Emulator: public `d4afcda318d3e66decfc51bf6e24b2272f6bc86b`, with the repository's
  archived DMA witness and public-emulator patches. The stock binary's SHA-256 is
  `ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9`.

[metadata.json](metadata.json) records source/dependency hashes and memory fit.
[observer-build.json](observer-build.json) records the exact emulator model-library
hashes. Each case records the application, ELF, package, input, and output hashes.

## Cold-idle results

All cases use Synth One on part A and Chicago on part B, stopped transport,
cleared pattern triggers, and an explicitly empty input script. INIT uses selector
0; factory program index 0 uses selector 1. The latter retains its authored
phaser mix `0.0925003141` and pan amount `0.9125000238`.

| Target | Program | Baseline mean callback | Reviewed mean callback | Reduction | Reviewed deadline share |
| --- | --- | ---: | ---: | ---: | ---: |
| Elite | INIT | 3,311.22 µs | 1,292.25 µs | 60.97% | 11.13% |
| Elite | Factory index 0 | 4,938.11 µs | 1,362.32 µs | 72.41% | 11.74% |
| Pro | INIT | 3,311.76 µs | 1,293.80 µs | 60.93% | 11.14% |
| Pro | Factory index 0 | 4,938.76 µs | 1,363.83 µs | 72.39% | 11.75% |

The scored interval is 3,000–5,960 ms of each six-second run, containing 255 or
256 consecutive completed callbacks. A callback renders 512 stereo frames.
The percentage uses the firmware's nominal 11,609 µs deadline. It is the elapsed
time of the whole callback, including its other work and nested interrupts;
it is not an isolated Synth One stage percentage or total device utilization.

For every baseline/candidate pair:

- The serialized project and all user-region input bytes match.
- Native RAM confirms Synth One kind 2, status 1, the requested program,
  stopped transport, no held keys, and six voices with zero gates, stages,
  and sustain flags. The selected state and effect settings match.
- All captured PCM bytes are zero and match byte for byte.
- The independent DMA witness scores 455 refills for factory index 0 and
  457 for INIT, with no incomplete/late refills or writes to the active bank.
- The input virtual NOR remains unchanged.

[comparison.json](comparison.json) contains full-precision results and relative
links to every case. Each case directory contains the result, callback CSV,
DMA JSONL and runner log. Complete RAM, NOR, ELF, application and PCM binaries
remain outside this text-only packet; the receipts retain their hashes.

## Post-note limitation

The same reviewed Elite image and factory program index 0 were run for 33 seconds.
USB MIDI channel 2 sent note 60 at 2,000 ms and released it at 3,000 ms. The runner
log confirms both USB events, and nonzero captured PCM confirms that the note
sounded. At the end, transport is stopped, held-key and arpeggiator ownership are
zero, and all six voice gates, envelope stages and sustain flags are zero.
The final second of PCM is entirely zero.

Despite that silent output, the final 255 consecutive callbacks, sampled over
30,000–32,960 ms, average **5,065.43 µs (43.63% of the nominal deadline)**;
the minimum is 5,012 µs and maximum 5,127 µs. The cold run of this same image and
preset averages 1,362.32 µs. There are no late callbacks and the DMA witness
reports no failed refills among 2,782 scored edges.

Native RAM retains 26 nonzero words among the sampled signal histories:

| History | Nonzero words | Observed values |
| --- | ---: | --- |
| High-pass filter `hp_y` | 4 | Positive subnormals |
| Compressor histories `cmp` | 10 | Positive and negative subnormals |
| Phaser histories `ph.rec` | 12 | Positive and negative subnormals |

Their absolute magnitudes range from approximately `4.20e-45` to `6.95e-42`.
These values fail the reviewed guard's exact-zero checks, so the guard cannot
admit this captured state. This is evidence of a remaining post-note idle case
in the emulator. No physical-device test was performed, and no signal history
was thresholded, erased, or otherwise altered for this
diagnostic. See the [after-note receipt](cases/candidate-elite-factory0-after-note/result.json),
[callback trace](cases/candidate-elite-factory0-after-note/callbacks.csv), and
[USB runner log](cases/candidate-elite-factory0-after-note/run.txt).

An additional eight-second baseline run checks whether a shorter fixture would
cover the proposed subnormal-only cleanup. Its final second of PCM is zero, but
six compressor detectors still hold normal values, up to `1.51e-10`. This is too
early to establish eligibility under a strictly subnormal rule. The measured
release constants and an exponential estimate put the slowest detector's entry
into the subnormal range near 22.56 seconds; that onset time is an estimate.

The audible PCM from that baseline run and the reviewed capture is **not byte
identical**: their nonzero spans begin and end at the same frame, but 52,890 of
257,546 interleaved samples differ, by at most 328 signed-16-bit counts. The
specific cause is unresolved. A common wall-clock USB schedule does not establish
identical native DSP entry state across code with different execution timing.
This packet therefore makes no native audible-PCM identity claim. The host
regression's comparison from identical seeded state supplies separate DSP
identity evidence. Details are in [after-note-probe.json](after-note-probe.json).

## Observer check

The shipping firmware compiles detailed `eng_prof` instrumentation out.
The sampler therefore reads the existing `x0x_dbg` structure after the runner's
unchanged 100,000-tick execution slices. It records a new half only after
`in_audio` becomes zero. It reads the emulator's RAM directly and does not
advance modeled time, access emulated peripherals, change scheduling, or write
firmware state.

The observed baseline factory-0 run and the unmodified runner produced identical
RAM, stereo PCM, DMA trace, virtual NOR, and LCD bytes. See
[observer-identity.json](observer-identity.json) and [observer.patch](observer.patch).

The public model uses eight internal ticks per CPU cycle. Its log therefore
prints a 2,880 MHz internal tick rate for a requested 360 MHz CPU. The witness
header and the script verify the scale; no clock acceleration is requested.

## Native fit

| Target | Baseline application | Reviewed application | Reviewed XIP free |
| --- | ---: | ---: | ---: |
| Elite | 552,592 B | 552,612 B | 60 B |
| Pro | 552,584 B | 552,604 B | 68 B |

Both images add 20 bytes. Data plus BSS remains 99,248 of 99,840 bytes; the
pool margin after the 8,192-byte reserve remains 688 bytes. App-tail usage is
1,293 of 1,312 bytes. [Build logs](build-logs/) record the native checks.

## Reproduction

Use stable source checkouts and put generated binaries and captures in private
output directories outside the repository. The scripts are portable; supply
actual dependency paths. `PAYLOADS` must contain the pinned `s1-906.pack`,
`published-controller.bin`, `slot1.img`, and `slot2.img`. These inputs are checked
or hashed by the runner and are not included here.

### 1. Build the firmware

From the chosen firmware checkout, with `JIELI_TOOLCHAIN` and `AC79_SDK` set to
the pinned dependencies:

```sh
export JIELI_DOCKER=0 X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_DEV_PADCAL=0
export X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1
export DNBOX_LOCAL_S1_906_PACK="$PAYLOADS/s1-906.pack"
export DNBOX_LOCAL_FIVE_BREAKS="$PAYLOADS"
export X0X_GEN_CACHE="$PRIVATE_OUTPUT/gen-cache"
dsp=docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
packet=docs/sound/synthone-idle-20261130/native
for model in elite pro; do
  python3 -B "$dsp/build-diagnostic.py" "$model" \
    --profile "nightly-direct-$model" --flags "$packet/nightly-direct-flags.txt" \
    --settings "$dsp/realtime-playback/direct-settings.json" --nightly-version 0.0.31
done
```

The flags are the checked-in realtime profile with both queued-DMA definitions
removed and `DNBOX_DIAG_S1_906_SPLIT=1` appended. The native build verifies the
pinned SDK files and its code/RAM/pool checks.

### 2. Build the input serializer once

Use the baseline checkout so both runs consume the same serialized inputs:

```sh
bash "$PACKET/build-project.sh" "$BASELINE_SOURCE" "$PRIVATE_OUTPUT/inputs"
"$PRIVATE_OUTPUT/inputs/project-builder" 0 "$PAYLOADS/s1-906.pack" \
  "$PRIVATE_OUTPUT/inputs/project-init.objects"
"$PRIVATE_OUTPUT/inputs/project-builder" 1 "$PAYLOADS/s1-906.pack" \
  "$PRIVATE_OUTPUT/inputs/project-factory0.objects"
```

The serializer calls the production preset selector and `project_save()`.
It does not construct substitute engine state.

### 3. Build the passive runner

Prepare the documented public emulator at `d4afcda31` with the archived DMA
patches and build `fm1-live` in release mode. The existing fixture documentation
describes those patches at
`docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/realtime-playback/direct-playback.md`.
Then reuse those completed model libraries read-only:

```sh
python3 -B "$PACKET/build-observer.py" "$EMULATOR_SOURCE" \
  "$EMULATOR_TARGET/release" "$PRIVATE_OUTPUT/observer" \
  --rustc "$RUSTC"
```

Add `--native-lib-dir PATH` if the release build used an external native-library
sysroot. The compiler must match the one that built the release libraries. The
script produces `fm1-live-idle`, a copy named `fm1-live-stock`, an observer patch,
and a build manifest in the chosen output directory.

### 4. Run each case

```sh
python3 -B "$PACKET/run-idle.py" "$SOURCE" elite factory0 "$CASE_OUTPUT" \
  --toolchain "$JIELI_TOOLCHAIN" --payloads "$PAYLOADS" \
  --project-file "$PRIVATE_OUTPUT/inputs/project-factory0.objects" \
  --runner "$PRIVATE_OUTPUT/observer/fm1-live-idle" \
  --expected-source-sha b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e
```

Use `init` and `project-init.objects` for INIT, and `pro` for Pro. Supply the
baseline source hash for baseline runs. To repeat the observer identity check,
use the same source and inputs with `--stock` and `fm1-live-stock`, then compare
the five output hashes in the receipts.

The runner snapshots the ELF and application before executing, validates their
native structure sizes, stages matching code plus identical serialized user
inputs into disposable virtual NOR, and verifies native state and silence before
writing the result. It does not invoke an installer, device tool or publisher.

### After-note diagnostic

The optional `--after-note --duration-ms 33000` sends USB MIDI channel-2 note 60
at 2,000 ms and releases it at 3,000 ms. It requires nonzero captured audio to
establish that the note occurred, then checks zero live ownership at the end.
It reports callback time over the final three seconds, last-second PCM silence,
and exact float words in the signal-history regions used by the silent guard.
It does not erase or threshold those histories. This is a separate diagnostic
from the cold-idle comparison above.
