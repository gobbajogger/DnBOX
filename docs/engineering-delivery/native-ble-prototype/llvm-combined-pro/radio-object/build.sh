#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Usage: CHORALROOT=/path/to/pinned-source PI32_TOOLS=/path/to/llvm/bin sh build.sh
set -eu
cd "$(dirname "$0")"
: "${CHORALROOT:?ChoralRoot v0.46-smk37 source revision 47a2d8048fb43b35a667135836bce46da7310ad9}"
: "${PI32_TOOLS:?PI32 LLVM 23.1.6 compiler bin directory}"
"$PI32_TOOLS/clang" -target pi32v2 -mcpu=r3 -DBOARD_SMK37=1 -Os \
    -ffunction-sections -fdata-sections -fno-builtin -Wall -Wno-unused-function \
    -Ihal -I"$CHORALROOT/firmware/src" -c dnbox_native_radio.c -o dnbox_native_radio.o
"$PI32_TOOLS/llvm-nm" -u dnbox_native_radio.o
"$PI32_TOOLS/llvm-size" -A dnbox_native_radio.o
