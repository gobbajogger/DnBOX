# Forced wet preset-bank sweep: pairs 2 and 3

Production-saved projects, pinned stock firmware with the supported legacy controller, 906-preset pack and five BREAKs. Presets #863/#637 and #270/#627 use both lane orders. Direct MIDI starts one note per lane at 3.900 s, then the other five per lane at 4.900 s. The 8.5-second guest records six genuinely sounding roots on each lane, nonzero Delay and Room returns, all 11 tracks triggered in each drum kit, and an active BREAK meter. A full-wet callback that already had guard applied would be rejected as a coverage witness. These are short discovery replays, not a duration or release pass.

| Pro A/B | First measured full wet | Musical frame | 8.5 s peak | Independent misses / 669 | Firmware late |
|---|---:|---:|---:|---:|---:|
| #863 / #637 | 13.034 ms | 184832 | 13.038 ms | 298 | 149 |
| #637 / #863 | 12.487 ms | 184832 | 12.489 ms | 254 | 127 |
| #270 / #627 | 12.918 ms | 185344 | 13.024 ms | 297 | 149 |
| #627 / #270 | 12.586 ms | 185344 | 12.586 ms | 241 | 121 |

The callback state observed before and after matched exactly after swapping lane labels at each pair's first fully active wet callback. The 547 and 332 µs order differences are same-frame, same-observed-load differences, not a comparison of unmatched peaks. At the relevant physical edge, only 2,048 of 4,096 bytes were ready in every case. All four runs eventually applied guard. Every staged NOR capture was unchanged. The two pairs are separate from [pair 1](PAIR-1.md), and the authored profiles are separate from both.

## Rerun

- Set up the pinned clean Pro baseline, runner, stager, fixture compiler and local content as in [old-stage recovery](REBUILD-PRO-OLD-STAGES.md) and [pair 1](PAIR-1.md). Use [pair-project.c](pair-project.c) to generate each forced wet project with `DNBOX_FIXTURE_STRESS_POLYWET=1 DNBOX_FIXTURE_PRESET_B=Q make-bank-project 2 2 2 LAB/fixture/STRESS_POLYWET-P-Q.objects LAB/fixture/s1-906.pack 1 P 85`. Build and save the authored fixture separately with `DNBOX_FIXTURE_PRESERVE_FACTORY=1`; its presence never counts as a timed row. The old-stage emulator binary with stage and XIP observers both disabled is sufficient. Copy its built executable to `LAB/emu/target/release/fm1-live-bank` to pin it for every bank invocation.
- Generate the native layout array with the vendor compiler using the same build flags, additionally `--target=pi32v2 -mcpu=r3 -mfprev1 -ffreestanding` and the same include paths as the native application. Extract `.bank_layout` from the [probe source](native-layout.c)'s object via `objcopy -O binary -j .bank_layout <object> LAB/fixture/native-layout.bin`. The verified lane stride is 5,344 B, the voice stride is 184 B, and the program field is at 0xd10. Both model-specific ELF hashes and matching whole-project seeds are checked by the scorer.
- Copy the [Pro launcher](launch-bank-pro.sh), [scorer](score-bank-pro.py), [admission predicates](bank_load.py), [tests](test_bank_load.py), and [same-frame comparison](compare-bank.py) to the lab. Run the launcher for each order sequentially and score it with `python3 -B score-bank-pro.py P Q > proof-pro-P-Q.json`. Run `python3 -B compare-bank.py pro` to compare musical frames. The resulting receipts are small; do not put device images or raw sample captures on the branch. Use `python3 -B -m unittest -v test_bank_load` to check the forced wet admission, including the case that activates guard only after the callback.

[Machine-readable order comparison](bank-comparison-pro.jsonl) and raw score receipts: [863/637](proof-pro-863-637.json), [637/863](proof-pro-637-863.json), [270/627](proof-pro-270-627.json), [627/270](proof-pro-627-270.json). The Pro result covers four additional preset IDs in both lane positions.

## Elite replication

Both model builds show the same slower order for both pairs. Elite reproduces the Pro gap within 1 µs for #863/#637 and 13 µs for #270/#627. This confirms the order effect in both strict model builds, not physical hardware or an explanation of why it happens.

| Elite A/B | First measured full wet | Musical frame | 8.5 s peak | Independent misses / 669 | Firmware late |
|---|---:|---:|---:|---:|---:|
| #863 / #637 | 13.040 ms | 184832 | 13.083 ms | 299 | 150 |
| #637 / #863 | 12.492 ms | 184832 | 12.496 ms | 256 | 129 |
| #270 / #627 | 12.914 ms | 185344 | 13.034 ms | 296 | 149 |
| #627 / #270 | 12.595 ms | 185344 | 12.595 ms | 241 | 121 |

The same-frame order differences are **548 µs** and **319 µs**. All four Elite runs verified the full load before guard applied, missed that first full-load callback with only 2,048 of 4,096 bytes ready, and later showed guard. The corresponding [Elite comparison](bank-comparison-elite.jsonl) and receipts include [863/637](proof-elite-863-637.json), [637/863](proof-elite-637-863.json), [270/627](proof-elite-270-627.json), and [627/270](proof-elite-627-270.json). The confirmed stress screen now covers six preset IDs in both lane orders on both models across the first three pairs. It is not an all-bank or release pass.

For the [Elite launcher](launch-bank-elite.sh), use the model-specific source build profile, ELF and FWSC pins from [the earlier Elite fixture](../elite-factory-arp/README.md) and keep the ordinary lab path `LAB/stock-elite/smk37-elite/x0x.elf`. Bring in the hash-verified Elite donor as `LAB/fixture/donor-Elite.fwsc`, and make `LAB/fixture/stage-elite.py` from `stage.py` by substituting `donor-Elite.fwsc` for `published-pro.fwsc`. The exact Elite staged FWSC including the supported controller is `969777deee7961e5815d4d165ededd14d700f5cb55742eba8cdd4437e77a83af`, independently recreated from the verified clean firmware/donor and checked by the model-specific scoring path. Run four serial 8.5-second captures with the same saved project objects as Pro; score them with `python3 -B score-bank-pro.py P Q --model elite > proof-elite-P-Q.json` and compare using `python3 -B compare-bank.py elite`. The scorer's name is historical; its board choice and package/ELF hashes are explicit.
