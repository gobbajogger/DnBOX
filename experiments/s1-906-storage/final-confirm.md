# Split-bank loader final acknowledgement

Apply `final-confirm.patch` after `installer-path.patch`. Without it, the split-bank loader clears the flash recovery record even after exhausting all final host reads, and accepts an eight-byte reply with incorrect contents. Keep the record until the expected final acknowledgement arrives. Retrying the exact image after either tested interruption compares the already programmed bytes and needs only the erase that retires the record.

- Both native diagnostic builds completed. Each resulting application binary is byte-for-byte identical to its earlier packaged application; the loader is the changed component.
- Fake-flash regression on both rebuilt packages: 21 torn bank-sector writes plus disconnected and corrupt final replies per model. Both sample extents, recovery shadows (including the third sample slot), and protected ranges match the pre-update state. The test failed before the code change and passed after.
- The browser's package/prewrite suite passes for both rebuilt packages. Its cross-session recovery remains intentionally blocked: this change is not a durable browser/device binding or a release qualification.

No hardware written and no nightly distributed.
