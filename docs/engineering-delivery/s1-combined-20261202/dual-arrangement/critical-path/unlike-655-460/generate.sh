#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
generator=/tmp/dnperf/inputs/project-scan
pack=/tmp/dnperf/s1-906.pack
printf '%s  %s\n' eb07be5ec82329875753bfd262449cf5087aaddf3f4fb029aa83fb5c9c76579a "$generator" \
  d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43 "$pack" | sha256sum -c -
unset DNBOX_FIXTURE_AUTHORED_ARP DNBOX_FIXTURE_PRESET_B
for a in 655 460; do
    b=$((1115-a)); out="$here/p$a-$b-directpair.objects"
    test ! -e "$out"
    DNBOX_FIXTURE_PRESET_B="$b" "$generator" 2 2 2 "$out" "$pack" 1 "$a" 85
    sha256sum "$out"
done
