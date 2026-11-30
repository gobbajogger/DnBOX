# Final native idle evidence

All five bounded native cases pass on source commit
`0b906ca25fa07c0e96c54f43e82fc23945719f52`: Elite and Pro cold INIT, Elite and Pro
cold factory program 0, and Elite factory program 0 after a played USB MIDI note.
The final post-note capture is byte-identical to the preserved cold-only
checkpoint throughout its audible output and silent tail.

The exact `firmware/src/dsp/s1c/s1c.c` SHA-256 is
`47829f6291290fe999226ee2c0b969bd8259f2a9f5b11544b8f308ddfb6086f6`.
[metadata.json](metadata.json) records the commit, source tree, native image and
ELF hashes, dependency references, build profile, and memory fit.

## Measurement scope

The images use the existing Nightly 0.0.31 direct-DMA profile, compact Synth One,
the split 906-program bank, patch controls, and in-app FITTAB. This is a local
version replay. The strict public emulator runs at a requested 360 MHz with
instruction skipping disabled and the DMA witness enabled.

The observer reads the existing `x0x_dbg` callback counters without modifying
firmware state or modeled time. The separate `dnbox_s1_silent_frames` counter is
decoded from captured RAM using each image's own ELF. The unchanged observer's
[identity control](../observer-identity.json) and [patch](../observer.patch) are
preserved in the parent packet.

These are whole 512-frame stereo callback times, including other callback work
and nested interrupts. Percentages use the firmware's nominal 11,609 µs deadline.
They are not isolated Synth One stage percentages, physical-device measurements,
or full-workload qualification.

## Cold-idle comparison against the original source

The original baseline is `2743ed2dd109fb4ae555466b6134ef437923bef7`.
Both versions consume identical serialized projects and user-region bytes:
Synth One on part A, Chicago on part B, stopped transport, cleared pattern
triggers, and no note input. Factory index 0 keeps its authored phaser, pan,
delay, reverb, and arpeggiator settings. Its arpeggiator has no held notes.

| Target | Program | Original mean | Final mean | Reduction | Original deadline share | Final deadline share | Final silent-path frames |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Elite | INIT | 3,311.22 µs | 1,312.75 µs | 60.35% | 28.52% | 11.31% | 234,752 |
| Elite | Factory index 0 | 4,938.11 µs | 1,384.92 µs | 71.95% | 42.54% | 11.93% | 233,728 |
| Pro | INIT | 3,311.76 µs | 1,313.43 µs | 60.34% | 28.53% | 11.31% | 234,752 |
| Pro | Factory index 0 | 4,938.76 µs | 1,385.63 µs | 71.94% | 42.54% | 11.94% | 233,728 |

Each final score uses 255 consecutive completed callbacks over 3,000–5,960 ms of
a six-second run. Native state confirms the requested program, no key or
arpeggiator ownership, six inactive voice gates/envelopes/sustain flags, and
stopped transport. Every final run has one boot and no recorded crash or late
callback. The original and final PCM captures are byte-identical all-zero output.

The DMA witness validates 457 refills for each INIT run and 455 for each factory-0
run, with no incomplete/late refill or active-bank modification. Input virtual
NOR remains unchanged. [cold-comparison.json](cold-comparison.json) contains the
full-precision values and relative links to all original, checkpoint, and final
receipts.

## Post-note comparison against the cold-only checkpoint

The prior cold-only source has SHA-256
`b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e`.
Both Elite factory-0 runs use exactly the same 33-second USB MIDI stimulus:
channel-2 note 60 starts at 2,000 ms and releases at 3,000 ms. The runner log
confirms enumeration before those events and confirms both messages. Nonzero
PCM establishes that the note sounded.

| Measurement | Cold-only checkpoint | Final source |
| --- | ---: | ---: |
| Mean callback, 30,000–32,960 ms | 5,065.43 µs | 1,378.36 µs |
| Mean deadline share | 43.63% | 11.87% |
| Scored consecutive callbacks | 255 | 255 |
| Total silent-path frames | 57,600 | 518,524 |
| Valid DMA refills | 2,782 | 2,782 |
| Failed DMA refills | 0 | 0 |

The final callback window is **72.79% cheaper**. The entire **5,701,632-byte PCM
capture is byte-identical**, including the played note and its decay, with SHA-256
`cd3d85db3ec40e6a29657cc02a63a59f225b4d6ce813fe3fb256158672012ae8`.
This comparison covers all 2,850,816 interleaved signed-16-bit samples; it is not
limited to the silent suffix.

At 33 seconds, both runs have no held-key/arpeggiator ownership or active voice
envelopes, and their final second of PCM is zero. The final image has one boot,
no recorded crash, no late callbacks, and no DMA witness failure. Its sampled
signal histories contain no nonzero normal or subnormal values. Four phaser
history words are the permitted negative-zero representation.

An independent [native state review](../../native-state-review/README.md) checks
the entire 5,344-byte runtime part. Exactly 26 float words change: 12 phaser,
four high-pass, and 10 compressor histories, each changing from a strict
subnormal to positive or negative zero. Every other runtime byte matches,
including parameters, voices, random seed, phases, coefficients and cursors.
The 470-byte widen buffer, 4,252-byte effect arena, and 2,152-byte spare delay
buffer also remain raw-byte identical.

The timing improvement is deliberately conservative. Output is already silent
earlier, while normal compressor detector values continue to decay. In this
fixture, the first callback after 20 seconds that stays below 2,000 µs for the
remainder of the trace completes at **22.562672 seconds**, or **19.562672 seconds
after note release**. That is an observed timing transition, not an instrumented
exact first-admission sample. The subnormal-only rule does not promise immediate
low cost as soon as output becomes inaudible.

[after-note-comparison.json](after-note-comparison.json) links both complete
receipts and records the timing transition, counters, PCM identity, and DMA
results. The [final USB log](cases/elite-factory0-after-note/run.txt) confirms the
stimulus.

### Limit of the PCM identity claim

The full native PCM identity above compares the final cleanup to the cold-only
checkpoint. An earlier exploratory comparison between the original source's
eight-second USB run and that checkpoint was not byte-identical during sound.
Its specific cause remains unresolved; see the preserved
[probe receipt](../after-note-probe.json). This packet does not claim native
audible-PCM identity between the original source and the final source. The host
regression's comparison from identical seeded state provides separate DSP
identity evidence.

## Native fit and call-boundary regression

| Target | Original application | Final application | Added | Remaining XIP space |
| --- | ---: | ---: | ---: | ---: |
| Elite | 552,592 B | 552,652 B | 60 B | 20 B |
| Pro | 552,584 B | 552,644 B | 60 B | 28 B |

Data plus BSS remains 99,248 of 99,840 bytes. Pool margin remains 688 bytes after
the 8,192-byte reserve, and app-tail usage remains 1,293 of 1,312 bytes.
[Elite](build-logs/elite.txt) and [Pro](build-logs/pro.txt) build logs record the
native gates. The remaining flash margin is small and requires future changes
to continue using the fit checks.

A preceding version passed fit but faulted on its first native callback because
a relative call crossed the copied render-code boundary. Its
[blocked checkpoint](../blocked-3141134/README.md) is retained. The final image
uses explicit absolute XIP entries for the helper. The independent
[native call audit](../../native-audit/README.md) rejects the failed ELF and
passes both final ELFs, checking 106 direct transfers and the two helper entries.
The original failing Elite INIT scenario was rerun successfully before the
remaining final scenarios were started.

## Reproduction and retained evidence

Use the portable scripts and pinned dependencies in the parent packet's
[reproduction instructions](../README.md#reproduction), but require this final
source hash when invoking the runner:

```sh
python3 -B "$NATIVE/run-idle.py" "$SOURCE" elite factory0 "$CASE_OUTPUT" \
  --toolchain "$JIELI_TOOLCHAIN" --payloads "$PAYLOADS" \
  --project-file "$PRIVATE_OUTPUT/inputs/project-factory0.objects" \
  --runner "$PRIVATE_OUTPUT/observer/fm1-live-idle" \
  --after-note --duration-ms 33000 \
  --expected-source-sha 47829f6291290fe999226ee2c0b969bd8259f2a9f5b11544b8f308ddfb6086f6
```

Omit the after-note options for six-second cold cases; use the matching INIT
project and `init` selector, or the `pro` target, as appropriate. Rebuild the
chosen source before running it. The source hash alone does not rebuild or
validate a previously generated image.

Each final case contains `result.json`, `callbacks.csv`, `dma.jsonl`, and a
sanitized runner log. [manifest.json](manifest.json) records the text-file hashes
and the consistency checks. Raw ELF, application, complete package, virtual NOR,
RAM, PCM and LCD captures remain outside this text-only packet, with hashes in
the receipts. No device writes or publication occurred.
