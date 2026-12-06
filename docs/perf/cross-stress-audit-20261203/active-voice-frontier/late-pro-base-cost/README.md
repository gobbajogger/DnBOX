# Late sustained Pro instruction and base-cost attribution

Exact compact-meter #656/#627 24-second Pro firmware after the burst windows. Two separate observer replays match their canonical plain replay byte-for-byte across whole PCM, raw independent DMA trace, terminal RAM, and NOR, and have the same score. The capture window (ticks 38,776,637,774 to 38,876,907,854) spans three scheduled refill periods. The per-address counters agree on every C1 PC and all C0 counts except one extra `smc_poll` instruction at the observer boundary. These are emulator base operation charges, not wall time or time exclusively spent on the audio critical path.

| Core | Named work | Modeled base ms in window |
|---|---|---:|
| 0 | Generic synth voice | 6.917 |
| 1 | Generic synth voice | 6.465 |
| 0 | 909 renderer, excluding separate subroutine charges | 2.384 |
| 0 | Mailbox wait | 1.453 |
| 1 | Bluetooth controller XIP | 4.408 |
| 0 / 1 | Local Room finish | 1.287 / 1.091 |

Controller calls outside the firmware ELF were identified from the actual native address range, not attributed to synth or ROM. Most mailbox-wait instructions are the polling loop; no timeout was observed here. The aggregates do not indicate whether controller instructions overlap an audio job pending or executing. The next discriminating observation is a matched native wait/job/ACK timeline, retaining all wireless functionality. No firmware behavior or defaults changed; no release qualification.
