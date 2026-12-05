#include "route_909_trial.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    /* Exact native comparator inputs before the matched recovered refill. */
    assert(dnbox_trial_909(6,7,127693,122195,256,31,31,1,2,0));
    assert(dnbox_trial_909(10,11,127693,122195,256,31,31,1,1,0));
    assert(!dnbox_trial_909(6,7,127693,122195,256,31,31,1,0,0)); /* held */
    assert(!dnbox_trial_909(6,7,127693,122195,256,31,31,1,3,0)); /* both ARPs */
    assert(!dnbox_trial_909(6,7,127693,122195,256,31,31,1,2,1)); /* guard */
    assert(!dnbox_trial_909(6,7,127693,122195,100,31,31,1,2,0)); /* short */
    assert(!dnbox_trial_909(6,7,127693,122195,256,30,31,1,2,0)); /* inactive */
    assert(!dnbox_trial_909(6,7,127693,122195,256,31,30,1,2,0)); /* illegal */
    assert(!dnbox_trial_909(6,7,127693,122195,256,31,31,0,2,0)); /* mixed */
    assert(!dnbox_trial_909(6,11,127693,122195,256,31,31,1,2,0)); /* synth move */
    assert(!dnbox_trial_909(6,7,128000,124000,256,31,31,1,2,0)); /* strict margin */
    assert(!dnbox_trial_909(6,7,128000,111000,256,31,31,1,2,0)); /* already stock */
    puts("Scoped 909 experimental policy tests passed");
}
