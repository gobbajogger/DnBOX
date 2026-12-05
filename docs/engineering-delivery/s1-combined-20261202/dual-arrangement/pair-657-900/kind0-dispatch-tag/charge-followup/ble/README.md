# Controller charge vs the dual #827 deadline (diagnostic)

The strict packed Pro dual #827 missed the same DMA half at the same timing whether observed or not. The prior opcode observer charged 500.77674 µs of Core 1 execution within the separately linked Bluetooth controller window; the app ELF alone could not classify it.

The additive passive emulator patch applies **on top of the existing cycle observer**, on the pinned exact packed ELF, not to the firmware. It classifies every charged Bluetooth instruction by mailbox publication/completion, audio worker entry and real guest IRQ nesting. It makes no controller/guest scheduling change. Whole raw DAC/DMA/RAM/NOR outputs remain byte-identical to the same ordinary strict replay. The parser verifies the previous total charge and pinned range and ELF rather than assuming mileage from the prototype. Use fresh variant output; never overwrite another witness.

Exact edge 376, 14,566,983,484 to 14,603,879,633 emulator ticks: 496.16042 µs of modeled base charge was cooperative work with no pending mailbox job; 4.61632 µs was cooperative execution from real mailbox publication to actual worker entry. No Bluetooth-region IRQ work or worker-after-entry Bluetooth charge observed in this refill. This disproves attributing half a millisecond of active blocking to the controller in that capture. It is not proof of no radio interruptions in other workloads or physical hardware. Do not disable or change BLE for this test.

A controller poll doing work when the mailbox is idle does not prove the core is free for arbitrary DSP: prerequisites, state mutation, next publication and ownership constraints still apply. This measurement neither closes the ~2 ms peak gap nor qualifies any release row.
