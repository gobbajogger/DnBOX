# Linked generic control-tick proof

Reference is the FMAC Elite image e21542a9, ELF 22beb52a7e228f3042dcb1dd689a95c94042c7813239c5e0b1f0f657906324b7. The candidate must have exactly the frozen 143e35ec generic-outline source and differ only in s1c.c. Its audited, fitted ELF and independent SHA are required before execution.

```sh
python run.py --candidate-archive /path/to/outline/elite --candidate-sha256 "$elf_sha" --execute "$PWD/run01"
```

The 14 public cases compare both owners' complete semantic state and stereo output over serial, complete worker, prefix recovery, failure/decline, idle and moving controls. Ten directed groups call actual linked voice_run_generic on both sides. They cover the held and expiring countdowns, nine frames across six staggered countdowns, fractional mono and signed filter-mode casts, three code-copy states, nonidentical pre/post envelope state and PCM. The candidate must enter its linked helper at exactly the expected per-voice sample indices. The actual argument registers must carry the same owner and voice pointers as the enclosing generic call and the expected mono and filter values.

On each directed candidate run the emulator also watches one voice's real fenv word, at its address resolved from the reference entries and an offset statically verified in C. Changes are tracked instruction by instruction. At the actual control-helper entry PC, the last stored value must equal the post-envelope word recorded for that same sample, and differ from the injected stale value. The watched owner alternates by filter case. All other samples compare their recorded fenv and return in the complete native semantic record.

The runner assumes the candidate ELF retains the four source arguments in the standard R3 registers. The actual helper body and generic caller must be inspected at fit; a different compiler-internal calling convention calls for a documented ABI-derived observation rule. No timing estimate is derived from this test.

## Executed result

Run01 passed on the first execution, comparing 503,232 bytes in 24 paired scenarios with two owners each. All 116 direct control-helper entries matched their required per-voice call index, owner, voice, mono and filter arguments. Sixteen of these entries also had the selected voice's filter-envelope RAM word watched at instruction granularity; every one equalled the same sample's post-envelope result. The helper ran at 0x02006d54 in XIP and 0x01c0ebd4 after relocation. Receipt run01/receipt.json SHA-256 bdde6d80cd5ece90c9ba27bcd9681200554d6b90470798b402557df29dcd5ec7. This is a linked semantic and schedule check, independent of callback timing.
