/* Called after existing resolved-control helpers, on the normal knob canvas.
 * Existing glyph implementations remain explicitly unqualified until replaced
 * by the canonical per-type adapters; this change establishes family geometry.
 */
/* Configured GROOVE roles, illustrated using the existing step pips. This
 * is not a generated pattern, captured hits, or absolute probability.
 * Protected anchors mark the two maximum-protection positions in the real
 * anchor curve (positions 0 and 4); other positions are not hard-locked. */
static UI_DRAW int break_groove_pips(pref_t r,int value,int cx,uint16_t col)
{
    if(r.kind!=R_BRKSET)return 0;
    int ink=(value*16+50)/100;
    if(r.c==BRK_COMPLEX){
        for(int i=0;i<8;i++){
            int x=cx-18+i*5;
            cv_rect(x,43,3,3,col);
            cv_rect(x,31+(i&1)*4,3,3,blend(C_LINE,col,ink));
        }
    } else if(r.c==BRK_ANCHOR){
        for(int i=0;i<8;i++){
            int x=cx-18+i*5, protected=(i&3)==0;
            cv_rect(x,38,3,3,C_LINE);
            if(protected)cv_rect(x,32,3,12,blend(C_LINE,col,ink));
        }
    } else if(r.c==BRK_FILL) {
        int enabled=pref_get(PR(R_BRKSET,0,0,BRK_PHRASE))!=0;
        for(int i=0;i<8;i++){
            int x=cx-18+i*4+(i>=4)*4;
            cv_rect(x,43,3,3,enabled?col:C_LINE);
            if(i>=4)cv_rect(x,32,3,4,enabled?blend(C_LINE,col,ink):C_LINE);
        }
        cv_rect(cx-1,32,1,14,C_LINE);
    } else if(r.c>=BRK_R2&&r.c<=BRK_R8) {
        static const uint8_t divisions[]={2,3,4,8};
        int division=divisions[r.c-BRK_R2];
        for(int i=0;i<division;i++)cv_rect(cx-17+i*35/division,32,2,8,col);
        cv_rect(cx-18,46,36,2,C_LINE);
        int amount=(value*36+50)/100;
        if(amount)cv_rect(cx-18,46,amount,2,col);
    } else if(r.c==BRK_BCHANCE||r.c==BRK_ROLL) {
        /* One split represents a choice, not generated hits. The right
         * side is B for loop selection or a repeat for ROLL. */
        int amount=(value*33+50)/100;
        cv_rect(cx-18,38,36,3,C_LINE);
        cv_rect(cx-18,32,2,7,C_HI);
        cv_rect(cx+16,32,2,7,col);
        cv_rect(cx-17+amount,37,2,6,col);
    } else return 0;
    return 1;
}
static const int16_t break_knob_cx[4]={32,90,149,207};
/* Help draws this box with the shared strip, whose RATE glyph sits 13 rows
 * lower than the page's (cv_oy-13 below); its slices move with it. */
#define BREAK_HELP_DY 13
/* SEQ page 0 only. Same words, centres and face on the page and on help,
 * at the same offset from the RATE glyph, so the A/B SLICES stay beside it. */
static void break_seq_page0_slices(int dy)
{
    if(ui.view!=V_SEQ || cur_page()!=0) return;
    for(int b=0;b<2;b++){
        char t[20];
        put_i(put_s(t,b?"B SLICES ":"A SLICES "),(int)brk_slice_count(&cur_pat()->brk,b));
        text_c(break_knob_cx[b+1],vc(&FONT_T,24+dy,10),&FONT_T,t,C_GRAY);
    }
}
static void break_layout_controls(void)
{
    const int16_t *centers=break_knob_cx;
    int pgi=cur_page();
    night_panel(3,146-KNOB_Y,234,64,0);
    for(int i=0;i<4;i++){
#if X0X_GFINAL_CHANCE_PROBE && defined(X0X_HOST)
        chance_knob_status[i]=CHANCE_NOT_TARGET;
#endif
        pref_t r=pg.r[pgi][i];const x0x_param_t *d=pref_desc(r);
        if(!d)continue;
        int cx=centers[i],val=pref_get(r),touched=ui.touched==i;
        char num[16],unit[8];
        text_c(cx,vc(&FONT_T,0,12),&FONT_T,caps_of(pref_name(r)),touched?C_WHITE:C_GRAY);
        if(lock_step()>=0){
            int lv=lock_of(r,lock_step());if(lv>=0)val=lv;
            if(lockable(r))dot(cx+24,5,1,lv>=0?C_AMB:C_LINE);
        }else if(has_motion(r)){
            int mv=motion_now(r);if(mv>=0)val=mv;
            dot(cx+24,5,1,mv>=0?C_WHITE:C_DIM);
        }
        /* Canonical body occupies173..191; preserve existing glyph value law
         * while moving its established y28 body to the new y15 local cell. */
        int old_oy=cv_oy;cv_oy-=13;
        if(!(perform_glyph(r,val,cx,part_col())||control_glyph(r,val,cx,part_col()))&&d->names&&d->max<12){
            int n=d->max+1,pw=n>6?3:6,w=n*(pw+2)-2;
            for(int k=0;k<n;k++)box(cx-w/2+k*(pw+2),33,pw,9,k==val?part_col():C_LINE);
        }
        cv_oy=old_oy;
        pref_value_of(r,val,num,unit);
        cell_value(cx,vc(&FONT_B,39,13),num,unit,touched?C_WHITE:C_HI);
    }
    /* The read-only slice counts sit centred in the empty cells beside
     * RATE (one column each), not bunched in a corner. */
    break_seq_page0_slices(0);
}
