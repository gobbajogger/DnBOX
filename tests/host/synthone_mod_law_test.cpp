/* SPDX-License-Identifier: GPL-3.0-only */
/* Compact writes compared with the original AudioKit rate class and app laws. */
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>
using std::abs; /* Match original Apple/Clang's floating abs overload. */
#include "../../firmware/src/dsp/synthone/controls/frontend/S1Rate.hpp"
extern "C" {
#include "../../firmware/src/dsp/s1c/s1c_front.h"
}
static s1c synth;
int main()
{
    S1Rate rate;
    unsigned checks = 0;
    const float tempi[] = {1.f, 30.f, 120.f, 199.f, 200.f};
    for (float bpm : tempi) for (int sync = 0; sync < 2; ++sync)
        for (unsigned id : {16u, 15u, 47u}) for (unsigned q = 0; q < 128; ++q) {
            std::memset(&synth, 0, sizeof synth);
            synth.t[64] = bpm; synth.t[139] = (float)sync;
            const float u = (float)q / 127.f, low = 1.f / 1920.f, high = 80.f;
            float want;
            if (id == 16)
                want = (float)(3.0 * std::exp2(std::log2(120.0) +
                    (std::log2(7600.0) - std::log2(120.0)) * (1.0 - (double)q / 127.0)));
            else if (sync) {
                float value = rate.frequency(bpm, rate.rateFromFrequency01(u));
                value = value < low ? low : value > high ? high : value;
                want = rate.nearestFrequency(value, bpm, low, high).value;
            } else want = low + std::pow(u, 1.f / .4f) * (high - low);
            if (id == 16 && want > 22050.f) want = 22050.f;
            s1c_front_mod(&synth, id, q);
            if (std::fabs(synth.t[id] - want) > 0.00002f * (std::fabs(want) + 1.f)) {
                std::fprintf(stderr, "FAIL bpm=%g sync=%d id=%u q=%u got=%.9g want=%.9g\n",
                             bpm, sync, id, q, synth.t[id], want);
                return 1;
            }
            ++checks;
        }
    std::printf("PASS Synth One original wheel laws: %u writes, all CC1 positions, 5 tempi, sync/unsynced\n", checks);
}
