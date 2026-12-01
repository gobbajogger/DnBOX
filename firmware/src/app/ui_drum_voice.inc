/* SPDX-License-Identifier: GPL-3.0-only */
/* R22 drum voice / SOUND page. Generated paths from
 * from-dot/R22-gallery/views/909-voice-00..10.svg and 808-voice-00..10.svg.
 * Included from ui.c after drum_strip_glyph. */

static const char *const DV_VOICE_NAMES[] = {
    "KICK", "SNARE", "LOW TOM", "MID TOM", "HIGH TOM", "RIMSHOT", "HANDCLAP",
    "CLOSED HAT", "OPEN HAT", "CRASH", "RIDE", "COWBELL", "CYMBAL"};
static const uint8_t DV_808_TAIL[]={11,12,8,7};

static const char *dv_voice_name(int t, int v)
{
    if (v < 0 || v >= NDRUM) return "KIT";
    if (t == T_808 && v >= 7) v=DV_808_TAIL[v-7];
    return DV_VOICE_NAMES[v];
}

/* The lower graph's identity ("KICK 808/1"); its small role icon hugs the text. */
static UI_DRAW char *dv_identity(char *label,int t,int v)
{
    put_i(put_s(put_s(label,dv_voice_name(t,v)),t==T_808?" 808/":" 909/"),v+1);
    return label;
}
#define DV_ROLE_ICON_X(w) ((w)-8)    /* icon centre (x+33) 14 px after text ending at 11+w */
static void dv_full_title(char *t, int part, int v)
{
    put_s(put_s(t, part == PART_808 ? "808 " : "909 "), dv_voice_name(part == PART_808 ? T_808 : T_909, v));
}

/* Lossless coordinate stream: exact multiples of 100 in 800..13500
 * use one byte; every other authored 15-bit coordinate uses two bytes.
 * This is an exact representation, not geometric quantisation. */
static const uint8_t DV_XY_PACKED[] = {
    17, 48, 142, 141, 148, 194, 146, 242, 147, 142, 150, 243, 146, 69, 60, 144,
    229, 157, 201, 143, 112, 160, 158, 141, 228, 163, 15, 140, 67, 87, 19, 92,
    137, 90, 97, 136, 127, 102, 135, 252, 107, 12, 112, 135, 252, 117, 136, 127,
    122, 137, 90, 127, 19, 182, 223, 140, 67, 185, 96, 141, 228, 188, 62, 143,
    112, 191, 122, 144, 229, 195, 20, 146, 69, 199, 12, 147, 142, 203, 97, 148,
    194, 208, 20, 48, 199, 74, 55, 190, 128, 60, 181, 182, 63, 107, 64, 164,
    34, 63, 62, 60, 146, 142, 55, 17, 48, 17, 48, 188, 40, 46, 187, 146,
    153, 139, 185, 219, 68, 183, 31, 161, 63, 124, 163, 251, 175, 107, 165, 178,
    102, 90, 166, 133, 165, 178, 80, 163, 251, 158, 209, 161, 63, 156, 21, 68,
    154, 94, 153, 139, 58, 46, 154, 94, 144, 165, 156, 21, 24, 158, 209, 136,
    241, 80, 134, 53, 166, 133, 132, 126, 102, 2, 175, 107, 132, 126, 124, 134,
    53, 183, 31, 136, 241, 185, 219, 24, 187, 146, 144, 165, 188, 40, 46, 190,
    128, 16, 189, 231, 138, 254, 188, 37, 24, 185, 90, 141, 203, 181, 182, 142,
    202, 177, 121, 143, 105, 107, 32, 168, 95, 143, 105, 164, 34, 142, 202, 160,
    126, 141, 203, 157, 179, 24, 155, 241, 138, 254, 62, 16, 155, 241, 135, 194,
    157, 179, 8, 160, 126, 132, 245, 164, 34, 131, 246, 168, 95, 131, 87, 107,
    0, 177, 121, 131, 87, 181, 182, 131, 246, 185, 90, 132, 245, 188, 37, 8,
    189, 231, 135, 194, 190, 128, 16, 193, 160, 16, 192, 235, 138, 254, 190, 218,
    24, 187, 144, 141, 203, 183, 70, 142, 202, 178, 72, 143, 105, 107, 32, 167,
    144, 143, 105, 162, 146, 142, 202, 158, 72, 141, 203, 154, 254, 24, 152, 237,
    138, 254, 54, 16, 152, 237, 135, 194, 154, 254, 8, 158, 72, 132, 245, 162,
    146, 131, 246, 167, 144, 131, 87, 107, 0, 178, 72, 131, 87, 183, 70, 131,
    246, 187, 144, 132, 245, 190, 218, 8, 192, 235, 135, 194, 193, 160, 16, 197,
    136, 16, 196, 177, 138, 254, 194, 60, 24, 190, 83, 141, 203, 185, 58, 142,
    202, 179, 75, 143, 105, 107, 32, 166, 141, 143, 105, 160, 158, 142, 202, 155,
    133, 141, 203, 151, 156, 24, 149, 39, 138, 254, 44, 16, 149, 39, 135, 194,
    151, 156, 8, 155, 133, 132, 245, 160, 158, 131, 246, 166, 141, 131, 87, 107,
    0, 179, 75, 131, 87, 185, 58, 131, 246, 190, 83, 132, 245, 194, 60, 8,
    196, 177, 135, 194, 197, 136, 16, 198, 80, 62, 197, 97, 157, 120, 194, 166,
    159, 114, 190, 78, 161, 37, 184, 164, 162, 115, 178, 12, 163, 68, 102, 83,
    163, 228, 163, 68, 67, 162, 115, 151, 162, 161, 37, 147, 74, 159, 114, 144,
    143, 157, 120, 32, 62, 144, 143, 153, 56, 147, 74, 151, 62, 151, 162, 149,
    139, 67, 148, 61, 163, 228, 147, 108, 102, 41, 178, 12, 147, 108, 184, 164,
    148, 61, 190, 78, 149, 139, 194, 166, 151, 62, 197, 97, 153, 56, 198, 80,
    62, 200, 68, 22, 199, 85, 141, 99, 196, 154, 142, 241, 192, 66, 144, 71,
    186, 152, 145, 77, 180, 0, 145, 242, 107, 146, 42, 165, 216, 145, 242, 72,
    145, 77, 153, 150, 144, 71, 149, 62, 142, 241, 146, 131, 141, 99, 37, 22,
    146, 131, 138, 13, 149, 62, 136, 127, 153, 150, 135, 41, 72, 134, 35, 165,
    216, 133, 126, 107, 133, 70, 180, 0, 133, 126, 186, 152, 134, 35, 192, 66,
    135, 41, 196, 154, 136, 127, 199, 85, 138, 13, 200, 68, 22, 12, 44, 82,
    25, 87, 138, 229, 92, 137, 102, 97, 136, 104, 102, 135, 233, 107, 135, 235,
    112, 136, 108, 117, 137, 110, 122, 20, 210, 8, 29, 202, 118, 145, 181, 194,
    104, 148, 61, 185, 220, 150, 13, 117, 151, 37, 167, 78, 151, 132, 67, 151,
    43, 146, 204, 150, 26, 12, 44, 12, 44, 27, 28, 47, 138, 165, 67, 13,
    87, 134, 189, 107, 8, 127, 134, 189, 188, 140, 13, 196, 92, 138, 165, 204,
    44, 28, 196, 92, 144, 95, 188, 140, 146, 4, 127, 147, 2, 107, 147, 86,
    87, 147, 2, 67, 146, 4, 47, 144, 95, 27, 28, 27, 28, 27, 46, 47,
    145, 151, 67, 143, 23, 87, 141, 150, 107, 141, 22, 127, 141, 150, 188, 140,
    143, 23, 196, 92, 145, 151, 204, 44, 46, 196, 92, 151, 81, 188, 140, 152,
    231, 127, 153, 219, 107, 59, 87, 153, 219, 67, 152, 231, 47, 151, 81, 27,
    46, 27, 46, 27, 75, 47, 158, 29, 67, 156, 119, 87, 155, 122, 107, 155,
    38, 127, 155, 122, 188, 140, 156, 119, 196, 92, 158, 29, 204, 44, 75, 196,
    92, 162, 252, 188, 140, 164, 209, 127, 165, 234, 107, 90, 87, 165, 234, 67,
    164, 209, 47, 162, 252, 27, 75, 27, 75, 76, 2, 184, 164, 2, 200, 68,
    85, 193, 110, 166, 163, 186, 152, 168, 72, 179, 194, 169, 70, 107, 169, 154,
    166, 22, 169, 70, 72, 168, 72, 152, 106, 166, 163, 37, 85, 76, 2, 32,
    62, 32, 82, 150, 118, 165, 75, 67, 166, 210, 164, 34, 167, 188, 102, 168,
    10, 177, 206, 167, 188, 184, 164, 166, 210, 191, 122, 165, 75, 198, 80, 82,
    198, 80, 62, 37, 22, 37, 69, 152, 106, 160, 230, 72, 162, 234, 166, 22,
    164, 31, 107, 164, 134, 179, 194, 164, 31, 186, 152, 162, 234, 193, 110, 160,
    230, 200, 68, 69, 200, 68, 22, 44, 16, 44, 69, 154, 119, 160, 77, 160,
    158, 161, 227, 166, 197, 162, 215, 107, 82, 179, 19, 162, 215, 185, 58, 161,
    227, 191, 97, 160, 77, 197, 136, 69, 197, 136, 16, 54, 16, 54, 56, 157,
    101, 155, 57, 162, 146, 156, 207, 167, 191, 157, 195, 107, 69, 178, 25, 157,
    195, 183, 70, 156, 207, 188, 115, 155, 57, 193, 160, 56, 193, 160, 16, 62,
    16, 62, 50, 159, 189, 152, 225, 164, 34, 154, 119, 168, 135, 155, 107, 107,
    63, 177, 81, 155, 107, 181, 182, 154, 119, 186, 27, 152, 225, 190, 128, 50,
    190, 128, 16, 22, 82, 69, 36, 86, 54, 62, 79, 112, 74, 189, 184, 26,
    198, 80, 44, 183, 120, 92, 84, 102, 22, 82, 30, 57, 150, 93, 155, 135,
    157, 226, 157, 14, 165, 103, 157, 248, 107, 158, 70, 180, 113, 157, 248, 187,
    246, 157, 14, 195, 123, 155, 135, 203, 0, 57, 42, 59, 153, 225, 156, 188,
    160, 58, 158, 145, 166, 147, 159, 170, 107, 74, 179, 69, 159, 170, 185, 158,
    158, 145, 191, 247, 156, 188, 198, 80, 59, 46, 85, 155, 13, 162, 93, 161,
    2, 160, 246, 166, 247, 160, 30, 107, 159, 214, 178, 225, 160, 30, 184, 214,
    160, 246, 190, 203, 162, 93, 196, 192, 85, 83, 30, 105, 4, 122, 20, 102,
    47, 83, 30, 150, 218, 32, 150, 218, 55, 55, 72, 47, 100, 152, 206, 32,
    152, 206, 42, 154, 94, 32, 154, 94, 36, 62, 39, 62, 67, 67, 79, 48,
    97, 68, 17, 186, 252, 17, 76, 99, 184, 164, 99, 77, 85, 87, 71, 77,
    99, 184, 164, 99, 92, 100, 112, 100, 95, 73, 119, 73, 95, 92, 119, 92,
    97, 3, 117, 3, 97, 17, 117, 17, 102, 89, 112, 75, 102, 90, 102, 102,
    107, 128, 100, 107, 1, 107, 128, 200, 107, 16, 107, 13, 107, 99, 107, 36,
    107, 97, 107, 43, 107, 59, 107, 64, 107, 95, 107, 74, 107, 108, 107, 93,
    107, 109, 127, 85, 184, 164, 71, 184, 164, 79, 192, 16, 97, 188, 140, 0,
    95, 61, 190, 128, 39, 190, 128, 67, 191, 122, 32, 191, 122, 36, 193, 10,
    32, 193, 10, 42, 193, 60, 72, 196, 92, 100, 193, 160, 6, 108, 67, 194,
    254, 32, 194, 254, 55, 198, 80, 130, 88, 203, 0, 9, 200, 68, 5, 208,
    20, 129, 44, 206, 32, 32, 213, 240, 36,
};
static unsigned dv_coordinate_next(unsigned *offset)
{
    unsigned a=DV_XY_PACKED[(*offset)++];
    return a<128 ? (a+8)*100 : ((a&127)<<8)|DV_XY_PACKED[(*offset)++];
}
static const uint8_t DV_POLY_PACKED[] = {
    107, 200, 154, 41, 156, 84, 224, 167, 64, 78, 33, 68, 217, 232, 22, 53,
    38, 201, 20, 100, 42, 108, 83, 192, 167, 32, 82, 225, 45, 217, 241, 150,
    89, 10, 79, 21, 114, 41, 16, 85, 184, 72, 182, 190, 165, 151, 130, 79,
    5, 139, 10, 191, 200, 30, 184, 12, 83, 192, 169, 96, 81, 225, 56, 217,
    223, 150, 150, 10, 74, 21, 102, 168, 164, 178, 224, 170, 48, 86, 161, 93,
    146, 18, 147, 130, 10, 244, 20, 208, 41, 104, 84, 200, 149, 52, 50, 9,
    160, 2, 60, 5, 137, 10, 236, 20, 60, 42, 244, 137, 114, 168, 96, 77,
    161, 170, 2, 0, 68, 133, 10, 223, 20, 214, 144, 53, 83, 56, 169, 192,
    79, 129, 156, 66, 136, 178, 209, 45, 106, 76, 146, 41, 200, 84, 216, 166,
    128, 79, 65, 164, 194, 91, 178, 227, 45, 179, 20, 158, 42, 228, 82, 32,
    170, 112, 145, 108, 125, 75, 47, 5, 159, 10, 22, 21, 126, 145, 61, 112,
    25, 166, 128, 83, 193, 162, 194, 113, 178, 191, 45, 45, 21, 148, 42, 204,
    80, 73, 101, 193, 85, 97, 172, 66, 214, 152, 104, 10, 137, 76, 250, 68,
    57, 84, 176, 166, 80, 85, 33, 87, 210, 200, 36, 128, 10, 240, 20, 36,
    42, 176, 83, 240, 168, 208, 46, 73, 137, 73, 65, 5, 122, 10, 232, 20,
    52, 42, 0,
};
static unsigned dv_path(unsigned i)
{
    unsigned bit=i*17,at=bit>>3;
    unsigned word=(unsigned)DV_POLY_PACKED[at] | ((unsigned)DV_POLY_PACKED[at+1]<<8) | ((unsigned)DV_POLY_PACKED[at+2]<<16);
    return (word>>(bit&7))&131071u;
}
typedef struct { uint8_t first, npoly; } dv_body_t;
static const dv_body_t DV_BODY[2][NDRUM] = {
    {
        {0, 5},
        {5, 8},
        {13, 6},
        {19, 5},
        {24, 5},
        {29, 4},
        {33, 4},
        {37, 6},
        {43, 7},
        {50, 4},
        {54, 3},
    },
    {
        {57, 5},
        {62, 8},
        {70, 6},
        {76, 5},
        {81, 5},
        {86, 4},
        {90, 4},
        {94, 3},
        {97, 4},
        {101, 7},
        {108, 6},
    },
};

/* R22 layout (main-area y, origin at the first row under the 20 px header). */
#define DV_MAIN(y_screen) ((y_screen) - HDR_H)
static int dv_band_h(int band) { return band == 2 ? KNOB_H : BAND_H; }

static void dv_header_battery(int x, int y)
{
    int lvl = plat_battery();
    int bars, i;
    uint16_t ink = SOUND_GRAY;
    bars = lvl < 0 ? 0 : lvl > 3 ? 3 : lvl;
    if (bars < 0) bars = 0;
    /* r20 battery: 14 x 8 outline, three cells. */
    rbox(x, y, 14, 8, 1, SOUND_FACE);
    cv_rect(x, y, 14, 1, ink);
    cv_rect(x, y+7, 14, 1, ink);
    cv_rect(x, y, 1, 8, ink);
    cv_rect(x+13, y, 1, 8, ink);
    cv_rect(x+14, y+2, 2, 4, ink);
    for (i = 0; i < 3; i++) {
        uint16_t c = (i < bars) ? ink : SOUND_LINE;
        cv_rect(x+2+i*4, y+2, 3, 4, c);
    }
}

static UI_DRAW void dv_body_pictogram(int t, int v, int x, int y, float scale, float env, uint16_t col)
{
    if (v < 0 || v >= NDRUM) return;
    float s=3.0f * scale * (1.0f + 0.06f * env);
#if X0X_CANVAS_TAPE
    if (cv_tape_capturing) {
        const int16_t args[]={t,v,x,y,col};
        const float more[]={scale,env};
        /* Authored paths span at most 6.3 units from y=5.4. Include the AA stroke. */
        int extent = 2 + (int)(6.3f * s + 1.8f * scale);
        cv_tape_write(CVT_DRUM,y+16-extent,y+17+extent,args,sizeof args,more,sizeof more);
        return;
    }
#endif
    const dv_body_t *body=&DV_BODY[t==T_808][v];
    uint16_t ink=env > 0.02f ? blend(col, C_WHITE, (int)(env * 6.0f + 0.5f)) : col;
    for (int p=0; p<body->npoly; p++){
        unsigned path=dv_path(body->first + p), offset=path&2047u, n=path>>11;
        if(n>64)n=64;
        float old_x=0,old_y=0;
        for(unsigned i=0;i<n;i++){
            float px=(float)dv_coordinate_next(&offset) / 1000.0f;
            float py=(float)dv_coordinate_next(&offset) / 1000.0f;
            float next_x=(float)x + (px - 11.0f) * s + 11.0f * 3.0f;
            float next_y=(float)y + (py - 5.4f) * s + 5.4f * 3.0f;
            if(i)cv_stroke_aa(old_x,old_y,next_x,next_y,3.6f*scale,ink);
            old_x=next_x;old_y=next_y;
        }
    }
}

/* TUNE: one R22 pitch contour for every tune control, drawn after the 909 KICK
 * law (hold, then the pitch drop). Unit box 0..32 x 0..13 on the same scale as
 * ATTACK/DECAY: lv 1 = top, a part-colour antialiased contour over a dim baseline,
 * and a dim tick from the contour down to the baseline at `mark` (the kick's
 * time constant; the hold end elsewhere). DEPTH (no baseline) and PITCH (a
 * carrier wave) stay distinct. */
#define DV_TUNE_N 25
static UI_DRAW void dv_tune_contour(float ox,float oy,float sx,float sy,const float *lv,float mark,uint16_t col)
{
    float xy[2*DV_TUNE_N];
    int base=(int)(oy+13.f*sy+.5f),k=(int)(mark*(DV_TUNE_N-1)+.5f);
    if(k<0)k=0;if(k>DV_TUNE_N-1)k=DV_TUNE_N-1;
    cv_rect((int)(ox+sx+.5f),base,(int)(30.f*sx+.5f),1,C_LINE);
    for(int i=0;i<DV_TUNE_N;i++) {
        xy[2*i]=ox+(1.f+30.f*(float)i/(DV_TUNE_N-1))*sx;
        xy[2*i+1]=oy+(1.f+11.f*(1.f-fm_clampf(lv[i],0.f,1.f)))*sy;
    }
    /* Sparse dim hatch under the contour (every other sample): TUNE reads as a
     * shape over its baseline, never as DEPTH's bare sweep line. */
    for(int i=0;i<DV_TUNE_N;i++){         /* the mark sample is the brighter tick */
        int x=(int)(xy[2*i]+.5f),y=(int)(xy[2*i+1]+.5f)+1+(i!=k);
        if(base>y && (i==k || !(i&1)))cv_rect(x,y,1,base-y,blend(C_LINE,col,i==k?10:4));
    }
    cv_poly_aa(xy,DV_TUNE_N,col);
}
/* The same contour where the engine has no pitch-drop law: the height follows the
 * tune position p (0..1 on the control's own axis), the drop shape is fixed. */
static UI_DRAW float dv_tune_level(float p,float t)
{
    float top=.35f+.6f*fm_clampf(p,0.f,1.f);
    float h=1.f+8.3f*(t-.25f);                /* ~exp2(-12x) fall, without exp */
    return t<.25f?top:top-.3f*(1.f-1.f/(h*h));
}
static UI_DRAW void dv_tune_shape(float ox,float oy,float sx,float sy,float p,uint16_t col)
{
    float lv[DV_TUNE_N];
    for(int i=0;i<DV_TUNE_N;i++)lv[i]=dv_tune_level(p,(float)i/(DV_TUNE_N-1));
    dv_tune_contour(ox,oy,sx,sy,lv,.25f,col);
}

/* One projection for the small kick preview and its actual sounding marker.
 * Keep its 40..400 Hz domain distinct from the full-row 20..640 Hz graph. */
static UI_DRAW float dv_sweep_level(float hz)
{
    float level=fm_log2f(hz/40.f)/3.32f;
    if(level<0)level=0;if(level>1)level=1;
    return level;
}

/* Common control-to-physical-value boundary for the kick glyph and KIT plot.
 * An eased input is only substituted for the currently drawn glyph control. */
static UI_DRAW void dv_kick_pitch_controls(float *out,int edit,int value)
{
    static const uint8_t pots[3]={0,4,5};
    for(int i=0;i<3;i++){
        int pot=pots[i];
        pref_t r=PR(R_ENG,T_909,DR_BD,pot);
        out[i]=dg_si(r,pot,pot==edit?value:matrix_value(r));
    }
    out[1]*=.01f;
}

/* Scale of the selected single-control bank on the standard drum page. */
#define DV_ACTIVE_SINGLE_SCALE 1.8f

/* Live AA glyph in an R22 slot. Box origin is the path origin (unit 0..32, 0..17). */
static UI_DRAW void dv_glyph(pref_t r, float ev, float ox, float oy, float sx, float sy, uint16_t col)
{
    int role = drum_strip_role(r);
    int val = (int)(ev + (ev >= 0 ? 0.5f : -0.5f));
    const x0x_param_t *d = pref_desc(r);
    float q = d && d->max ? ev / (float)d->max : 0;
    float e = 0;
    uint32_t age = 0xffffffffu;
    int live = drum_live(r, &age, &e);
    int i, n;
    float xy[80];
    if (q < 0) q = 0;
    if (q > 1) q = 1;
    if (r.kind == R_ENG && r.a == T_909 && r.b == DR_BD && r.c == 5) {
        /* PITCH projects its semitone setpoint over 40 ms, independently
         * of how much DEPTH applies that setting to the sounding kick.
         * Ask the same evaluator for the fully applied, settled carrier. */
        float hz=engine_bd909_hz(6.f,1.f,dg_si(r,5,val),1000.f);
        n=0;
        for(i=0;i<=32;i++) {
            float t=(float)i/32.f;
            xy[2*n]=ox+(1.f+30.f*t)*sx;
            xy[2*n+1]=oy+(4.5f-5.f*fm_sinf(6.28318531f*hz*.04f*t))*sy;n++;
        }
        cv_poly_aa(xy,n,col);return;
    }
    if (role == DG_TUNE || (role == DG_NONE && d && name_is(d, "Tune"))) {
        float p = q;                          /* the knob position, as the fork used */
        dv_tune_shape(ox, oy, sx, sy, p, col);
        if (live) {
            /* The hit cursor rides the contour as the struck voice decays. */
            float t = 1.f - e;
            ui_curve_cursor((int)(ox + (1.f + 30.f * t) * sx + .5f),
                            (int)(oy + (1.f + 11.f * (1.f - dv_tune_level(p, t))) * sy + .5f), C_WHITE);
        }
        return;
    }
    if (role == DG_ATTACK) {
        if (r.b == 0 && sx == 1.375f && sy == 1.5f) {
            /* KICK in both kits: a fixed x-position beater impulse whose height
             * is the ATTACK amount (909: linear click gain, fixed 3 ms). */
            int x = (int)ox, y = (int)oy + 19;
            int h = (int)(18.f*q+.5f);
            uint16_t ink = live && age < 30u ? C_WHITE : col;
            cv_rect(x+7,y,35,1,col);
            if (h) cv_rect(x+2,y-h+1,2,h,ink);
            return;
        }
        /* Normalized rising-edge symbol: x encodes attack AMOUNT, not time.
         * The parameter and its percentage retain the engine's click amount.
         * Zero is vertical; larger amounts lengthen the visible rising ramp. */
        float end=1.f+30.f*q;
        n=0;
        xy[2*n]=ox+sx;xy[2*n+1]=oy+12.f*sy;n++;
        xy[2*n]=ox+end*sx;xy[2*n+1]=oy;n++;
        xy[2*n]=ox+31.f*sx;xy[2*n+1]=oy;n++;
        cv_poly_aa(xy, n, live && age < 30u ? C_WHITE : col);
        return;
    }
    if (role == DG_DECAY || role == DG_NTAIL) {
        float ms = 0, reach, hold=role==DG_NTAIL?24.f:0.f;
        int uu = engine_param_si(r.a, r.b, r.c, val, &ms);
        if (uu == X0X_U_S) ms *= 1000.0f;
        if (uu != X0X_U_MS && uu != X0X_U_S) ms = q * 4000.0f;
        /* ms is the physical fall time; hold is separate. */
        if (ms < 0) ms = 0;
        if (ms > 4000) ms = 4000;
        reach = 8.0f + 23.0f * fm_sqrtf((ms+hold) / 4000.0f); /* 8..31 */
        n = 0;
        for (i = 0; i <= 16; i++) {
            float t = (float)i / 16.0f;
            float px,py;
            if(r.a==T_909 && (uu==X0X_U_MS || uu==X0X_U_S)) {
                /* The production 909 exponential reaches 1e-5 at Decay ms.
                 * A common 2s axis makes changing decay visibly meaningful. */
                px=1.f+30.f*t;
                float elapsed=fm_maxf(0.f,2000.f*t-hold),fall=ms;
                py=12.f*(1.f-fm_exp2f(-16.60964047f*elapsed/(fall>0?fall:1.f)));
            } else {
                /* Untimed 808 controls remain raw controls, not invented ms. */
                px=1.f+t*reach;
                py=12.f*(1.f-fm_exp2f(-t*(2.2f+3.f*(1.f-q))));
                if(t*reach>reach-.01f)py=12.f;
            }
            xy[2*n] = ox + px * sx; xy[2*n+1] = oy + py * sy; n++;
        }
        float back=dg_live_back(r,live);
        uint16_t idle_col=!live && back<1.f?blend(C_LINE,col,(int)(16.f*back)):col;
        cv_poly_aa(xy, n, live?C_LINE:idle_col);
        if(live) {
            /* Same -60dB envelope/remaining-tail law as dg_tail, in the R22
             * viewbox. The approved idle curve stays as a dim ghost. */
            float level=fm_clampf(e,.001f,1.f);
            int noisy=role==DG_NTAIL;
            int xe=(noisy || uu==X0X_U_MS || uu==X0X_U_S)?dg_tail_px(ms+hold):2+(int)(q*23.f+.5f);
            float shift=(float)xe*fm_log2f(level)/-9.966f;
            uint32_t seed=noisy?age/40u:0;
            n=0;
            /* Preserve dg_tail's integer envelope/noise law and age-seeded
             * fill strokes, affinely scaled into this R22 viewbox. */
            for(i=0;(float)i<=(float)xe-shift;i++) {
                float amplitude=fm_exp2f(-9.966f*((float)i+shift)/(float)xe);
                int height=(int)(amplitude*(OG_H-2)+.5f);
                if(noisy)height=height*(40+dg_rnd((i+(int)shift)*7+(int)seed))/140;
                if(height>0) {
                    float px=ox+(1.f+(reach-1.f)*(float)i/(float)xe)*sx;
                    float py=oy+12.f*(1.f-(float)height/(OG_H-2))*sy;
                    xy[2*n]=px;xy[2*n+1]=py;n++;
                    if(i==0 || (noisy && i%5==0))
                        cv_line_aa(px,py,px,oy+12.f*sy,i?col:C_WHITE);
                }
            }
            if(n>1)cv_poly_aa(xy,n,col);
        }
        return;
    }
    if (role == DG_BDSWEEP) { /* Tune and Depth preview the kick pitch drop. */
        float controls[3];
        dv_kick_pitch_controls(controls,r.c,val);
        float tau=controls[0],m=controls[1],pm=controls[2];
        if (r.c == 0) {
            /* TUNE is the drop's time constant: draw the engine's own hold-then-drop
             * law at full depth (DEPTH draws the applied amount), with the tick at
             * the time constant. One antialiased contour at every slot size. */
            float lv[DV_TUNE_N];
            for (i = 0; i < DV_TUNE_N; i++)
                lv[i] = dv_sweep_level(engine_bd909_hz(tau, 1.f, pm, (float)i * 100.f / (DV_TUNE_N - 1)));
            if (live && age == UINT32_MAX) age = 0;  /* bit-zero sentinel on an even tick */
            float back = dg_live_back(r, live);
            if (!live && back < 1.f) col = blend(C_LINE, col, (int)(16.f * back));
            dv_tune_contour(ox, oy, sx, sy, lv, tau / 100.f, col);
            if (live && age < 100u) {
                /* X follows the hit age along the same law. */
                float t = (float)age / 100.f;
                float level = dv_sweep_level(engine_bd909_hz(tau, 1.f, pm, (float)age));
                ui_curve_cursor((int)(ox + (1.f + 30.f * t) * sx + .5f),
                                (int)(oy + (1.f + 11.f * (1.f - level)) * sy + .5f), C_WHITE);
            }
            return;
        }
        n = 0;
        for (i = 0; i <= 24; i++) {
            float tms = (float)i * 100.0f / 24.0f;
            float hz = engine_bd909_hz(tau, m, pm, tms);
            float yv = dv_sweep_level(hz);
            xy[2*n] = ox + (31.0f * (float)i / 24.0f) * sx;
            xy[2*n+1] = oy + (12.0f * (1.0f - yv)) * sy;
            n++;
        }
        cv_poly_aa(xy, n, col);
        /* The sounding kick latches its own sweep; a next-note control edit
         * must not move this marker onto the newly requested preview. */
        float ms,hz;
        if(engine_bd909_pitch_view(&ms,&hz) && ms>=0 && ms<=100) {
            float level=dv_sweep_level(hz);
            int mx=(int)(ox+31.f*ms/100.f*sx+.5f);
            int my=(int)(oy+12.f*(1.f-level)*sy+.5f);
            ui_curve_cursor(mx,my,C_WHITE);
        }
        return;
    }
    if (role == DG_LPF) {
        /* Actual one-pole 808 BD tone response; logarithmic frequency axis.
         * bd_trigger sets c=1-exp(-2*pi*fc/sr), fc=300*20^(pot/127). */
        float hz=300.f*fm_exp2f(q*4.32192809f);
        float c=1.f-fm_exp2f(-6.28318531f*hz/44100.f*1.44269504f),a=1.f-c;
        n=0;
        for(i=0;i<=24;i++) {
            float t=(float)i/24.f,freq=100.f*fm_exp2f(t*7.78463485f);
            float den=1.f+a*a-2.f*a*fm_cosf(6.28318531f*freq/44100.f);
            float mag=den>0?c/fm_sqrtf(den):1.f;
            if(mag>1)mag=1;
            if(mag<0)mag=0;
            xy[2*n]=ox+31.f*t*sx;xy[2*n+1]=oy+(1.f+11.f*(1.f-mag))*sy;n++;
        }
        cv_poly_aa(xy, n, col);
        return;
    }
    if (role == DG_ACCENT) {
        /* The focused standard KIT slot uses the shared strike peaks. */
        if (sx == DV_ACTIVE_SINGLE_SCALE && sy == DV_ACTIVE_SINGLE_SCALE &&
            pg.n && pg.group[cur_page()] == GR_KIT &&
            ((r.a == T_808 && ui.sel[PART_808] != D8_CP && name_is(d,"Accent")) ||
             (r.a == T_909 && ui.sel[PART_909] == DR_BD && r.b == NDRUM && r.c == 1))) {
            dg_accent((int)ox+4,(int)oy,43,22,q,live,e,col);
            return;
        }
        /* four ticks, height follows accent */
        float hmax = 4.0f + 8.0f * q;
        for (i = 0; i < 4; i++) {
            float hx = 2.0f + i * 8.0f;
            float hh = hmax * (0.25f + 0.25f * (float)i);
            cv_line_aa(ox + hx * sx, oy + 12 * sy, ox + hx * sx, oy + (12.0f - hh) * sy, col);
        }
        return;
    }
    if (role == DG_SNAPPY || role == DG_SHELLS) {
        /* a live burst / two shells, scaled into the slot */
        float k = live ? (0.35f + 0.65f * e) : 1.0f;
        if (role == DG_SHELLS) {
            float tp = ev, ang = (tp <= 64 ? ev / 128.0f : 0.5f + (ev - 64.0f) * (0.5f / 63.0f)) * 1.5708f;
            float levels[2]={fm_cosf(ang) * 12.0f * k,fm_sinf(ang) * 12.0f * k};
            float base=oy+12*sy;
            for(int shell=0;shell<2;shell++){
                int x=7+shell*10;
                float peak=oy+(12-levels[shell])*sy;
                float middle=ox+(x+4)*sx;
                cv_line_aa(ox+x*sx,base,middle,peak,col);
                cv_line_aa(middle,peak,ox+(x+8)*sx,base,col);
            }
        } else {
            n = 0;
            for (i = 0; i <= 16; i++) {
                float t = (float)i / 16.0f;
                float envp = fm_exp2f(-t * 3.5f);
                float h = q * k * envp * 12.0f;
                xy[2*n] = ox + (1 + t * 30) * sx;
                xy[2*n+1] = oy + (12.0f - h) * sy;
                n++;
            }
            cv_poly_aa(xy, n, col);
        }
        return;
    }
    if (d && d->names && d->max < 4) {
        /* A 2..4-way switch (TYPE TOM/CONGA, RIM/CLAVE, CLAP/MARACAS): one pip
         * per position, the chosen one filled; a value arc cannot show a choice. */
        int m = d->max + 1, w = (int)(30.f * sx) / m, y = (int)(oy + 4.f * sy), h = (int)(6.f * sy);
        for (i = 0; i < m; i++) {
            int x = (int)(ox + sx) + i * w;
            if (i == val) cv_rect(x, y, w - 3, h, col); else rbox(x, y, w - 3, h, 1, C_LINE);
        }
        return;
    }
    /* fallback: a value-scaled arc */
    n = 0;
    for (i = 0; i <= 12; i++) {
        float t = (float)i / 12.0f;
        xy[2*n] = ox + (1 + t * 30) * sx;
        xy[2*n+1] = oy + (12.0f - 12.0f * q * fm_sinf(t * 3.1416f)) * sy;
        n++;
    }
    cv_poly_aa(xy, n, col);
}

static UI_DRAW void dv_value_text(pref_t r, int ev_i, int cx, int y, uint16_t col, int large)
{
    char t[24];
    const felucca_font_t *f = large ? &FONT_S : &FONT_T;
    dv_readout(t,r,ev_i);
    text_c(cx, y, f, t, col);
}

/* Format helpers already exist; text_c used above. */

static UI_DRAW int dv_909_curve(int voice,drum_curve_t *curve)
{
    engine_decay_view_t v;
    if(!engine_drum909_decay_view(voice,&v))return 0;
    int pot=voice<=DR_HT?1:voice==DR_CH || voice==DR_OH?0:2;
    float horizon;
    if(!drum909_param_si(voice,pot,127,&horizon))return 0;
    memset(curve,0,sizeof *curve);
    curve->peak=v.peak;
    curve->elapsed=v.elapsed_ms;
    curve->level=v.level;
    curve->window=horizon;
    if(voice==DR_SD){curve->hold=24.f;curve->window=24.f+horizon;}
    curve->fall=v.decay_ms/fm_logf(fm_maxf(1.001f,v.peak/.00001f));
    return 1;
}

static UI_DRAW float dv_curve_level(const drum_curve_t *v,float ms)
{
    float t=ms-v->delay;
    if(t<0)return 0;
    if(t<v->rise_end)return v->peak*(1.f-fm_expf(-t/v->rise_tau));
    float peak=v->rise_end>0?v->peak*(1.f-fm_expf(-v->rise_end/v->rise_tau)):v->peak;
    t=fm_maxf(0.f,t-v->rise_end-v->hold);
    return v->linear?fm_maxf(0.f,peak-v->peak*t/v->fall):peak*fm_expf(-t/v->fall);
}
static UI_DRAW int dv_kick_pitch_y(float hz,int top,int bottom)
{
    float octaves=fm_clampf(fm_log2f(hz/20.f),0.f,5.f);
    return bottom-(int)((bottom-top)*octaves*.2f+.5f);
}

/* 100% / 50% / 0% level axes and the 50% guide; returns the plot bottom. */
static UI_DRAW int dv_level_axes(int top,int bottom)
{
    bottom-=FONT_T.h+2;
    int mid=(top+bottom)/2;
    cv_line(33,mid,227,mid,SOUND_LINE);
    text_r(29,top-2,&FONT_T,"100%",SOUND_GRAY);
    text_r(29,mid-3,&FONT_T,"50%",SOUND_GRAY);
    text_r(29,bottom-4,&FONT_T,"0%",SOUND_GRAY);
    return bottom;
}

static UI_DRAW void dv_curve_row(drum_curve_t *v,int kick,int top,int bottom,uint16_t col)
{
    if(bottom<cv_y0 || top>=cv_y1 || top>=bottom)return;
    float controls[3],elapsed=v->elapsed,level=v->level;
    if(kick) {
        dv_kick_pitch_controls(controls,-1,0);
        if(!engine_bd909_pitch_view(&elapsed,&level))elapsed=-1;
    }
    int left=13,width=214;
    /* The admitted 909 KIT graph has only 29 px; preserve the axes of the
     * taller amplitude rows. */
    if(!kick && bottom-top>=36) {
        /* A physical time/level scale explains natural empty plot regions.
         * The plotted window is not the selected decay control. Dense rows
         * keep their existing plot instead of squeezing in unreadable axes. */
        int end=bottom;
        char time[16];
        left=33;width=194;bottom=dv_level_axes(top,bottom);
        cv_line(left+width/2,top,left+width/2,bottom,SOUND_LINE);
        cv_text(left,end-FONT_T.h,&FONT_T,"0",SOUND_GRAY);
        put_i(time,(int)(v->window*.5f+.5f));
        text_c(left+width/2,end-FONT_T.h,&FONT_T,time,SOUND_GRAY);
        put_s(put_i(time,(int)(v->window+.5f)),"ms");
        text_r(left+width,end-FONT_T.h,&FONT_T,time,SOUND_GRAY);
    }
    float points[72];
    float onset[3]={v->delay,v->delay+v->rise_end,v->delay+v->rise_end+v->hold};
    int used=0,stage=0,i=0;
    while(i<=32) {
        float t=v->window*i/32.f;
        if(stage<3 && onset[stage]<t)t=onset[stage++];else i++;
        points[used++]=(float)left+(float)width*t/v->window;
        if(kick){
            float hz=engine_bd909_hz(controls[0],controls[1],controls[2],t);
            points[used++]=dv_kick_pitch_y(hz,top,bottom);
        } else points[used++]=bottom-(bottom-top)*fm_minf(1.f,dv_curve_level(v,t));
    }
    cv_poly_aa(points,used/2,col);
    if(elapsed>=0 && elapsed<=v->window){
        int x=left+(int)((float)width*elapsed/v->window+.5f);
        int y=kick?dv_kick_pitch_y(level,top,bottom):
            bottom-(int)((bottom-top)*fm_clampf(level,0,1)+.5f);
        ui_curve_cursor(x,y,SOUND_INK);
    }
}

/* A bounded stage curve is a target-law preview. The separate right-hand
 * level tick is actual owner state, not reconstructed horizontal progress. */
static UI_DRAW void dv_bound_stage(drum_curve_t *v,int stage,int top,int off,uint16_t col)
{
    if(!v || !(v->peak>=0 && v->peak<1.e30f) ||
       !(v->rise_tau>0 && v->rise_tau<1.e30f) ||
       !(v->rise_end>0 && v->rise_end<1.e30f) ||
       !(v->fall>0 && v->fall<1.e30f) ||
       !(v->window>0 && v->window<1.e30f))return;
    float points[68],window=stage==1?90.f:stage==2?650.f:v->window;
    float end=stage==1?fm_minf(window,v->rise_end):window;
    int height=stage==0?48:20,bottom=top+height;
    int used=0,knot=stage!=0;
    for(int i=0;i<=32;) {
        float ms=end*i/32.f;
        if(!knot && v->rise_end<ms){ms=v->rise_end;knot=1;}else i++;
        float level=stage==1?1.f-fm_expf(-ms/v->rise_tau):
                    stage==2?dv_curve_level(v,v->delay+v->rise_end+v->hold+ms):dv_curve_level(v,ms);
        points[2*used]=13.f+214.f*ms/window;
        points[2*used+1]=bottom-off-height*fm_clampf(level,0,1);used++;
    }
    cv_poly_aa(points,used,col);
    char label[16];put_s(put_i(label,(int)window),"ms");
    cv_text(13,bottom-off,&FONT_T,"0",SOUND_GRAY);
    text_r(227,bottom-off,&FONT_T,label,SOUND_GRAY);
    if(v->elapsed>=0 && v->level>=0 && v->level<1.e30f) {
        int y=bottom-off-(int)(height*fm_clampf(v->level,0,1)+.5f);
        cv_rect(230,y,3,1,SOUND_INK);
    }
}
/* Shared identity and white-key window. Preserve selected-owner bounds and
 * the legacy generic window fallback; neither changes sequencer state. */
static UI_DRAW void dv_voice_steps(int t,int v,int identity_y,int step_y,int strict)
{
    uint16_t col=part_col();
    const dpart_t *dp=&cur_pat()->drum[ui.part];
    int len=dp->len,shown_len=len;
    unsigned first=(unsigned)ui.spage*16u;
    if(!strict){if(first>=NSTEPS)first=0;if(shown_len<1)shown_len=16;}
    char label[32];
    cv_text(11,identity_y,&FONT_T,dv_identity(label,t,v),col);
    /* no "P# / length" here: the header carries P#, the step ruler shows the window, and
     * LENGTH is its own control (FINAL-REFERENCES: "1-16 / 17" restates LENGTH) */
    (void)shown_len;
    for(int s=0;s<16;s++) {
        int absolute=(int)first+s,sx=9+s*14;
        int valid=absolute<NSTEPS && absolute<len;
        int hit=valid && sm_get(dp->hit[v],absolute);
        int live=seq.playing && eng_step[TRK_DRUM+ui.part]%(len?len:16)==absolute;
        if(strict&&!valid)live=0;
        cv_rect(sx,step_y,11,4,live?C_WHITE:hit?col:SOUND_LINE);
        put_i(label,absolute+1);text_c(sx+5,step_y+6,&FONT_T,label,SOUND_GRAY);
    }
}

/* Nominal target 99% stage duration, never an observed transition time. */
/* One readout per stage: its physical 99% duration where the owner has a curve, else the knob
 * percentage. Never both (FINAL-REFERENCES 808-HANDCLAP: "% alongside ms"). */
static UI_DRAW void dv_stage_value(char *out,char stage,int lettered,int have,float ms,int raw)
{
    char *q=out;if(lettered){*q++=stage;*q++=' ';}
    if(have)put_s(put_d1(q,ms,0),"ms");else put_s(put_i(q,(raw*100+63)/127),"%");
}

static UI_DRAW void dv_cp_stage_page(int band)
{
    int off=HDR_H+band*BAND_H,page=cur_page();
    uint16_t col=part_col(),ink=page==0?SOUND_INK:SOUND_GRAY;
    drum_curve_t attack={.elapsed=-1},decay={.elapsed=-1};
    int choice=matrix_value(pg.r[0][2]);
    int attack_owner=engine_drum808_param_curve_preview(D8_CP,3,choice,matrix_value(pg.r[0][1]),&attack);
    int decay_owner=engine_drum808_param_curve_preview(D8_CP,2,choice,matrix_value(pg.r[0][3]),&decay);
    int selected=decay_owner==D8S_MA+1;
    rbox(3,24-off,234,213,UI_PANEL_RADIUS,SOUND_FACE);
    cv_text(11,28-off,&FONT_T,page==0?"SOUND":"KIT",ink);
    if(!key_sounds())cv_text(91,28-off,&FONT_T,"KEY SOUND OFF",SOUND_GRAY);
    char label[32];put_i(put_s(put_i(label,page+1),"/"),pg.n);
    text_r(232,28-off,&FONT_T,label,SOUND_GRAY);
    const int slots[2]={0,2};
    for(int i=0;i<2;i++) {
        pref_t r=pg.r[0][slots[i]];int center=i?155:83,value=matrix_value(r);
        text_c(center,40-off,&FONT_T,i?"TYPE":"TUNE",SOUND_GRAY);   /* the bank title above is SOUND */
        dv_glyph(r,ui_ease_float(r,value),center-22,53-off,1.375f,1.f,col);
        dv_value_text(r,value,center,72-off,SOUND_WHITE,1);
    }
    /* TYPE CLAP: the clap's own attack (its rise comes from the shared MA stage); only
     * TYPE MARACAS names the maracas. */
    cv_text(13,88-off,&FONT_T,selected?"MARACAS AD":"ATTACK",SOUND_GRAY);
    int have_a=attack_owner==D8S_MA+1;
    dv_stage_value(label,'A',selected,have_a,attack.rise_end,matrix_value(pg.r[0][1]));
    if(selected)cv_text(13,100-off,&FONT_T,label,ink);
    else text_r(227,88-off,&FONT_T,label,ink);
    if(selected) {
        /* Both editable stages belong to MA: one AD graph, never two owners. */
        dv_stage_value(label,'D',1,decay_owner==D8S_MA+1,decay.fall*4.60517f,matrix_value(pg.r[0][3]));
        text_r(227,100-off,&FONT_T,label,ink);
        if(have_a) {
            decay.rise_tau=attack.rise_tau;decay.rise_end=attack.rise_end;
            if(attack.elapsed>=0){decay.elapsed=attack.elapsed;decay.level=attack.level;}
        }
        dv_bound_stage(&decay,0,116,off,col);
    } else {
        if(have_a)dv_bound_stage(&attack,1,100,off,col);
        text_c(120,132-off,&FONT_T,"CLAP DECAY",SOUND_GRAY);
        dv_stage_value(label,'D',0,decay_owner==D8S_CP+1,decay.fall*4.60517f,matrix_value(pg.r[0][3]));
        text_r(227,132-off,&FONT_T,label,ink);
        if(decay_owner==D8S_CP+1)dv_bound_stage(&decay,2,144,off,col);
    }
    pref_t kit=pg.r[1][0];int kv=matrix_value(kit);
    cv_text(11,180-off,&FONT_T,"KIT ACCENT",page==1?SOUND_INK:SOUND_GRAY);
    dv_glyph(kit,ui_ease_float(kit,kv),105,179-off,.7f,.7f,col);
    dv_value_text(kit,kv,214,180-off,SOUND_WHITE,0);
    dv_voice_steps(T_808,D8_CP,200-off,212-off,1);
}

static UI_DRAW void dv_upper_caption(char *caption,const x0x_param_t *d,int max)
{
    if(d && d->name && name_is(d,"P.Dpth")){put_s(caption,"DEPTH");return;}
    int j=0;
    if(d && d->name)for(;j<max && d->name[j];j++){
        char ch=d->name[j];
        caption[j]=ch>='a' && ch<='z'?ch-32:ch;
    }
    caption[j]=0;
}

static UI_DRAW void dv_control_caption(pref_t r,int cx,int y)
{
    char caption[16];   /* the presentation name (TYPE, Depth), not the raw DSP id */
    const char *n=pref_name(r);int j=0;
    for(;j<14 && n && n[j];j++)caption[j]=n[j]>='a' && n[j]<='z'?n[j]-32:n[j];
    caption[j]=0;
    text_c(cx,y,&FONT_T,caption,SOUND_GRAY);
}

/* Existing placements in a standard drum bank, indexed by selection and
 * whether the bank has multiple controls. Offsets are from the row top.
 * A zero visible height keeps the selected single slot's lower-edge test only.
 * The selected multi-control row is 72 px high: value y = 72 - 16, and
 * glyph clipping height = 18 * 1.5 + 2. */
typedef struct {
    float sx, sy;
    uint8_t glyph_y, value_y, visible_height;
} dv_bank_slot_t;
static const dv_bank_slot_t dv_bank_slots[2][2] = {
    { /* Summary */  {1.3f, 1.5f, 5, 15, 20}, {.62f, .76f, 29, 29, 17} },
    { /* Selected */ {DV_ACTIVE_SINGLE_SCALE, DV_ACTIVE_SINGLE_SCALE, 23, 35, 0},
                     {1.375f, 1.5f, 28, 56, 29} }
};

/* The AMP bank's slot zero is K5 on SMK (K1 on the generic host). */
/* Level axes without a time scale. An 808 voice with a DECAY knob but no engine
 * time law (KICK, toms) draws the knob-driven untimed fall (geometric per sample,
 * steeper as DECAY drops), with no ms window; otherwise chrome only. */
static UI_DRAW void dv_untimed_row(int t,int v,int top,int bottom,uint16_t col)
{
    if(bottom<cv_y0 || top>=cv_y1 || bottom-top<20)return;
    bottom=dv_level_axes(top,bottom);
    cv_line(33,bottom,227,bottom,SOUND_LINE);
    if(t!=T_808)return;
    pref_t r=find_ref(t,v,"Decay");          /* 808 pots are 0..127 */
    if(r.kind!=R_ENG)return;
    float q=(float)matrix_value(r)/127.f,g=.1f+q*(.3f+.535f*q),lv=1.f,x=33.f,xy[130];
    for(int i=0;i<130;i+=2,lv*=g,x+=3.03125f){xy[i]=x;xy[i+1]=bottom-(bottom-top)*lv;}
    cv_poly_aa(xy,65,col);
}

static UI_DRAW __attribute__((noinline)) void dv_kick_decay_caption(int page,int x,int y,uint16_t col)
{
    char caption[32];
    char *value=put_s(caption,"DECAY ")   /* no K-number prefix: "K5DECAY" read as one cryptic word */;
    pref_t r=pg.r[page][0];
    dv_readout(value,r,matrix_value(r));
    text_r(x,y,&FONT_T,caption,col);
}

static UI_DRAW void dv_bank_focus(int y,int height)
{
    rbox(6,y,228,height,UI_PANEL_RADIUS,ui_theme_light?SOUND_SELECT:RGB(36,48,54));
}

static UI_DRAW void draw_drum_voice(int band)
{
    int off = band * BAND_H, bh = dv_band_h(band);
    int t = ui.part == PART_808 ? T_808 : T_909;
    int v = ui.sel[ui.part];
    int page = cur_page();
    int bd_amp = -1;
    int kick_kit = t == T_909 && v == DR_BD && pg.group[page] == GR_KIT;
    int n = pg.n;
    int p, y, active;
    uint16_t col = part_col();
    uint16_t ink = col, gray = SOUND_GRAY;
    uint32_t age = 0;
    float env = 0;
    int live;
    int body_y, yb;
    cv_rect(0, 0, 240, bh, SOUND_BASE);
    if(t==T_808 && v==D8_CP){dv_cp_stage_page(band);return;}

    /* body surface + banks: R22 y=24 (screen) => main y=4, height grows with bank count. */
    yb = DV_MAIN(24);
    /* Keep the lower voice/step panel compact. Spare space belongs to the
     * active controls, not an empty box between the pictogram and steps. */
    {
        int by = yb - off;
        int body_h;
        int used = 0;
        uint8_t bank_cells[MAXPAGES];
        int ah;
        for (p = 0; p < n; p++) {
            if(t==T_909 && v==DR_BD && drum_amp_ref(pg.r[p][0])) {
                bd_amp=p;
                if(p==page || kick_kit) used+=32; /* K5 focus summary, not a second graph */
                continue;
            }
            int cells = 0;
            for(int k=0;k<4;k++)if(pg.r[p][k].kind!=R_NONE)cells++;
            bank_cells[p]=(uint8_t)cells;
            ah = (p == page) ? (cells==1?56:72) : (cells>1?42:32);
            used += ah;
        }
        body_h = used + 4;
        if (by + body_h > 0 && by < bh)
            rbox(3, by, 234, body_h, UI_PANEL_RADIUS, SOUND_FACE);
        /* banks */
        y = yb + 2;
        for (p = 0; p < n; p++) {
            if(p==bd_amp) {
                if(p==page || kick_kit) {
                    if(p==page)
                        dv_bank_focus(y-off,32);
                    cv_text(11,y+5-off,&FONT_T,"AMP",gray);
                    dv_kick_decay_caption(bd_amp,232,y+5-off,p==page?SOUND_INK:gray);
                    if(kick_kit)draw_drum_amp_inline(bd_amp,0,y-off,32,-1);
                    y+=32;
                }
                continue;
            }
            int cells = bank_cells[p],k;
            if (cells < 1) cells = 1;
            active = (p == page);
            ah = active ? (cells==1?56:72) : (cells>1?42:32);
            if (active) {
                int ay = y - off;
                if (ay + ah > 0 && ay < bh)
                    dv_bank_focus(ay,ah);
            }
            if(adsr_row(p)) {
                cv_text(11,y-off,&FONT_T,"AMP",gray);
                draw_adsr_inline(p,active,y,ah,off);y+=ah;continue;
            }
            /* labels */
            {
                                int ly = y + 2 - off;
                char pgind[8], a[16], b[16];
                const x0x_param_t *pd0;
                b[0] = 0;
                if (pg.r[p][0].kind == R_ENG && pg.r[p][0].b == NDRUM) {
                    put_s(a,"KIT");
                    put_s(b,kick_kit?"VELOCITY DEPTH":pref_name(pg.r[p][0]));
                } else {
                    put_s(a, "SOUND");
                    pd0 = pref_desc(pg.r[p][0]);
                    /* Multi-control rows already label each cell; a second
                     * first-control summary would overprint that caption. */
                    if (cells==1) dv_upper_caption(b,pd0,12);
                }
                if (ly + 12 > 0 && ly < bh) {
                    cv_text(11, ly, &FONT_T, a, gray);
                    if(p==0 && !key_sounds())cv_text(91,ly,&FONT_T,"KEY SOUND OFF",gray);
                    put_i(put_s(put_i(pgind,p+1),"/"),pg.n);
                    text_r(232, ly, &FONT_T, pgind, gray);
                }
                /* The second line may enter this strip after the first line
                 * has left it. Test its own bounds, not the first line's. */
                if (b[0] && ly + 24 > 0 && ly + 12 < bh)
                    cv_text(11, ly + 12, &FONT_T, b, gray);
            }
            /* glyphs + values */
            for (k = 0; k < 4; k++) {
                pref_t r = pg.r[p][k];
                int ev_i, vx, gy, gx;
                float ev;
                if (r.kind == R_NONE) continue;
                ev_i = matrix_value(r);
                ev = ui_ease_float(r,ev_i);
                /* Only the pictogram eases; numeric state is committed now. */
                int multi = cells > 1;
                const dv_bank_slot_t *slot = &dv_bank_slots[active][multi];
                int row_y = y - off;
                if (multi) {
                    int center = 6 + (228*(2*k+1))/(2*cells);
                    gx = center - 22;
                    vx = active ? center : gx + 40;
                    dv_control_caption(r, center, row_y + 14);
                } else {
                    gx = active ? 92 : 98;
                    vx = 214;
                }
                gy = row_y + slot->glyph_y;
                if (gy < bh && (slot->visible_height == 0 || gy + slot->visible_height > 0))
                    dv_glyph(r, ev, (float)gx, (float)gy, slot->sx, slot->sy, active ? ink : gray);
                int vy = row_y + slot->value_y;
                if (!active || !multi || (vy < bh && vy + 16 > 0))
                    dv_value_text(r,ev_i,vx,vy,SOUND_WHITE,active || !multi);
            }
            y += ah;
        }
        body_y = yb + body_h + 4; /* gap before the lower panel */
    }

    /* lower panel: body pictogram, voice name, P1/16, 16-step strip */
    live = engine_drum_view(ui.part, v, &age, &env);
    if (!live) env = 0;
    {
        int py = body_y - off;
        int ph = 237 - HDR_H - body_y; /* to screen y=237 */
        if (ph < 40) ph = 40;
        if (py + ph > 0 && py < bh) {
            rbox(3, py, 234, ph, UI_PANEL_RADIUS, SOUND_FACE);
            /* Real voice identity and actual16 steps share the remaining
             * context surface. Rows reflow; no activity or data is invented. */
            /* One continuous16-step window, matching the white-key input.
             * Keep the voice identity above it, never over the step lane. */
            int step_top=body_y+ph-25;
            drum_curve_t curve;
            int graph;
            if(kick_kit){
                memset(&curve,0,sizeof curve);
                curve.window=160;
                graph=1;
            } else graph=t==T_808?engine_drum808_curve(v,&curve):dv_909_curve(v,&curve);
            char id[32];
            int icon_x=DV_ROLE_ICON_X(tw(&FONT_T,dv_identity(id,t,v)));
            /* The small role icon is the 909-style mark (808 bodies with legs read
             * as a figure at this size); KICK..HANDCLAP share voice slots. */
            int icon_t=t==T_808 && v<=D8_CP?T_909:t;
            dv_body_pictogram(icon_t,v,icon_x,body_y-9-off,.32f,env,col);
            if(bd_amp>=0 && !kick_kit) {
                draw_drum_amp_inline(bd_amp,bd_amp==page,py,step_top-body_y,1);
                if(bd_amp!=page)dv_kick_decay_caption(bd_amp,139,body_y+3-off,gray);
            } else {
                /* Keep the existing physical knobs, voice and all 16 steps; the
                 * envelope uses the full width between them. Without an engine
                 * time law (drum808_sound_curve has none for 808 KICK/toms; 909
                 * RIMSHOT has no decay view) the same AMP ENV graph keeps its level
                 * axes and no ms window; 808 KICK/toms draw their DECAY knob's
                 * untimed fall. */
                const char *role="AMP ENV";
                if(graph) {
                    if(kick_kit)role="PITCH ENV";
                    if((t==T_909 && v==DR_SD) || (t==T_808 && v==D8_SD))role="NOISE ENV";
                    else if((t==T_909 && v==DR_CP) || (t==T_808 && v==D8_CP && curve.delay>0))role="TAIL ENV";
                    else if(t==T_808 && v==D8_CB)role="BODY ENV";
                    else if(t==T_808 && v==D8_CY)role="SUSTAIN";
                }
                cv_text(133,body_y+3-off,&FONT_T,role,gray);
                if(graph)dv_curve_row(&curve,kick_kit,body_y+17-off,step_top-4-off,col);
                else dv_untimed_row(t,v,body_y+17-off,step_top-4-off,col);
            }
            dv_voice_steps(t,v,body_y+3-off,step_top-off,0);
        }
    }
}


