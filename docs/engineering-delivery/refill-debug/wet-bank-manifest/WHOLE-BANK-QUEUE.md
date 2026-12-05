# Run the whole 906-preset stress discovery as one resumable batch

One queue validates all 1,812 required short replays: 453 unlike pairs, two Bass placements, and both Pro and Elite. The 8.5-second diagnostic captures verify the actual six-voice-per-lane and wet load, not just the preset labels. A receipt can document a failed refill or rejected load; neither is a release pass. Use a separate one-minute stress for sustained heavy cases and the existing authored-ARP/release matrix.

The queue consumes the reproducible stress manifest from [the bank loader and pair plan](README.md) at `LAB/fixture/stress.csv`, SHA-256 `2f4e7dbf42fb8676c846f18c205b894c3aeec977f4f31e6427b127ef6fa6170d`. Copy the queue, launch and scoring scripts to the pinned lab root. Verify the stock images and corrected native runner via the launcher. New runs use their own output names. Old results are only reused after rescoring the matching runner, project, canonical input order and stock image. Presets with identical payloads still have distinct catalog IDs.

```sh
python3 -B bank_whole_queue.py
python3 -B bank_whole_queue.py --execute --max-new 12
```

The display gives pending versus scored rows. The runner takes the shared execution lock and saves atomic receipts. It refuses to overwrite an existing partial capture, and pauses before taking the last 264 MiB of free space. Retain the raw artifacts for this initial batch. The full queue does not mean running 1,812 emulator processes simultaneously; machine capacity still bounds each execution window. Continue from the receipts, not from scratch.
