# Early oscillator endpoint certificate: host only

Keep the original oscillator order and unrolled fallback. For one exact, narrowly typed pulse/saw region, try advancing the inaudible oscillator's phase without its waveform evaluation. The admission checks exact upper balance, cached shape tags, a safe phase interval, bounded increments, normal finite gain, and valid interpolation. It does not hard-code a preset selection. It still evaluates the audible oscillator and uses the ordinary mix recurrence.

On the pinned newer tag33 generic source, the host verifier compares raw oscillator scalar bits and the entire voice object: **154,611** cases including **35,756** synthetic admitted cases. This is not a render PCM or native playback total. Tested with binary32 nearest-even, fast math disabled, explicit FP contraction disabled. Deliberately dropping the positive audible gain check causes the first test to fail signed zero (exit 134). Neither pass nor synthetic hit rate implies native admission, performance, memory fit, or preserved behavior across all presets.

```sh
bash run.sh /path/to/pinned-source
TEST_BAD=1 bash run.sh /path/to/pinned-source # signed-zero negative control
```

The source hash is enforced by the script, and its flags select the same source branches as the host reference. The native c320 timing diagnosis uses its own older exact images; do not treat these source identities as interchangeable. Next step is exact native admission by actual per-sample operands, then a same-layout no-op control and memory/call-range audit before considering a larger build. Keep firmware defaults unchanged.
