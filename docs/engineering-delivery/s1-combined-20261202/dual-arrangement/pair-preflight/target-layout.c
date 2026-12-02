#include "pair-state.h"
#include "app/original_runtime.h"
_Static_assert(sizeof(void *)==4,"native Pi32 map only");
_Static_assert(sizeof(original_runtime_part)==5344u,"re-audit runtime layout");
#define O(member) offsetof(s1_dry_part,member)
_Static_assert(O(e.rv.m)==2340 && O(e.rv.e)==2344 && O(e.rv.st)==2348,"Room fields changed");
_Static_assert(O(e.wid.buf)==2508 && O(e.pool)==2836 && O(arena)==3332,"owner layout changed");
_Static_assert(O(e.dl[0].buf)==2528 && O(e.dl[1].buf)==2596 && O(e.dl[3].buf)==2732,"delay lines changed");
__attribute__((section(".pairmap"))) const unsigned pair_map[] = {
 sizeof(s1_dry_part),O(e.dfmt),O(e.pool_bytes),O(e.wid.len),
#if S1C_LIVE_DELAY
 O(e.dly_dirty),O(e.dly_wait),O(e.dly_spare),O(delay_spare),
#else
 0,0,0,0,
#endif
 offsetof(original_runtime_part,arp),sizeof(original_runtime_arp)
};
int inspect_pair(const s1_dry_part *a,const s1_dry_part*b,const pair_owner_scope *p) {return pair_equal(a,b,p);}
int publish_pair(s1_dry_part *b,const s1_dry_part*a,const pair_owner_scope *p) {return pair_publish_post(b,a,p);}
