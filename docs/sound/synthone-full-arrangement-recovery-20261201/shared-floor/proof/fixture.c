#include "addresses.h"
#include "drum909_dsp.h"
#include "chicago_fx2_compact.h"
typedef union {uint32_t u;float f;} word;
typedef struct {uint32_t mode,count,copy;} options;
#define config ((const volatile options*)0x020f0000)
#define input ((const volatile word*)0x020f0010)
#define output ((volatile unsigned*)0x01c80000)
extern void fixture_begin(void);
static void copy(unsigned dst,unsigned src,unsigned n)
{
    volatile unsigned char *d=(void*)dst;const unsigned char *s=(void*)src;while(n--)*d++=*s++;
}
static unsigned relocated(unsigned p)
{
    return config->copy && p>=A__s1_hot_load && p<A__s1_hot_load_end?p+A__s1_hot_start-A__s1_hot_load:p;
}
#define CALL(n,t) ((t)relocated(A_##n))
void fixture(void)
{
    copy(A__rt_start,A__rt_load,A__rt_end-A__rt_start);
    copy(A__data_start,A__data_load,A__data_end-A__data_start);
    if(config->copy)copy(A__s1_hot_start,A__s1_hot_load,A__s1_hot_load_end-A__s1_hot_load);
    *(volatile unsigned*)A_s1_hot_delta=config->copy?A__s1_hot_start-A__s1_hot_load:0;
    *(volatile unsigned*)A_fm1_delay_code_delta=0;
    unsigned pos=4,mode=config->mode,count=config->count;
    fixture_begin();
    if(!mode){
        for(unsigned i=0;i<count;i++)output[pos++]=((word){.f=CALL(fm_floorf,float(*)(float))(input[i].f)}).u;
    } else if(mode==1){
        d9_shape_t shape={6,1.f,.125f,8.f,2.5f};float state[2]={-.625f,0.f};
        for(unsigned i=0;i<count;i++){
            float x=input[i].f,a=x*0.0625f;
            output[pos++]=((word){.f=CALL(fm_wrap_pi,float(*)(float))(x)}).u;
            output[pos++]=CALL(floor_mul,int(*)(float,float))(input[count+i].f,689.0625f);
            output[pos++]=((word){.f=CALL(d9_shape_other,float(*)(const d9_shape_t*,float,float*))( &shape,a,state)}).u;
            output[pos++]=((word){.f=state[0]}).u;output[pos++]=((word){.f=state[1]}).u;
            output[pos++]=((word){.f=CALL(ui_miami_wave_value,float(*)(int,int,float))(1,1,a)}).u;
        }
    }else if(mode==2){
        /* Initialize only the routed capture state, without LCD traffic.
         * The linked capture routine writes the record into the real canvas pool. */
        *(volatile unsigned char*)A_cv_tape_capturing=1;
        *(volatile unsigned char*)A_cv_tape_error=0;
        *(volatile unsigned*)A_cv_y0=0;*(volatile unsigned*)A_cv_y1=120;
        *(volatile unsigned*)A_cv_oy=0;
        for(unsigned i=0;i<count;i++){
            float cy=32.f+input[i].f*.0625f;
            *(volatile unsigned short*)A_cv_tape_used=0;
            CALL(disc,void(*)(float,float,float,unsigned short))(12.5f,cy,2.75f,0xace1u);
            unsigned used=*(volatile unsigned short*)A_cv_tape_used;
            if(used!=22 || *(volatile unsigned char*)A_cv_tape_error){output[3]=1;break;}
            unsigned dst=(unsigned)(output+pos);
            copy(dst,A_cv_store+TAPE_OFFSET,used);pos+=(used+3)/4;
        }
    }else{
        original_chicago_fx2_compact *c=(void*)0x01ca0000;
        typedef const original_chicago_fx2_kernel *(*select_t)(void*,unsigned);
        if(!CALL(original_chicago_fx2_compact_init,int(*)(original_chicago_fx2_compact*))(c))output[3]=2;
        const original_chicago_fx2_kernel *k=CALL(select_cold,select_t)(c,mode==3?3u:22u);
        if(k && k->context==c){
            k->reset(c);k->parameter(c,2,103);k->parameter(c,3,91);
            int16_t l[32],r[32];
            for(unsigned blk=0;blk<3;blk++){
                for(unsigned i=0;i<32;i++){l[i]=(int16_t)(i*1379u+blk*789u);r[i]=(int16_t)(i*543u-blk*993u);}
                k->process(c,l,r,32);
                for(unsigned i=0;i<32;i++)output[pos++]=(uint16_t)l[i]|((unsigned)(uint16_t)r[i]<<16);
            }
            /* Arena and union are scalar in these two selected modes; dyn queue is empty. */
            copy((unsigned)(output+pos),(unsigned)&c->arena,sizeof c->arena);pos+=sizeof c->arena/4;
            copy((unsigned)(output+pos),(unsigned)&c->state,sizeof c->state);pos+=sizeof c->state/4;
        }else output[3]=4;
    }
    output[1]=pos;output[2]=count;output[0]=0x53464c52;
}
