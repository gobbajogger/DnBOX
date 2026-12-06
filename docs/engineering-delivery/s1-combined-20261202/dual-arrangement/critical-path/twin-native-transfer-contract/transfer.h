#ifndef DNBOX_TRANSFER_H
#define DNBOX_TRANSFER_H
#include <stddef.h>
#include <stdint.h>
enum { TWIN_RUNTIME=5344, TWIN_ROOM=2100, TWIN_DELAY=2152, TWIN_PCM=1024 };
enum { TWIN_HELD=1, TWIN_NON_ARP=2, TWIN_QUIESCENT=4, TWIN_REQUIRED=7 };
typedef struct { void *base; size_t bytes; } TwinRegion;
typedef struct { TwinRegion runtime, room, delay, left, right; unsigned prerequisites; } TwinLane;
typedef struct { TwinLane lane[2]; unsigned frames; } TwinPair;
typedef int (*TwinRenderA)(const TwinLane *, unsigned, void *);
typedef enum { TWIN_INVALID, TWIN_MISMATCH, TWIN_B_FALLBACK, TWIN_COPIED } TwinResult;
TwinResult twin_try(const TwinPair *, TwinRenderA, void *);
#endif
