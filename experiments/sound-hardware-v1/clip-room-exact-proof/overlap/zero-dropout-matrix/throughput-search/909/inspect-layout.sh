#!/bin/sh
set -eu
elf=$1
objdump=$2
nm -S "$elf" | grep -E '(_rt_start|_c1_start|_c1_end|d9_emit_block|d9_bus|d9_render_clap|d9_warm)$'
"$objdump" -h "$elf" | grep -E 'ram_text|c1_text'
