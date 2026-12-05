#include "workload_plan.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void set(struct wp_arm *a, unsigned mask, unsigned pa, unsigned pb, unsigned tail)
{
    *a=(struct wp_arm){3,5,mask,{pa,pb},1,1,
        {{0,1800},{16000,22000,107000,60000,0},{900,2000,1000,1000,0},tail,235000,3}};
}
int main(void)
{
    struct wp_context x={3,5,{7,7},25000,25000,PB_A,15,15,0,WP_DUAL,4800};
    struct wp_arm a[WP_MAX];
    set(a+0,PB_A,WP_REF,WP_REF,80000);
    set(a+1,PB_A,WP_K2,WP_REF,19000);
    set(a+2,PB_B,WP_REF,WP_REF,40000);
    set(a+3,PB_B,WP_K2,WP_REF,12000);
    a[1].cost.lower=1; a[2].cost.lower=1; a[3].cost.lower=1;
    struct wp_decision d=wp_pick(&x,a,WP_MAX);
    assert(d.route==PB_B && d.path[0]==WP_K2 && d.path[1]==WP_REF && d.selected==3);
    x.eligible[0]=1; d=wp_pick(&x,a,WP_MAX);
    assert(d.route==PB_B && d.path[0]==WP_REF && d.selected==2);
    x.eligible[0]=7; a[3].fallback_bounded=0; d=wp_pick(&x,a,WP_MAX);
    assert(d.route==PB_A && d.path[0]==WP_K2 && d.selected==1);
    a[3].fallback_bounded=1;
    x.generation++; d=wp_pick(&x,a,WP_MAX);
    assert(d.route==x.stock && d.path[0]==WP_REF && !d.selected);
    x.generation--; x.policy_epoch++; assert(!wp_pick(&x,a,WP_MAX).selected);
    x.policy_epoch--; x.guard=1; assert(!wp_pick(&x,a,WP_MAX).selected);
    x.guard=0; x.remaining=UINT32_MAX; assert(!wp_pick(&x,a,WP_MAX).selected);
    x.remaining=25000; a[0].cost.lower=0; assert(!wp_pick(&x,a,WP_MAX).selected);
    a[0].cost.lower=235000; a[0].cost.tail=12000; assert(!wp_pick(&x,a,WP_MAX).selected);
    struct wp_context y={3,5,{1,1},25000,25000,PB_A,15,15,0,WP_909,4800};
    set(a+0,PB_A,WP_REF,WP_REF,80000);
    set(a+1,PB_A|1,WP_REF,WP_REF,10000);
    a[0].cost.lower=235000; a[1].cost.lower=1;
    assert(wp_pick(&y,a,2).route==(PB_A|1));
    y.allowed &= (uint8_t)~1u;
    assert(wp_pick(&y,a,2).route==PB_A);
    y.allowed=15; a[1].route=PB_B|1;
    assert(wp_pick(&y,a,2).route==PB_A); /* not a Bass move */
    a[1].route=PB_A|1; a[1].path[0]=WP_K2; y.eligible[0]=7;
    assert(wp_pick(&y,a,2).route==PB_A); /* not a DSP mode change */
    a[1].path[0]=WP_REF; y.improvement_floor=0;
    assert(wp_pick(&y,a,2).route==PB_A); /* no uncalibrated gain */
    y.improvement_floor=4800; y.route_class=0;
    assert(wp_pick(&y,a,2).route==PB_A);
    assert(wp_pick(&y,a,WP_MAX+1).route==PB_A);
    puts("joint route/DSP tests passed");
}
