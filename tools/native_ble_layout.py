"""Generate the opt-in Pro Bluetooth linker view from the shared map."""

def native_ble_linker_layout(stock):
    edits = (
        ('MEMORY\n{\n', 'MEMORY\n{\n'
         '    DNR3_ONLY (rx) : ORIGIN = 0x020B5000, LENGTH = 0x2000\n'
         '    NATIVERAM (rw) : ORIGIN = 0x01C02800, LENGTH = 0x3000\n'
         '    AUDIOPRIV (rw) : ORIGIN = 0x01C05800, LENGTH = 0x1000\n'),
        ('*(.text*) *(.rodata*) . = ALIGN(4); _etext',
         '*(.text*) *(.rodata*) *(.native_ble_rf) . = ALIGN(4); _etext'),
        ('    .bss (NOLOAD) : { _bss_start', """    .native_ble_ram (NOLOAD) : {
        _dnbox_native_ram_start = .;
        *native-radio.o(.pool .bss* .sbss*)
        *(.native_ble_app)
        . = ALIGN(4);
        _dnbox_native_ram_end = .;
    } > NATIVERAM
    .native_audio_scratch (NOLOAD) : {
        _native_audio_scratch_start = .;
        KEEP(*(.native_audio_scratch))
        _native_audio_scratch_end = .;
    } > AUDIOPRIV
    ASSERT(_dnbox_native_ram_end <= ORIGIN(AUDIOPRIV),
           "native Bluetooth data overlaps private audio scratch")
    ASSERT(_native_audio_scratch_end <= 0x01C06800 &&
           SIZEOF(.native_audio_scratch) == 4096,
           "private 909 scratch must fill its independent 4 KiB bank")
    ASSERT(_c1_end <= ORIGIN(NATIVERAM) && _native_audio_scratch_end <= ORIGIN(RAMHOT),
           "private scratch must not overlap executable ranges")
    .bss (NOLOAD) : { _bss_start"""),
        ('    ASSERT(_c1_end <= 0x01C01800', """    .native_emu_gate ORIGIN(BLERAM) + 0xF00 (NOLOAD) : {
        _dnbox_native_emu_gate = .;
        . += 16;
    } > BLERAM
    ASSERT(ADDR(.ble_ram) + SIZEOF(.ble_ram) <= _dnbox_native_emu_gate, "fixture gate overlaps legacy diagnostics")

    ASSERT(_c1_end <= 0x01C01800"""),
        ('        __dnr3_end = .;\n    }', '        __dnr3_end = .;\n    } > DNR3_ONLY'),
    )
    for before, after in edits:
        if stock.count(before) != 1:
            raise ValueError(f"Native Bluetooth linker anchor missing or ambiguous: {before!r}")
        stock = stock.replace(before, after)
    return stock
