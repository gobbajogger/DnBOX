/* SPDX-License-Identifier: GPL-3.0-only */
/* Real immutable pack -> part import -> route law, with independent route rows. */
#include "app/s1c_part.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static s1_dry_part part;
static int fails;
static void check(unsigned program, const char *what, int ok)
{ if (!ok) { fprintf(stderr, "FAIL preset %u %s\n", program, what); ++fails; } }
int main(int argc, char **argv)
{
    if (argc != 3) return 2;
    FILE *f = fopen(argv[1], "rb"), *rows = fopen(argv[2], "r");
    if (!f || !rows) return 2;
    fseek(f, 0, SEEK_END); long bytes = ftell(f); rewind(f);
    unsigned char *pack = malloc((size_t)bytes);
    if (!pack || fread(pack, 1, (size_t)bytes, f) != (size_t)bytes) return 2;
    fclose(f);
    unsigned count = s1_part_set_pack(pack, (uint32_t)bytes), program, route, seen = 0;
    if (!count) return 2;
    while (fscanf(rows, "%u %u", &program, &route) == 2) {
        if (program != seen++ || route > 2) return 2;
        s1_part_init(&part);
        check(program, "loads", s1_part_program(&part, program));
        check(program, "authored modWheelRouting imported", part.mod_route == route + 1u);
        static const unsigned destinations[] = {16, 15, 47};
        unsigned id = destinations[route];
        float cut = part.e.t[16], l1 = part.e.t[15], l2 = part.e.t[47];
        /* Wheel writes are delayed until a movement; recall kept native targets. */
        s1_part_mod(&part, 127);
        if (!route) check(program, "cutoff maximum wheel", fabsf(part.e.t[id] - 360.0f) < 0.01f);
        else check(program, "LFO maximum wheel", part.e.t[id] > 0.0f);
        if (id != 16) check(program, "cutoff unaffected", part.e.t[16] == cut);
        if (id != 15) check(program, "LFO1 unaffected", part.e.t[15] == l1);
        if (id != 47) check(program, "LFO2 unaffected", part.e.t[47] == l2);
    }
    fclose(rows); free(pack);
    check(seen, "entire corpus covered", seen == count);
    printf("Synth One factory mod routes: programs=%u failures=%d\n", seen, fails);
    return fails != 0;
}
