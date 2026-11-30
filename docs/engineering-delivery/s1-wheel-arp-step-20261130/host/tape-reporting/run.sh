#!/bin/sh
set -u
cd /home/agent/dnbox-s1-wheel-arp-20261130/tape-reporting
export X0X_S1C=0 X0X_TEST_JOBS=2
date -u +%Y-%m-%dT%H:%M:%SZ > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/tape-reporting/started-at.txt
sh tests/run_tests.sh ui-synthone-tape > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/tape-reporting/green.log 2>&1
rc=$?
date -u +%Y-%m-%dT%H:%M:%SZ > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/tape-reporting/finished-at.txt
printf '%s\n' "$rc" > /home/agent/dnbox-s1-wheel-arp-20261130/evidence/tape-reporting/exit-code.txt
cat /home/agent/dnbox-s1-wheel-arp-20261130/evidence/tape-reporting/green.log
exit "$rc"
