#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
OUT=$(mktemp "${TMPDIR:-/tmp}/dnbox-s1-contact-guard.XXXXXX")
trap 'rm -f "$OUT"' EXIT HUP INT TERM
${CC:-cc} -O2 -Wall -Wextra -Werror -std=c99 -Ifirmware/hal -Ifirmware/src/app tests/host/s1_idle_peer_contact_test.c -o "$OUT"
"$OUT"
