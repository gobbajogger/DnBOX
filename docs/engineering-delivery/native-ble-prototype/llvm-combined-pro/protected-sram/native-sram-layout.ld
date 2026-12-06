/* Isolated layout proof: does not produce installable firmware. */
MEMORY {
    RADIORAM (rw) : ORIGIN = 0x01c02800, LENGTH = 0x5000
    EXECBOOT (rx) : ORIGIN = 0x01c08000, LENGTH = 0x1400
    EXECHOT (rx) : ORIGIN = 0x01c09400, LENGTH = 0xb400
    STORAGE (rw) : ORIGIN = 0x01c09400, LENGTH = 0x31ec0
}
SECTIONS {
    .radio (NOLOAD) : { __radio_start = .; KEEP(*(.test_radio)) __radio_end = .; } > RADIORAM
    .exec_boot : { __exec_start = .; KEEP(*(.test_boot)) __boot_end = .; } > EXECBOOT
    .exec_hot : { __hot_start = .; KEEP(*(.test_hot)) __exec_end = .; } > EXECHOT
    .delay __exec_end (NOLOAD) : { __delay_start = .; KEEP(*(.test_delay)) __delay_end = .; } > STORAGE
    .queue __delay_end (NOLOAD) : { KEEP(*(.test_queue)) __queue_end = .; } > STORAGE
    ASSERT(SIZEOF(.radio) <= LENGTH(RADIORAM), "radio exceeds its own SRAM")
    ASSERT(__radio_end <= 0x01c07800 && __exec_start >= 0x01c08000, "radio and boot status stay non-executable")
    ASSERT(__boot_end <= __hot_start && __hot_start == ORIGIN(EXECBOOT) + LENGTH(EXECBOOT), "protected code prefix overlaps")
    ASSERT(__exec_end == __delay_start, "audio data crosses executable boundary")
    ASSERT(SIZEOF(.delay) == 158400, "full Delay ring is required")
    ASSERT(__queue_end <= 0x01c3b2c0, "audio writes reach CRT status")
    /DISCARD/ : { *(.comment) *(.note*) }
}
