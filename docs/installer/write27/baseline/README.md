# Offline evidence: installer request 27

This is a diagnostic reproduction, not a firmware fix or a physical-device diagnosis.
It invokes the real portable C loader and OTA parser from a caller-provided firmware
checkout. The flash device is an in-memory byte array; no hardware is accessed.

## Run

```sh
python3 run-replay.py /path/to/DnBOX \
  /path/to/0.0.26-pro.fwsc /path/to/0.0.28-pro.fwsc
python3 run-replay.py /path/to/DnBOX \
  /path/to/0.0.26-elite.fwsc /path/to/0.0.28-elite.fwsc
```

The first argument is the firmware repository root (containing `firmware/` and
`tests/`), at source commit `d42b93372037b3e7735ce94f38ac7d5494b563ac`.
The runner verifies all seven source dependency Git blob hashes, both package
SHA-256 values and sizes, and same-model package pairing against `manifest.json`.
It compiles into a temporary directory and removes the native executable on exit.
`--output PATH` optionally saves the complete successful replay log. No firmware
source or package bytes are vendored here.

The runner requires Python 3 and a C compiler with AddressSanitizer and
UndefinedBehaviorSanitizer. It sets `detect_leaks=0` because LeakSanitizer cannot run
under this host's ptrace; the address and undefined-behavior checks remain enabled,
with sanitizer recovery disabled. Both model runs passed without sanitizer findings.

## Verified observations

The real `ldr_session()` in this source performs two UFW header/table reads, one
app-key probe, sixteen XDATA reads and eight FITTAB reads: 27 SysEx requests. It then
reads four *local flash* sample headers before requesting any more package data:
active sample slots at `0xC2000` and `0xD6000`, plus recovery headers at `0xB0000` and
`0xB1000` (`firmware/loader/ldr_core.c`, `ldr_906`, lines 218–242).

Both models produced the following results. Complete outputs are in
`replay-pro.log` and `replay-elite.log`.

| Simulated condition | Return | Requests | Erases | Record clear |
| --- | ---: | ---: | ---: | ---: |
| Zeroed header, one non-FF byte, or oversized FSMP at each of the four addresses | -20 | 27 | 0 | 0 |
| Valid active samples, oversized recovery header | -20 | 27 | 0 | 0 |
| Valid active samples, invalid recovery header 1 or 2 | -20 | 27 | 0 | 0 |
| Four erased headers | 0 | 1804 | 161 | 1 |
| Four FSMP headers with exactly-fitting data lengths | 0 | 1804 | 161 | 1 |
| Deliberately corrupted FITTAB payload | -15 | 27 | 0 | 0 |

Every expected preflight refusal snapshots the complete 1 MiB simulated NOR flash
**after** arranging the fixture and immediately before `ldr_session()`, then requires
full byte-for-byte equality afterward. It also asserts no erase, no update-record
clear, no final-success handshake and no out-of-range write. Every run checks the
protected flash ranges against their original bytes. Successful runs assert exactly
1804 requests and a final handshake. No claim is made that successful record cleanup
preserves every recovery-shadow byte; that is a separate behavior.

`package-audit.json` records browser-parser checks of both models for 0.0.26, 0.0.27
and 0.0.28 extracted from nightly gh-pages commit
`e3fa6cd679a5df666984a51ef38a25456068bc89`. All six files match catalog SHA-256 and
size; header/table/file/nested-app CRCs, controller hash/size and split-bank digest
pass. A separate Python `binascii.crc_hqx` calculation reproduced every header,
table and file CRC16 and the browser logical image. The parser extracted from the
live page is byte-identical to that commit's parser (hash in `manifest.json`).

0.0.28 has six entries: `flash.bin`, `ota.bin`, `xdata.bin`, `fittab.bin`,
`s1-head.bin`, `s1-tail.bin`. Its header plus file table occupies 544 bytes, within
the real 1024-byte loader buffer. Both models' XDATA CRC16 is `be04` and FITTAB CRC16
is `6994`. The exact published packages do not exhibit a bounds or CRC failure.

## Meaning and remaining uncertainty

`-20` occurs only when a local sample-header read fails or the local header is neither
all-FF nor an accepted fitting FSMP header (`ldr_core.c:234`,
`ldr_sample_bound.h:8–18`). Ordinary corruption of a SysEx response cannot directly
change those native header bytes. Header, key, XDATA, FITTAB and split-bank CRC failures
have distinct return codes. The deliberate FITTAB corruption control shows that the
visible request count **alone** does not prove `-20`.

The platform loop discards nonzero `ldr_session()` results (`loader.c:109–114`), so
the browser receives no terminal error and reports a stall. A device with invalid
local sample/recovery metadata can therefore reproduce `write 27` even when the
package is intact and all browser-visible active samples fit.

The user's physical sample headers and loader return were not read. The result
establishes a tested candidate path, not the identity of the physical failing header
or its origin. No product changes, guard relaxations or recovery writes are included.

## Coverage gap

The original positive host fixture initializes flash to FF and loads the old
`flash.bin` only below `0x9D000`, leaving recovery headers erased. Its existing
negative cases cover oversized active/shadow samples. They did not cover fitting
active samples with arbitrary non-FF recovery headers, or require the observed
27-request boundary. This reproduction adds those cases without weakening the
loader's current admission checks.
