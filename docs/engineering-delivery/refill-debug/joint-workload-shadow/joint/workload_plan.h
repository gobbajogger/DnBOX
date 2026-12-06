#ifndef DNBOX_WORKLOAD_PLAN_H
#define DNBOX_WORKLOAD_PLAN_H
#include "../balancer.h"
enum { WP_MAX=4, WP_REF=0, WP_K2=1, WP_K0=2, WP_DUAL=1, WP_909=2 };
struct wp_context {
    uint32_t generation, policy_epoch, eligible[2], remaining, spent;
    uint8_t stock, allowed, active, guard, route_class;
    uint32_t improvement_floor; /* calibrated residuals and policy overhead */
};
struct wp_arm {
    uint32_t generation, policy_epoch;
    uint8_t route, path[2], witness, fallback_bounded;
    struct pb_bound cost;
};
struct wp_decision { uint32_t generation; uint8_t route, path[2], selected; };
static inline uint32_t wp_bound(const struct wp_context *x, const struct wp_arm *a)
{
    struct pb_input b = {0};
    unsigned k = a->route == PB_B;
    b.arm[k]=a->cost; b.spent=x->spent; b.following_upper=x->remaining; b.active=x->active;
    return pb_upper_mask(&b,k,a->route);
}
static inline int wp_route_valid(const struct wp_context *x, const struct wp_arm *a)
{
    const unsigned base=x->stock & ~1u;
    if (x->route_class==WP_909)
        return (base==PB_A || base==PB_B) && (a->route & ~1u)==base &&
            a->path[0]==WP_REF && a->path[1]==WP_REF;
    if (x->route_class==WP_DUAL)
        return (a->route==PB_A || a->route==PB_B);
    return 0;
}
static inline int wp_valid(const struct wp_context *x, const struct wp_arm *a)
{
    if (a->generation!=x->generation || a->policy_epoch!=x->policy_epoch ||
        !a->witness || !wp_route_valid(x,a) ||
        (a->route & (x->allowed & x->active))!=a->route)
        return 0;
    for (unsigned j=0;j<2;++j) {
        if (a->path[j]>WP_K0 || (a->path[j]!=WP_REF &&
            (!a->fallback_bounded || !(x->eligible[j] & (1u<<a->path[j])))))
            return 0;
    }
    return 1;
}
static inline struct wp_decision wp_pick(const struct wp_context *x, const struct wp_arm *list, unsigned count)
{
    struct wp_decision d = {x->generation,x->stock,{WP_REF,WP_REF},0};
    if (!list || count<2 || count>WP_MAX || x->guard || !x->generation ||
        !x->policy_epoch || !x->improvement_floor || x->improvement_floor>PB_DEADLINE || x->spent>PB_DEADLINE || x->remaining>PB_DEADLINE ||
        list[0].route!=x->stock || list[0].path[0]!=WP_REF || list[0].path[1]!=WP_REF ||
        !wp_valid(x,&list[0]))
        return d;
    uint32_t upper=wp_bound(x,&list[0]), best=PB_DEADLINE-PB_MARGIN;
    if (upper==UINT32_MAX || upper<=best)
        return d;
    for (unsigned i=1;i<count;++i) {
        if (!wp_valid(x,&list[i]))
            continue;
        upper=wp_bound(x,&list[i]);
        if (upper>=best || upper+x->improvement_floor>=list[0].cost.lower)
            continue;
        best=upper;
        d.route=list[i].route; d.path[0]=list[i].path[0]; d.path[1]=list[i].path[1];
        d.selected=(uint8_t)i;
    }
    return d;
}
#endif
