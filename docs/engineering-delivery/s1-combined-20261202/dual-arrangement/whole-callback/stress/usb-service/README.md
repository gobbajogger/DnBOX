# Accepted read-only USB service during unlike Pro playback

Exact Pro ELF a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a,
strict observer-free emulator 4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b.
Use the factory #656 A/#627 B stage, 8.5 s phase zero, exact pinned normal held-tape Play command and FM1_USB_SEND from probe.mjs fixture. Supply DNR3_CODEC as the absolute path to the checked-in dnr3.mjs matching the assert in the script. DNR3 section at physical NOR offset 0xb9000 was checked byte-for-byte against linked dnr3.bin before replay.

    node probe.mjs fixture > fixture.txt
    gzip -dc run.log.gz | node probe.mjs receipt 2

21 valid read-only STATE replies while playing; moving sequencer steps, stable source/channel/pattern metadata, one pinned HELLO and a deliberate bad-CRC STATE returning BAD; subsequent STATE succeeds. Maximum 72 guest ms polling-resolution enqueue-to-reply. Not a physical USB or exact ingress latency metric. No parameter writes and no controlled UI, LCD, radio, clock-input or UAC claim.

Exact before/after PCM and NOR; 352/669 failed physical DMA refills in both, guard 1 and 176 XRUN, baseline 13.788 ms versus USB service 13.790 ms. This is independently witnessed accepted USB load, not an improvement, release, or proof the whole system survives traffic. Use both board/order cases before qualifying a candidate.
