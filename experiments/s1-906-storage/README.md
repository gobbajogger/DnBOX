# The 906-preset replacement: two-extent proof

This does not ship the old 694-preset bank or change the nightly. The new
catalog has 906 entries, 887 distinct ordered parameter payloads. Keep the
entries and bank positions even when the sound bytes match.

The existing C-compatible S1PK is 85,380 bytes (84 KiB at 4 KiB erase
granularity). It does not fit the former 60 KiB allocation. Removing the
19 duplicate payloads reduced a test S1PK to 83,964 bytes **before** the
catalog/aliases; dedup alone does not close the gap.

An alternative host-only column-rank/LZMA trial round-tripped 906 names and
130,464 exact parameter words in 74,908 bytes (76 KiB rounded). It has no
firmware decoder or resident workspace budget. Do not assume an LZMA
decoder or its decompressed state fits the keyboard.

With the independently measured five-BREAK offline layout, slot 1 uses
56 KiB and restored slot 2 uses 48 KiB (rounded). That leaves noncontiguous
24 KiB and 72 KiB tails; slot 3 is not counted. The current S1PK fits
statically across both (72 + 12 KiB), with 8 KiB for redundant directories
and only 4 KiB left for staging. That is not enough for full-image atomic
replacement and no device ownership has changed. The next target is
sector-level verified updates, named project dependencies and the flash
read/restore path; do not publish an overlapping fixed layout.

`split_variant.py` adapts a *copy* of the current C bit reader to cross an
extent boundary. It is a trusted-input experiment, not an untrusted-bank
parser. The test allocates prefix and tail separately; it runs the loaded
906-preset image against all ordered binary32 values at six split points,
including 72 KiB. A separate host build with the current compact synth
loaded and rendered every program (six notes per program, 0 silent and
0 nonfinite). That run recorded host timing overruns and is not the
nightly's hardware timing gate.

Run from this directory with the authenticated local inputs from the
existing full-catalog test:

```sh
mkdir -p src
cp ../../firmware/src/dsp/s1pack/s1pack.c src/
cp ../../firmware/src/dsp/s1pack/s1pack.h src/
python3 split_variant.py src/s1pack.c
cc -shared -fPIC -O2 -std=c11 -Wall -Wextra -Werror -fsanitize=undefined \
  -fno-sanitize-recover=all src/s1pack.c -o s1split.so
python3 test_split.py /path/to/pack-and-expectation
python3 roundtrip.py /path/to/full-catalog-inputs /path/to/five-break-layout-receipt.json
```

No source bank, pack, audio, or device bytes are included.
