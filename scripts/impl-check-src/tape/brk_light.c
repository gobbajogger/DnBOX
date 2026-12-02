/* tape-path wrapper: production canvas tape has no cv_commit_rect; same shim as repo tests/host/ui_playback_raster_test.c */
#define cv_commit_rect(region, x, y) cv_tape_commit_whole_main()
#include "/workspace/fw-ux-runs/fix-onego/tests/ui_inventory/break_routes_light.c"
