/* SPDX-License-Identifier: GPL-3.0-only */
/* Dedicated emulator fixture gate. BLERAM is unused in the native build;
 * the emulator injects this nonpersistent fixture before boot. No writes,
 * storage, settings toggle, or release code may arm the radio. */
static int dnbox_native_emu_gate(void)
{
    const volatile uint32_t *s=(const volatile uint32_t *)0x01C7C400u;
    return s[0]==UINT32_C(0x4542424e) && s[1]==UINT32_C(0x39565145) &&
           s[2]==UINT32_C(0x31b8ea72) && s[3]==UINT32_C(0xa6cb190d);
}
