ENTRY(_start)
fixture_sp = 0x01cfc000;
fixture_ssp = 0x01cff000;
SECTIONS {
 . = 0x020c0000;
 .micro : { KEEP(*(.text.boot)) *(.text*) *(.rodata*) }
 .hook.run : { KEEP(*(.hook.run)) }
 .hook.wait : { KEEP(*(.hook.wait)) }
 .hook.busy : { KEEP(*(.hook.busy)) }
 .marker 0x020e0000 : { KEEP(*(.marker)) }
}
