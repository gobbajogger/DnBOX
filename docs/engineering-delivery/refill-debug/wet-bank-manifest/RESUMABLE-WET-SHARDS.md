# Run the forced-wet bank screen in bounded shards

The [manifest](README.md) plans 302 shards of six strict 8.5-second guest captures. Each shard keeps both Bass orders for each model/preset comparison together. The helper only handles the forced-wet stress profile; factory voicing, inserts and ARP need separate authored captures. A verified load with failed DMA refills is useful discovery evidence, not a pass.

Build the exact pinned lab in [the Pro recovery guide](REBUILD-PRO-OLD-STAGES.md) and [the Elite build and donor notes](PAIRS-2-3.md). Keep both verified stock models, model-specific stagers, the production host project generator as `LAB/fixture/make-bank-project`, the 906 preset pack, and the vendor-generated layout probe in the paths expected by the scorer. Use the strict observer build whose binary SHA-256 is `a19e3ebe167707cfee8f6073a181ff9813675efa530e8df21d1464043d3b0f55` at `LAB/emu/target/release/fm1-live-bank`. Do not mix timing from another runner build into this series. The revised strict-core scheduling reference is a separate diagnostic series until it is matched on representative workloads.

Generate the immutable stress manifest using the loader/rank recipe, saving it as `LAB/fixture/stress.csv` (its historical lab filename; the contents are JSON). With the paired sources in `LAB`:

```sh
python3 -B -m unittest -v test_bank_shard test_bank_load test_bank_clock
python3 -B bank_shard.py 3
python3 -B bank_shard.py 3 --execute
```

Without `--execute` the plan only prints. The executor compares against the canonical committed pair order, reserves a single guest lock, re-scores existing output rather than replaying it, and stores a scored receipt atomically only after the scorer succeeds. It refuses to overwrite a partial or mis-scored capture. Keep such raw evidence and retry in a separate diagnostic lab only after figuring out what failed. `--wait` waits for an already-verified lab owner to release the same lock. The storage preflight leaves at least 256 MiB plus 8 MiB per planned capture; witnessed raw rows consumed about 5 MiB each. Keep verified summaries and only explicitly selected raw diagnostics in durable storage; never crowd it with toolchains, duplicate executables or all raw bank captures.

The DMA scorer derives the exact number of due flips from the measured ALNK arm tick and the complete 8.5-second shot footer. It still requires every edge at its exact period, a verified bank geometry and a complete trace, with only the first two flips excluded as priming. Different legitimate startup phases can yield 671 or 672 witnessed flips without altering the guest shot. The #17/#346 forward proved 672, thus 670 scored. A truncated shot, late DMA arm, wrong preset or after-guard load does not count. Wall time includes bootstrapping and emulation; each shard's guest duration is exactly 51 seconds, not a promise of 51 seconds wall time.

## Corrected strict reference series

To use the separately qualified emulator behavior, install `LAB/emu/target/release/fm1-live-strict-peer` with SHA-256 `4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13` and run `python3 -B bank_shard.py 4 --series corrected --execute`. It uses the same stock firmware and input discipline, but distinct capture/proof names. Never substitute a timing receipt from one series for the other. [Shard 4](CORRECTED-BANK-SHARD-4.md) verifies that a corrected capture with the guard already active before full wet is stored as rejected, not passed or silently dropped.
