# Controlled intervention: the 909 assignment at edge 340

On the exact Elite 313404e image, change one scheduler decision in the emulator, not firmware. At 0x0200d130 just after plan_pick, in callback 339's last 256 frames at drum frame 173,312, toggle only the 909 bit in the returned mask before the guest copies it into both its local register and shared byte. The opposite intervention in the other Bass order is the control. The same instrumented guest proved fixed program, tape and NOR, exact PCM/DMA through edge 339, equal musical callback start and exact observed Synth One state at its end. Mailbox proof confirms the 909 actually completes on the switched core. Unmodified negative test correctly recorded no intervention. All ten strict witness unit tests passed. No firmware, thresholds, latent buffers or defaults changed.

| Same-order A/B | Callback duration | Slack at physical edge 340 | First studied edge missed? | Whole 6.5 s independent misses / 496 |
| --- | ---: | ---: | --- | ---: |
| #900 in Bass B: move 909 off core 0 | 12.112 → 11.513 ms | −508 → +91 µs | Yes → No | 9 → 9 |
| #900 in Bass A: move 909 onto core 0 | 11.444 → 12.042 ms | +161 → −437 µs | No → Yes | 0 → 2 |

The dispatch choice explains about 0.6 ms and flips the first refill outcome in both directions. It is not a whole-run improvement: the slower arrangement's first miss moves one edge later, leaving nine total. Guard still activates. The saved traces show why to investigate the subsequent sequence of scheduler decisions, not ship a forced route or claim a real-time/all-preset pass.

Apply the intervention patch after both callback and mailbox observer patches. Pin the existing exact clean stage baselines in runs/ and use launch-swap.sh in the lab root with FM1_DNBOX_ARP_ONSET_STAGE=1 and FM1_DNBOX_909_ONSET_SWAP=6 for observed 2 or =11 for observed 900. Keep a single guest running at a time. Run verify-909-swap.py swap-runs. Emulator SHA-256 f354cd26f0d9b4eaf18490a26ce194de9b01381f7334e93f88778817be76eda3; verifier receipt SHA-256 75795345564edbbdeb2ecf36c21061a82ff2b2da4f9e1cede61b9af65a111209.
