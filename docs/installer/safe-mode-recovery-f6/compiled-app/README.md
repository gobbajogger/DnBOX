# Compiled complete-package FTR1 check

**PASS for Elite and Pro.** These checks use the actual published complete
0.0.28 packages from application source
`f6ecccfc94d31d619ef95c6207f66472d46d3679` and the exact recovery candidates.
The entire `flash.bin` payload in each recovery candidate equals its complete
baseline byte for byte.

Native instruction bytes and JieLi disassembly agree on the startup validator
call at `0x02057200`:

| Argument | Compiled value |
| --- | --- |
| FTR1 XIP pointer | `0x02098380` |
| Corresponding physical flash address | `0x0009C380` |
| Available room | 2,688 bytes (`0xA80`) |
| Magic | `0x31525446` (`FTR1`) |
| Payload length | 2,485 bytes (`0x9B5`) |
| Expected identity / CRC32 | `0xBCB5512E` |

The encrypted FITTAB sector starts at flash `0x0009BE00`. Decryption of the
exact package bytes yields the matching FTR1 header at sector offset `0x580`;
the payload's independently recomputed CRC32 matches. The table is inside the
encrypted application span and below the plaintext window beginning at flash
`0x0009D000`.

`compiled-ftr1.json` records exact package and application hashes, native
source equality, and both disassembly excerpts. Every native source hash
matches `../native-build.json`. The loader sources and native loader/OTA
outputs equal the previously reviewed recovery build; the only changed input
in that build manifest is upstream `tools/build.py`.

Run from the repository root, supplying the exact packages and native tools:

```sh
python3 docs/installer/safe-mode-recovery-f6/compiled-app/check-compiled-ftr1.py \
  --baseline-dir /path/to/complete-baselines \
  --candidate-dir /path/to/recovery-candidates \
  --objdump /path/to/toolchain/common/bin/objdump \
  --machine-elf /path/to/native/loader.elf
```

Baseline names are `elite.fwsc` and `pro.fwsc`. Candidate names are
`DnBOX-0.0.28.1-SMK37-Elite-recovery.fwsc` and
`DnBOX-0.0.28.1-SMK37-Pro-recovery.fwsc`. The script authenticates their hashes,
creates only temporary ELF wrappers for disassembly, and writes the report
and text excerpts here.

This verifies the compiled application/table relationship offline. It does
not establish the connected keyboard's flash contents or successful physical
startup. The original d42 application also explicitly configured a plaintext
window covering its external FITTAB address before validation; relocation
alone is not proof that the original window configuration was defective.
