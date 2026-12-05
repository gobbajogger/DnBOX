#!/bin/bash
set -eu; ulimit -c 0; cd "$(dirname "$0")"
export TMPDIR="$PWD"
trap 'rm -f check old.inc new.inc key.inc' EXIT
python3 extract.py "$@"
cc -std=c11 -O2 -Wall -Wextra test.c -o check
./check
