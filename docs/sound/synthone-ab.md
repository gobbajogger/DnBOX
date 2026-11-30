# Synth One factory A/B

## Nightly compact engine and 906-preset pack

On the SOUND page for either bass part, K5 selects the engine, K6 selects the
Synth One bank, and K7 selects a preset within the bank. K6 queues the first
preset in the selected bank. Each preset carries its authored arp division and
pattern into the DnBOX transport clock. A saved project's arp block still
restores its saved edits. INIT is available when the factory pack is missing.

The pack keeps the 0.0.28 preset IDs. In 0.0.27, BankA preset 43 was
`Atari Game` and 44 was `Let's Play`. The 0.0.28 pack puts
`Let's Play (Director's Cut)` at 43 and `Atari Game` at 44. If a project from
0.0.27 uses either position, check the recalled preset by name.

Run the three-second stereo comparison with the checked 0.0.28 `programs.s1pk`,
the verified factory build from the [reference testbenches](reference-testbenches.md),
and the extracted original 694-capture archive. The default comparison uses the
archive when all 144 ordered preset writes match. It renders the remaining
programs with the pinned full AudioKit graph. Use `--settled` for a separate
comparison after one idle frame in both arms, matching a synth that is already
running when the first key is pressed. The per-program report records both
channel scores and PCM checksums. The default compact renderer uses the
nightly Direct DSP flags and the portability paths for a single host thread.
The summary records those flags. Use `--profile generic` to reproduce earlier
compact host runs. Use native replay to verify the target's DSP execution,
CPU scheduling, and audio refill timing.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/host/run_s1c_nightly_reference.py \
  --pack /path/to/programs.s1pk --factory-build /path/to/factory-build \
  --archive /path/to/original-694 --output /path/to/new-output
```

## Earlier oscillator qualification

The acceptance limits in this historical comparison were an absolute RMS-level difference of at most **1 dB** and a log-spectral RMS difference of at most **3 dB** from 20 Hz through 16 kHz on each channel. The selector at that checkpoint exposed INIT and the comparison used the original effects graph.

## Harmonic oscillator in the full factory fixture

A fresh build of the pack-free harmonic oscillator ran against the original raw-table oracle with the original downstream effects. Both arms applied 144 ordered commands for each of 694 programs, played the six-note factory stimulus at 48 kHz, and generated 96,000 stereo frames per program. The candidate ran without opening a packed wavetable file. All 1,388 stereo PCM digests matched the recovered independent comparison. Left and right were scored individually with 2,048-sample Hann windows, 512-sample hops and a reference-relative −80 dB floor.

| Result | Value |
| --- | ---: |
| Programs inside both thresholds on both channels | 694 / 694 |
| Programs with byte-identical complete PCM | 492 |
| Largest absolute level difference | 0.000635 dB, right, *Soi ARP 7 Tcrushme* |
| Largest spectral RMS difference | 0.064061 dB, right, *The Pad* |
| Finite stereo frames per arm | 66,624,000 |

The host comparison qualifies the oscillator substitution in the shared original effects graph. The native INIT provider still needs the other factory voices, original control behaviors and a combined effects implementation within the stock memory budget.

From the root of the repository, use the restored factory build and the historical pack-free provider directory. The output directory must be new.

```sh
python3 experiments/sound-hardware-v1/factory-admission/replay_harmonic.py \
  "$FACTORY_BUILD" "$PACKFREE_PROVIDER" /tmp/synthone-harmonic-results
```

[Per-program stereo scores and PCM digests](../../experiments/sound-hardware-v1/factory-admission/packfree-stereo-694.jsonl.gz) · [Production program admission](../../experiments/sound-hardware-v1/factory-admission/README.md) · [Final widening-stage comparison](../../experiments/sound-hardware-v1/synthone-widen/README.md)
