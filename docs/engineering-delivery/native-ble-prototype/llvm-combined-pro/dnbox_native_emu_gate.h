/* SPDX-License-Identifier: GPL-3.0-only */
/* Dedicated emulator fixture gate. the final 256 bytes are reserved by the scratch linker;
 * the emulator injects this nonpersistent fixture before boot. No writes,
 * storage, settings toggle, or release code may arm the radio. */
extern const volatile uint32_t _dnbox_native_emu_gate[];
static int dnbox_native_emu_gate(void)
{
    const volatile uint32_t *s=_dnbox_native_emu_gate;
    return s[0]==UINT32_C(0x4542424e) && s[1]==UINT32_C(0x39565145) &&
           s[2]==UINT32_C(0x31b8ea72) && s[3]==UINT32_C(0xa6cb190d);
}
