/* Differential oracle for actual engine helpers, loaded from separate DSOs. */
#include <dlfcn.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint32_t (*step_fn)(uint32_t, unsigned);
typedef uint32_t (*floor_fn)(uint32_t, unsigned);
typedef void (*route_fn)(uint32_t, unsigned, uint32_t *);
typedef uint64_t (*count_fn)(unsigned);
typedef void (*reset_fn)(void);
typedef unsigned (*flag_fn)(void);
typedef struct { void *handle; step_fn step; floor_fn floor; route_fn route;
                 count_fn count; reset_fn reset; flag_fn flag; } unit;
static unit u[4];
static unsigned nu;
static uint64_t cases, phase_compares, floor_compares, signed_zero_differences;
static uint64_t route_cases, route_counts[2][2][3], witness_counts[2][2][2];
static uint64_t digest = UINT64_C(14695981039346656037);
static uint32_t seed = UINT32_C(0x90f1e847);
static const char *section = "directed";

static uint32_t next(void) { seed = seed * 1664525u + 1013904223u; return seed; }
static void hash(uint32_t v) { for (unsigned k=0;k<4;k++) { digest ^= (v >> (8*k)) & 255u; digest *= UINT64_C(1099511628211); } }
static uint32_t bits(float x) { uint32_t v; memcpy(&v,&x,4); return v; }
static int defined(uint32_t v) { return (v & 0x7fffffffu) < 0x4f000000u || v == 0xcf000000u; }
static void fail(const char *kind, uint32_t input, unsigned which, uint32_t expect, uint32_t actual)
{
    printf("{\"status\":\"MISMATCH\",\"section\":\"%s\",\"kind\":\"%s\","
           "\"input\":\"%08x\",\"which\":%u,\"expected\":\"%08x\",\"actual\":\"%08x\"}\n",
           section,kind,input,which,expect,actual);
    exit(2);
}
static void numeric(uint32_t v)
{
    if (!defined(v)) return;
    for (unsigned p=0;p<2;p++) {
        uint32_t a=u[0].step(v,p),b=u[1].step(v,p);
        if(a!=b)fail("phase",v,p,a,b);
        hash(a); ++phase_compares;
    }
    uint32_t a=u[0].floor(v,0),b=u[1].floor(v,1);
    if(a!=b) {
        if(v!=0x80000000u || a!=0 || b!=0x80000000u || !u[1].flag())
            fail("whole_floor",v,0,a,b);
        ++signed_zero_differences;
    }
    hash(a); hash(b); ++floor_compares; ++cases;
}
static void edges(void (*visit)(uint32_t))
{
    static const uint32_t edge[]={0,0x80000000u,0x3e800000u,0xbe800000u,1,0x80000001u,
      0x007ffffeu,0x007fffffu,0x00800000u,0x00800001u,0x807fffffu,0x80800000u,
      0x3effffffu,0x3f000000u,0x3f000001u,0x3f7fffffu,0x3f800000u,0x3f800001u,
      0xbf7fffffu,0xbf800000u,0xbf800001u,0x4affffffu,0x4b000000u,0x4b000001u,
      0xcaffffffu,0xcb000000u,0xcb000001u,0x4efffffeu,0x4effffffu,0x4f000000u,
      0xcefffffeu,0xceffffffu,0xcf000000u,0xcf000001u,0x4f000001u,
      0x7f7fffffu,0xff7fffffu,0x7f800000u,0xff800000u,0x7fc00000u,0xffc00000u,
      0x7f800001u,0xff800001u,0x7fffffffu,0xffffffffu};
    for(unsigned i=0;i<sizeof(edge)/sizeof(*edge);i++)visit(edge[i]);
}
static void numeric_cases(int full)
{
    section="directed"; edges(numeric);
    section="exponent_neighbors";
    for(unsigned e=0;e<=158;e++) for(int d=-4;d<=4;d++) for(unsigned s=0;s<2;s++)
        numeric(((e<<23)+(uint32_t)d)|(s<<31));
    if(full) {
        section="integer_neighbors";
        for(unsigned n=0;n<=65536;n++) for(int d=-2;d<=2;d++) for(unsigned s=0;s<2;s++)
            numeric((bits((float)n)+(uint32_t)d)|(s<<31));
        section="stratified_mantissas";
        static const uint32_t mm[]={0,1,2,0x1fffffu,0x3fffffu,0x400000u,0x400001u,0x7ffffdu,0x7ffffeu,0x7fffffu};
        for(unsigned e=0;e<158;e++) for(unsigned s=0;s<2;s++) {
            for(unsigned m=0;m<sizeof(mm)/sizeof(*mm);m++)numeric((s<<31)|(e<<23)|mm[m]);
            for(unsigned m=0;m<32;m++)numeric((s<<31)|(e<<23)|(next()&0x7fffffu));
        }
        section="raw_finite_seeded";
        for(unsigned i=0;i<4194304;i++) { uint32_t v=next(); numeric((v&0x80000000u)|((v&0x7fffffffu)%0x4f000000u)); }
        section="exhaustive_signed_half_to_one";
        for(uint32_t m=0x3f000000u;m<=0x3f800000u;m++) { numeric(m); numeric(m|0x80000000u); }
    }
    printf("{\"status\":\"PASS\",\"mode\":\"numeric\",\"native_floor\":%u,\"cases\":%" PRIu64
           ",\"phase_compares\":%" PRIu64 ",\"floor_compares\":%" PRIu64 ",\"signed_zero_floor_differences\":%" PRIu64
           ",\"exhaustive_phase_bin_words\":%u,\"raw_seeded_cases\":%u,\"fnv64\":\"%016" PRIx64 "\"}\n",
           u[1].flag(),cases,phase_compares,floor_compares,signed_zero_differences,
           full?16777218u:0u,full?4194304u:0u,digest);
}
/* Independent magnitude-domain decoder; does not copy the candidate shift. */
static unsigned expected_route(uint32_t v,unsigned prepared,unsigned candidate,unsigned native)
{
    unsigned exponent=(v>>23)&255u,sign=v>>31;
    uint32_t magnitude=v&0x7fffffffu;
    if(native) return (exponent<158 && (candidate||prepared)) ? 2 : 1;
    if(prepared && (magnitude<0x3f800000u || (sign && magnitude==0x3f800000u)))return 0;
    return 1;
}
static void route_one(uint32_t v)
{
    for(unsigned k=0;k<2;k++)for(unsigned p=0;p<2;p++) {
        uint32_t r[3]; u[k].route(v,p,r);
        unsigned which=r[0]?1:r[1]?2:0;
        unsigned expected=expected_route(v,p,k,u[k].flag());
        if(r[0]>1 || r[1]>1 || (r[0]&&r[1]) || which!=expected)fail("route",v,2*k+p,expected,which);
        if(which && r[2]!=v)fail("route_raw_argument",v,2*k+p,v,r[2]);
        ++route_counts[k][p][which]; hash(which);
    }
    ++route_cases;
}
static void route_cases_run(int full)
{
    section="safe_route_directed";edges(route_one);
    if(full) {
        section="safe_route_exponent_mantissas";
        for(unsigned e=0;e<256;e++)for(unsigned s=0;s<2;s++)for(unsigned m=0;m<32;m++)
            route_one((s<<31)|(e<<23)|((m==0?0:m==1?0x7fffffu:next())&0x7fffffu));
        section="safe_route_raw_seeded";
        for(unsigned i=0;i<1048576;i++)route_one(next());
    }
    printf("{\"status\":\"PASS\",\"mode\":\"safe_route\",\"native_floor\":%u,\"cases\":%" PRIu64
           ",\"legacy_or_whole_conversion_executed\":false,\"fnv64\":\"%016" PRIx64 "\",\"counts\":[",
           u[1].flag(),route_cases,digest);
    for(unsigned k=0;k<2;k++)for(unsigned p=0;p<2;p++)printf("%s[%" PRIu64 ",%" PRIu64 ",%" PRIu64 "]",
            k||p?",":"",route_counts[k][p][0],route_counts[k][p][1],route_counts[k][p][2]);
    printf("]}\n");
}
static void witness_one(uint32_t v)
{
    if(!defined(v))return;
    for(unsigned k=0;k<2;k++)for(unsigned p=0;p<2;p++) {
        u[k+2].reset(); uint32_t a=u[k].step(v,p),b=u[k+2].step(v,p);
        if(a!=b)fail("instrumented_phase",v,2*k+p,a,b);
        uint64_t old=u[k+2].count(0),whole=u[k+2].count(1);
        unsigned which=old?1:whole?2:0,expected=expected_route(v,p,k,u[k].flag());
        if(old>1||whole>1||(old&&whole)||which!=expected)fail("call_counts",v,2*k+p,expected,which);
        witness_counts[k][p][0]+=old;witness_counts[k][p][1]+=whole;hash(a);
    }
    ++cases;
}
static void witness(void)
{
    section="ordinary_vs_counted";edges(witness_one);
    for(unsigned e=0;e<158;e++)for(unsigned s=0;s<2;s++)for(unsigned i=0;i<16;i++)
        witness_one((s<<31)|(e<<23)|(next()&0x7fffffu));
    printf("{\"status\":\"PASS\",\"mode\":\"call_witness\",\"native_floor\":%u,\"cases\":%" PRIu64
           ",\"fnv64\":\"%016" PRIx64 "\",\"counts_original_generic_prepared_then_candidate_generic_prepared\":[",u[1].flag(),cases,digest);
    for(unsigned k=0;k<2;k++)for(unsigned p=0;p<2;p++)printf("%s[%" PRIu64 ",%" PRIu64 "]",
        k||p?",":"",witness_counts[k][p][0],witness_counts[k][p][1]);
    printf("]}\n");
}
int main(int argc,char **argv)
{
    if(argc!=4 && argc!=6)return 1;
    for(int i=2;i<argc;i++) {
        unit *v=&u[nu++]; v->handle=dlopen(argv[i],RTLD_NOW|RTLD_LOCAL);
        if(!v->handle){fprintf(stderr,"%s\n",dlerror());return 1;}
#define SYM(member,name) *(void **)(&v->member)=dlsym(v->handle,name);if(!v->member)return 1
        SYM(step,"probe_step");SYM(floor,"probe_floor");SYM(route,"probe_route");
        SYM(count,"probe_count");SYM(reset,"probe_reset");SYM(flag,"probe_flag");
#undef SYM
        if(i>2 && v->flag()!=u[0].flag())return 1;
    }
    if(!strcmp(argv[1],"numeric"))numeric_cases(1);
    else if(!strcmp(argv[1],"numeric-small"))numeric_cases(0);
    else if(!strcmp(argv[1],"route"))route_cases_run(1);
    else if(!strcmp(argv[1],"route-small"))route_cases_run(0);
    else if(!strcmp(argv[1],"witness") && nu==4)witness();
    else return 1;
    return 0;
}
