#!/usr/bin/env bash
# Recreate the opt-in source tree from the tracked, unmodified firmware.
set -euo pipefail
repo=$(realpath "${1:?source checkout}")
out=$(realpath -m "${2:?new worktree path}")
cfg=${3:?onsetsplit, solitudeattack, heldtom, probe808, or busyprefix}
model=${4:?elite or pro}
here=$(cd "$(dirname "$0")" && pwd)
d=$(dirname "$here")
case "$cfg" in onsetsplit|solitudeattack|heldtom|probe808|busyprefix) ;; *) exit 2;; esac
case "$model" in elite|pro) ;; *) exit 2;; esac
git -C "$repo" worktree add --detach "$out" d49d780c24c5f74bcf10a4ff6120127f994a7224
for p in delay-topology-xip combined-oscillator/blep-combined \
  small-step-oscillator/integer-edge sustained-voice-cost/drop-fp-edge-check \
  sustained-voice-cost/phaser-guard-once sustained-voice-cost/room-inline-hp \
  generic-control-outline/generic-envelope-cold generic-control-outline/direct-kind0 \
  generic-control-outline/kind0-q32-range shared-blep-leaf/onsetsplit; do
  git -C "$out" apply "$d/$p.patch"
done
flags=$d/generic-control-outline/onset-fewer-flags.txt
if [[ $cfg != onsetsplit ]]; then
  git -C "$out" apply "$d/solitude-attack/attack-drive.patch"
  flags=$d/solitude-attack/solitude-attack-flags.txt
fi
case "$cfg" in
  heldtom) git -C "$out" apply "$here/held-tom.patch";;
  probe808) git -C "$out" apply "$here/probe-808.patch";;
  busyprefix) git -C "$out" apply "$here/busy-prefix.patch";;
esac
DNBOX_FLAGS="$flags" bash "$d/build.sh" "$out" "$model"
