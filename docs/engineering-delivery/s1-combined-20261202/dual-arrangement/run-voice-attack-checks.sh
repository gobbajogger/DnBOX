#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
[ "$#" = 4 ] || { echo "usage: $0 baseline candidate exact-906.pack new-output-dir" >&2; exit 2; }
here="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
checker="$here/../run-moving-voice-check.sh"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT HUP INT TERM
case "${S1_ATTACK_BANDPASS_CACHE:-0}" in
  0) flags="-DDNBOX_DIAG_S1_ATTACK_DRIVE=1" ;;
  1) flags="-DDNBOX_DIAG_S1_ATTACK_DRIVE=1 -DDNBOX_DIAG_S1_BP_CUTOFF_CACHE=1" ;;
  *) exit 2 ;;
esac
case "${S1_ATTACK_DENSE:-0}" in
  0) ;;
  1) flags="$flags -DDNBOX_DIAG_S1_DENSE_ATTACK=1" ;;
  *) exit 2 ;;
esac
case "${S1_ATTACK_DIRECTED:-0}" in
  0) ;;
  1) flags="$flags -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS=1" ;;
  *) exit 2 ;;
esac
case "${S1_ATTACK_DELAY_EDITS:-0}" in
  0) ;;
  1) flags="$flags -DDNBOX_TEST_S1_DELAY_EDITS=1" ;;
  *) exit 2 ;;
esac
sed "s/-DDNBOX_DIAG_STEADY_VOICE=1 /$flags -DDNBOX_DIAG_STEADY_VOICE=1 /" "$checker" >"$tmp"
S1_VOICE_CHECK_SOURCE="$here/voice-attack-state-check.c" sh "$tmp" "$@"
