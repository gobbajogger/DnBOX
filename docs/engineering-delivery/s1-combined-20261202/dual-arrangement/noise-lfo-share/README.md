# Per-frame Synth One noise LFO lookup trial

This caches only the modulation lookup result, not the RNG draw or the
noise signal. It uses a dormant word in the engine's HFR state (guarded
by HFR off) without changing the engine layout. The scalar, lower
prefill and private upper worker each update their own lane cache
after their relevant LFO state is current. The scalar path refreshes
again after restoring the lower prefill's current phase or rolling
forward from the last committed upper tile on peer failure. Fallback,
noise gain, velocity, RNG order and DSP multiply order remain intact.

The experiment is opt-in. The host runner checks PCM, voice state,
the RNG and both LFOs across 906 patches unchanged and 906 with
directed noise route/gain and waveform edits. A smaller host case uses
the exact same assertions with the two committed-tile worker outcomes:
64 completed jobs and 68 jobs interrupted after one published tile,
requiring both prefill and worker use. Each comparison streams complete
bitwise observation records to SHA-256 to avoid scratch-space waste.
It does not compare the diagnostic scratch word itself.

## Native fit and reproduction

Neither the inline nor outlined helper variant fits in stock permanent
code RAM, even though the app has flash available. The outlined link
overruns the full 51,200-byte permanent region by 32 bytes. No linker
limit was relaxed. The inline variant fits after using the previous
cold Delay topology relocation, without shortening the delay ring.
This consumes 140 B of the 1,584 B reclaimed permanent RAM relative
to the cold-Delay-only comparator, and 144 B more app flash. Both
models retain a 688 B memory pool margin. Permanent copied code is
49,680 B, with 84,736 B lease-backed and no audio queue. App flash
remaining: Elite 1,660 B, Pro 1,668 B.

Use two checkouts at
`e4d35d497a97e46324760c6be0eabc36ab6e3570`. Keep one unchanged for
the host test; apply `noise-inline.patch` and the parent directory's
`delay-topology-xip.patch` to the other. Run:
```bash
bash run.sh STOCK CANDIDATE exact-906.pack new-test-directory
# Follow the parent directory's native reproduction with:
export DNBOX_FLAGS=/absolute/path/to/nightly-noise-flags.txt
```
For the native comparison, use Delay relocation alone as the baseline,
not the unmodified stock control. Retain the same 8.5 s fixture, phase
0, and independent DMA witness across both boards and all three loads.

## Full-arrangement results

Cold Delay comparator → same with cached noise lookup. Each row has
669 independent scored refill edges. Overruns count late renders,
while independent bad edges include incompletely written or actively
overwritten DMA halves; the figures are not interchangeable.

| Model | Presets | Peak (ms) | Firmware overruns | Independent bad edges |
|---|---|---:|---:|---:|
| Elite | 460 + 867 | 13.820 → 13.699 | 176 → 176 | 352 → 351 |
| Pro | 460 + 867 | 13.865 → 13.708 | 176 → 175 | 352 → 350 |
| Elite | 867 + 460 | 13.237 → 13.068 | 176 → 176 | 351 → 351 |
| Pro | 867 + 460 | 13.236 → 13.072 | 176 → 176 | 351 → 351 |
| Elite | 35 + 38 ARP | 12.150 → 12.118 | 16 → 16 | 32 → 32 |
| Pro | 35 + 38 ARP | 12.116 → 12.139 | 16 → 17 | 32 → 33 |

All six end-state load checks passed (both wet paths, 11/11 rows
each kit, five BREAK loops and sounding notes or actual ARP firing).
Emulated flash remained byte-identical. All six rows activated
the overload guard once. The changed DMA capture digests are not
used for DSP parity when banks miss refills; host state and PCM
comparisons are the parity evidence. Peak gain on the held cases is
121–169 µs, but worst peak is still 2.899 ms over 10.809 ms and
Pro ARP regressed. Do not enable the trial by default or publish it.

Next high-value probe: remove larger work from the generic oscillator
or FM path by measuring exact eligibility from the failing refill
windows. For the fixed non-bandlimited square-to-pulse morph, a lane
cache can precompute the three segment values with the original float
operations; leave phase conversion, both thresholds and all other
morph kinds unchanged. Avoid an isolated "cheap" filter microcut unless
it demonstrates a full-load benefit. Do not keep any candidate solely
because its peak is marginally lower while bad edges remain.
