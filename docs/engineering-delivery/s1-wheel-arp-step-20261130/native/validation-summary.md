# Exact-source native and strict-emulator validation

**PASS for Elite and Pro in the fresh sequential replay.**

Source commit: `a161895db982d2bc58e0f559e95b0bcbba2c8974`.  
Source tree: `6802338aafc41a6d5cb7c8997710047bb949f58c`.  
Version remains `0.0.31`. No hardware, CI or release publication was performed.

## Native and playback results

| Measurement | Elite | Pro |
|---|---:|---:|
| Application bytes | 552,576 | 552,564 |
| XIP free | 96 B | 108 B |
| Ordinary RAM used / capacity | 99,108 / 99,840 B | 99,108 / 99,840 B |
| Ordinary RAM free | 732 B | 732 B |
| Pool margin above 8,192 B reserve | 688 B | 688 B |
| XDATA / FITTAB free | 114 / 47 B | 114 / 47 B |
| Application tail / capacity | 1,295 / 1,312 B | 1,295 / 1,312 B |
| Peak audio render | 9,809 us | 9,820 us |
| Minimum DMA refill margin | 1,802.730 us | 1,791.096 us |
| Valid scored DMA refills | 2,005 | 2,005 |
| UI frame starts | 694 | 697 |

Both models completed 24,000 simulated ms at the unchanged 360 MHz setting in
strict/no-skip mode. Each had zero failed, incomplete, late or active-bank-modified
refills; zero firmware late, xrun and guard counters; all 11 rows in both kits;
valid fonts; and 1,550 / 1,550 nonzero loaded banks after six seconds. Every
unchanged replay criterion passed, including the 10,809 us render limit.

## Preserved first attempt and recovery

The initial concurrent attempt remains a **FAIL** receipt. Elite completed and
passed. Pro terminated with signal 9 (exit -9); its last logged simulated time
was 20,097 ms, so no complete Pro result was available. The reason for SIGKILL
is not established: kernel OOM logs were inaccessible and cgroup counters were
not exposed. Host memory pressure was plausible, not proved.

Recovery used a fresh output directory and the same frozen source, inputs,
compiler, scripts, gates and workload. The runner used `--workers 1` so models
executed sequentially. Root and the arp worker also reported reclaiming
981,799,069 bytes of reproducible tmpfs build outputs. The original receipts,
captures and artifacts were not overwritten.

Fresh Elite and Pro ELF, application, tail, native package and composed package
hashes are identical to the first builds. The tracked source-closure manifests
are also identical. `artifact-equivalence.json` contains verified hashes and
both paths for every comparison, so the independent audits of the first ELFs
apply to the successful sequential run.

## Host resource observation

A separate read-only launcher invoked the unchanged `run_emulator.py` and
recorded host memory and process RSS every five seconds. Its 66 samples covered
325.843 seconds. Minimum available RAM was 1,765,248 KiB; maximum emulator RSS
was 132,880 KiB (129.766 MiB). At most one emulator process was observed. The
runner and observer exited zero. These samples describe the successful retry;
they do not establish the cause of the earlier SIGKILL.

## Evidence

The authoritative files in this directory are `native-build.json`,
`package-manifest.json`, `emulator-results.json`, `artifact-equivalence.json`
and `resource-summary.json`. Per-model invocation, logs, symbols and raw DMA
traces remain under `emulator/`. The previous attempt is the sibling directory
`a161895db982d2bc58e0f559e95b0bcbba2c8974`. `evidence-index.json` identifies the retained text evidence by hash.

Source, native artifacts, package content, pinned inputs and scorers were checked
after execution. The finite emulator result does not establish physical latency
or replace device testing or a full product gate.
