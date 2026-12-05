#!/bin/bash
set -euo pipefail
O="$(cd "$(dirname "$0")" && pwd)"; R=/tmp/dnperf
export LC_ALL=C
sha="$(sha256sum "$R/s1-906.pack" | cut -d' ' -f1)"
[[ "$sha" = d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43 ]]
unset DNBOX_FIXTURE_AUTHORED_ARP DNBOX_FIXTURE_PRESET_B
# Reconfirm that the derived generator leaves the established Chicago companion exact.
"$O/project-wet-unlike" 2 0 2 "$O/repro-chi.objects" "$R/s1-906.pack" 1 627 85
cmp "$O/repro-chi.objects" "$R/p627-wet-fixture-owner/p627-wet-chi.objects"
DNBOX_FIXTURE_PRESET_B=827 "$O/project-wet-unlike" 2 2 2 "$O/p627-wet-827-directpair.objects" "$R/s1-906.pack" 1 627 85
DNBOX_FIXTURE_PRESET_B=627 "$O/project-wet-unlike" 2 2 2 "$O/p827-627-wet-directpair.objects" "$R/s1-906.pack" 1 827 85
sha256sum "$O"/*.objects
