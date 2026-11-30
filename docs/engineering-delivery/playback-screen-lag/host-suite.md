# Broad host-suite run

Command: `X0X_TEST_JOBS=4 sh tests/run_tests.sh` on the candidate source recorded in `source-and-builds.json`.

The run is in progress at this checkpoint. The new `ui-playback-raster` registration passed 45 assertions and 300 framebuffer comparisons. Every failure compared so far also occurs on clean published source `2743ed2dd109fb4ae555466b6134ef437923bef7`; no display regression has been identified.

The environment lacks the optional drum/TB-3PO reference directories, Lua and the managed Chromium binary. Default package paths differ from the isolated native-build paths. Applicable final-package identity, bundled-controller, mocked OTA and split-data loader tests were also run explicitly and pass.

This is a content-pinned development suite, not a clean-tree full release gate. Final counts and failure names will replace this progress entry when the runner ends.
