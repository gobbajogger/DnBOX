#!/bin/sh
set -u
cd /home/agent/dnbox-s1-wheel-arp-20261130/integrated-host-218e4317
export X0X_S1C=0
export X0X_TEST_JOBS=2
export S1_MOD_STOCK_BANKS=/home/agent/dnbox-s1-wheel-arp-20261130/preset-inputs/banks
export S1_MOD_STOCK_PACK=/workspace/scratch/5783b5fcc0f0/build-inputs/nightly-payloads/s1-906.pack
date -u +%Y-%m-%dT%H:%M:%SZ > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317/started-at.txt
sh tests/run_tests.sh synthone-sequence-arp synthone-mod-factory synthone-mod-law synthone-mod-wheel ui-arp-keybed ui-arp-seq ui-arp-engine-compact ui-synthone-direct ui-synthone-tape ui-performance-controls ui-seq-piano-roll perf-wheel-motion rec-37-physical-keys freeplay-live-keys chicago-modulation-controls chicago-drive-controls ui-pattern-field-dispatch chicago-modulation-hoist > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317/suite.log 2>&1
rc=$?
date -u +%Y-%m-%dT%H:%M:%SZ > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317/finished-at.txt
printf '%s\n' "$rc" > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317/exit-code.txt
cat /home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317/suite.log
exit "$rc"
