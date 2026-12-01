# Shared floor, actual linked native probe

Reference: retained FMAC e21542a9 and its Elite ELF 22beb52a7e228f3042dcb1dd689a95c94042c7813239c5e0b1f0f657906324b7. Candidate must have the exact single-header change 69f75a6e… based on that reference, fitted and audited. The target runner authenticates both source/header and ELF, checks flags and pins the emulator.

```sh
python run.py --candidate-archive /path/to/audited/archive --candidate-sha256 "$elf_sha" --execute "$PWD/run01"
```

The primitive is called by its actual production symbol first in XIP and then from permanent copied SRAM. The same 10,477 distinct defined binary32 words are checked in each mode, including both signed zeros, minimum and maximum negative subnormals, both minimum normals, neighbors of −1 and ±2^23, negative 2^31 and positive 2^31's predecessor. A bit-level oracle constructs the expected raw word. No out-of-domain value is sent to the legacy conversion. Old and new opcodes are decoded from the linked ELF.

Cross-engine XIP cases call the real fm_wrap_pi, D8 floor_mul, D9 type-6 quantizer with hold/phase state, and UI pulse-wave evaluator. A separate case drives the actual UI disc through canvas tape capture and records the generated geometry bytes, including floor-derived bounds. The storage offset matches the production thin canvas rows and is checked against the linked cv_store size. Chicago calls the real FX2 compact initializer, cold selection and returned callback for Ensemble (type 3) and Decimator (type 22). The Decimator is a cross-engine regression: the source-visible standalone chi_crush_process has no standalone symbol in the retained ELF. The Ensemble paths through the shared turn-angle helper and a nonzero baseline floor-entry count is required. The test compares 96 stereo frames per Chicago mode plus the selected arena and state union. These narrow caller cases are separate from a whole-firmware realtime playback test.

## Executed result

Run02 passed in 26 paired batches. All 95,608 compared bytes matched. Each image executed both conversion instructions on 10,477 distinct defined binary32 words in XIP and again from permanent SRAM. All 20,954 raw results per image matched the independent bit-level oracle. Each linked wrap, D8, D9 and UI-wave caller ran 55 times; the two images each recorded 275 floor entries in this group. UI disc capture contributed 55 calls and matched independently checked floor-derived bounds. Chicago Ensemble contributed 288 calls over 96 stereo frames; the distinct 96-frame Decimator regression made zero floor calls as expected. Run02 receipt SHA-256 3c6905cb0faf219fe279af372af458863c91f62e9cf6bd517a23790fd4b0cbdd.

Run01 uncovered a compiler/emulator interoperability issue while the diagnostic was constructing a D8 argument. It emitted a dual-issue bundle with two writes to r0; the modeled result supplied negative zero for negative inputs. Run02 transports the intended binary32 duration explicitly and retains the independent oracle. Physical same-destination write priority remains unverified. The complete first failure, source, disassembly and original input words are preserved under run01 and run01-analysis. See run01-analysis/README.md for the limits of this finding and its production opcode inventory. Neither probe qualifies callback timing.
