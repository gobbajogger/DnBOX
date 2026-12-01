#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Source from the repository root. When X0X_S1C=1, tools/build.py selects
# compact Synth One units (s1c.c / s1c_part.c). Those units must also be
# compiled with -DX0X_S1C=1 so s1c.h includes s1c_config.h and s1c.c
# provides s1c_attach / s1c_attach_delay_spare.
S1C_HOST_DEFS=
if [ "${X0X_S1C:-0}" = 1 ]; then
    S1C_HOST_DEFS="-DX0X_S1C=1"
fi
