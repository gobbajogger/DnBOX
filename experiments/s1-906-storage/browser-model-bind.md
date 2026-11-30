# Split-bank model binding

Apply `browser-model-bind.patch` after `browser-installer.patch`. The split installer now rejects unrelated loaders even if they are compatible with the same product family. It requires the exact model encoded by the staged loader and exact installed package identity on return. This is a model check, not a same-unit check across sessions. Generic stock/legacy family matching stays unchanged.

Reproduced the original failure: the split Pro flow passed the Elite loader to the write stage. The patched source-excerpt regressions reject that case and a bypassed discovery filter; existing generic model/alias, reconnect, slot backup, stock preflight and OTA request guards still pass. No device or release was changed.
