# Stock DnBOX: what gates the hardest refill

Source 2a3223f2f495cc0861b1b5c08b46a7fa9ea0fb1d. Untouched guest code,
both native boards, both held lane orders. Same twelve sounding notes,
both synth Delay/Room, both drum kits (all 11 rows each), five BREAK
loops and global 909 send 85. Phase 0, 8.5 s. With RAM publication
observation on versus off in the same witness build, every pair's
PCM, DMA trace, RAM and NOR matched byte-for-byte. The observer
has no guest instructions and does not use single stepping.

* In all 274 complete two-span callbacks (548 spans) between
  4.6 and 8.35 simulated seconds, the peer mask was 0x0A:
  core 0 runs **909 → Synth A**; core 1 runs **808 → Synth B**.
  The same mask appears in all four absolute-peak refills.
* At the absolute worst 460 + 867 refill, Elite 13.865 ms / Pro
  13.860 ms, a sequencer boundary divides it into 20/236/256
  frames. With 867 on B, the last two B renders returned about
  **0.71–0.79 ms after A mixed**, so B gates the final ordered mix
  on each long stretch. On the 256-frame stretch, A returned
  about 4.06 ms after 909 published, and B about 4.32 ms after
  808 published.
* Reversed, 867 on A returns about **4.43 ms after 909** on the
  last 256-frame stretch, while B has already returned about
  **0.05 ms before A mixes** on the peak callback (24/232/256).
  Reversed peak 13.249/13.254 ms. Both held orders have 176
  firmware overruns per model. The same expensive patch is
  implicated on both sides, but landings are not fixed by patch
  alone: 808 or 909 prefix, mix order and event segmentation matter.
* To test a *generous bound*, subtract **all** the time from A's
  mix publication to B's mix publication in each 256-frame span
  and the **entire** first global tail. The worst residual across
  the clean two-span refills is still **12.217 ms** and all
  274 remain above 10.809 ms. Even eliminating both intervals for
  free does not qualify playback. This is a sample-level timing
  bound on those intervals only, not a prediction for every possible
  scheduler or broader pipeline change.

The ready marker is the bass-render return observed by the caller,
before the rest of the bass prep or mix. Prefix-to-return durations
are elapsed causal intervals, not isolated pure DSP times. In
particular, the 808 publication includes its upstream wait on
909. Core timings use the shared emulator tick clock. Event-sliced
callbacks are retained separately in the absolute-peak report and
excluded from the two-span bound.

## How to get more out of the existing budget

Use the permanent fast RAM recovered by cold Delay topology as
room for an exact kernel selected once per render span for the
common non-bandlimited band-pass path. Start with specialization
that actually admits both hard patches, but retain their different
FM/noise, morph and envelope states exactly. The prepared ladder
kernel does not cover them. Test each optimization where 867
runs on either core and keep the smaller safe ARP fallback.
A scheduler-only experiment is secondary: measure private 808
ready vs the 909 prerequisite, then test only overlap shown to
shorten the common tail without starving A or touching the
fixed order of bus additions. The data does not justify a fixed
mask or further tuning only B's wait.

## Reproduce the measurement

Follow the parent dual-arrangement fixture and the passive
observer setup in the parent README (4300..=8500 ms window).
The separate runner used for both observed and control replays:
SHA-256 df70cf5c0bb3dc47c329eb7e5933c7c5fbca50f82acf0321fafd4a72cddde865;
stock Elite ELF ad39834fe0f4e92b0db4973b81a9ecd7e4e0f3e6b4e8b494330751a9a3db6530;
stock Pro ELF 8be6969d00a5ce0511a2536a9fb173040c0d2fc0c794cbe481037bb453f9f8b0.
Set FM1_DNBOX_STAGE_WORDS to the space-separated symbol output
converted to comma-separated address:width pairs:

```bash
"$DNBOX_NM" -nS "$elf" | python3 critical-symbols.py > /tmp/critical.symbols
export FM1_DNBOX_STAGE_WORDS="$(awk '{print $1":"$2}' /tmp/critical.symbols | paste -sd ,)"
# Run witness.sh with and without that export, retaining the folders.
# Compare dac.s16le, dma.jsonl, ram.bin and flash.bin across each pair.
python3 critical-path.py /tmp/critical.symbols "$observed_run"
python3 hardest-refill.py /tmp/critical.symbols "$observed_run"
```

These are diagnostic results, not release or physical-board
qualification. No firmware behavior or build delivery changed.
