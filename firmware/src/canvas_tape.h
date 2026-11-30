/* SPDX-License-Identifier: GPL-3.0-only */
enum cv_tape_kind {
    CVT_RECT, CVT_LINE, CVT_TEXT, CVT_BOX, CVT_DISC, CVT_ARC,
    CVT_PLAY, CVT_ICON, CVT_WAVE, CVT_POLY, CVT_DRUM, CVT_CHANCE, CVT_PAT_GLYPH, CVT_TRACE
};
typedef struct {
    uint16_t begin, end, bg;
    uint8_t light;
} cv_tape_scene;
typedef struct {
    uint16_t size;
    int16_t oy;
    uint8_t kind, top, bottom, reserved;
} cv_tape_record;
#if !X0X_CANVAS_TAPE_FINAL
static uint16_t cv_tape_words[CV_TAPE_EXTRA_BYTES/sizeof(uint16_t)] __attribute__((section(".pool")));
#endif
static uint16_t cv_tape_used, cv_tape_clear_color;
static uint8_t cv_tape_capturing, cv_tape_error;
#ifdef X0X_HOST
static unsigned cv_tape_rejects, cv_tape_highwater;
#endif
static void cv_tape_begin_capture(void)
{
#if X0X_CANVAS_TAPE_FINAL
    lcd_sync(); /* A prior full-height header DMA may still read the shared rows. */
#endif
    cv_tape_used=0;
    cv_tape_capturing=1;
    cv_tape_error=0;
}
static void cv_tape_write(unsigned kind,int top,int bottom,const void *args,unsigned n,
                          const void *more,unsigned extra)
{
    top+=cv_oy;
    bottom+=cv_oy;
    if(top<cv_y0)top=cv_y0;
    if(bottom>cv_y1)bottom=cv_y1;
    if(top>=bottom || cv_tape_error)return;
    unsigned size=(sizeof(cv_tape_record)+n+extra+1u)&~1u;
    if(size>sizeof cv_tape_words-cv_tape_used){
        cv_tape_error=1;
#ifdef X0X_HOST
        ++cv_tape_rejects;
#endif
        return;
    }
    cv_tape_record r={size,cv_oy,kind,top,bottom,0};
    uint8_t *dst=(uint8_t *)cv_tape_words+cv_tape_used;
    dst[size-1u]=0; /* Deterministic alignment byte, including after DMA scratch. */
    memcpy(dst,&r,sizeof r);
    memcpy(dst+sizeof r,args,n);
    if(extra)memcpy(dst+sizeof r+n,more,extra);
    cv_tape_used+=size;
#ifdef X0X_HOST
    if(cv_tape_used>cv_tape_highwater)cv_tape_highwater=cv_tape_used;
#endif
}
#define CV_RECORD(op,top,bottom,...) do { \
    const int16_t args[]={__VA_ARGS__}; \
    cv_tape_write(op,top,bottom,args,sizeof args,0,0); \
} while(0)
#define CV_RECORD_FLOAT(op,top,bottom,ink,...) do { \
    const uint16_t args[]={ink}; const float extra[]={__VA_ARGS__}; \
    cv_tape_write(op,top,bottom,args,sizeof args,extra,sizeof extra); \
} while(0)
