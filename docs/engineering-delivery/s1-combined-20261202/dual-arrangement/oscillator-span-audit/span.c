#include <stdint.h>
int admits(int tag, uint32_t p, uint32_t s, unsigned n, int f)
{
    if (n == 0 || n > 8 || s > (1u << 28)) return 0;
    if (tag != 3 && tag != 5 && tag != 7) return 0;
    const uint32_t r = s + 1024u;
    const uint32_t last = p + (n - 1) * s;
    if (last < p || p <= r || last >= 0u - r) return 0;
    if ((tag == 3 || tag == 7) &&
        !(last < 0x80000000u - r || p > 0x80000000u + r)) return 0;
    if ((tag == 5 || (tag == 3 && f)) &&
        !(last < 0x20000000u - r || p > 0x20000000u + r)) return 0;
    return 1;
}
