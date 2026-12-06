#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
${CC:-cc} -std=c11 -O2 -Wall -Wextra -Werror transfer.c test_transfer.c -o "$tmp/test"
"$tmp/test"
${CC:-cc} -std=c11 -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined \
  -Wall -Wextra -Werror transfer.c test_transfer.c -o "$tmp/sanitized"
ASAN_OPTIONS=detect_leaks=0 "$tmp/sanitized"
