/* Directed witnesses for the common control body. Included by exercise.c. */
static void require_shared(int yes,const char *message,int code) {
    if(!yes){fprintf(stderr,"shared control fixture: %s\n",message);exit(code);}
}
static void set_current(s1c *s,unsigned id,float value) {
    s->t[id]=value;
    if(s1c_smap[id]>=0)s->c[s1c_smap[id]]=value;
}
static void prepared_setup(unsigned owner) {
    direct_setup(owner,0);s1c *s=&parts[owner].e;
    const unsigned ids[]={MONO,FTYPE,BLE,SUBSQ,LPITCH,LFM,LCUT,LDET,LMIX,LRES,LFENV,LNOISE,LDEC,KTRK,
        I1,I2,SEMI1,SEMI2,BAL,VOL1,VOL2,SUBV,FMV,FMA,NOISEV,CUT,RES,FMIX,FENV,
        L1I,L1A,L1R,L2I,L2A,L2R,AA,AD,AS,AR,FA,FD,FS,FR,DET2,PITCH_SCALE};
    const float values[]={0,0,0,0,1,3,3,0,0,0,0,0,0,0,
        .8f,.9f,12,-12,.25f,.5f,.5f,.125f,.25f,2.f,.01f,500.f,.125f,1.f,.5f,
        1,.5f,1,0,0,0,.25f,.5f,.75f,.5f,.25f,.25f,.75f,.5f,.125f,1};
    _Static_assert(sizeof ids/sizeof *ids==sizeof values/sizeof *values,"fixture controls");
    for(unsigned i=0;i<sizeof ids/sizeof *ids;i++)set_current(s,ids[i],values[i]);
    s->monos=330.f;s->mono_prev=0;s->port_c2=0;s->lfo_c2=1;
    s->lfo[0]=(s1u_lfo){.ph=.25f,.sm=-1,.o01=0,.o10=.5f};
    s->lfo[1]=(s1u_lfo){.ph=.25f,.sm=0,.o01=0,.o10=1};
    for(unsigned i=0;i<6;i++) {
        s1c_voice *v=s->v+i;v->freq=220.f+5.f*i;v->stage=1;v->gate=1;v->root=48+i;
        v->ea.prev=v->ef.prev=1;v->ea.mode=v->ef.mode=E_DEC;
        v->ea.y=v->ef.y=v->amp=v->fenv=.25f;v->ea.a=v->ef.a=.9995f;
        v->kbal=.25f;v->kc=1;
    }
    require_shared(prepare_voice(s,1.f,0.f,16)&&s->prepared_voice.active==2,"prepared admission setup",15);
#if DNBOX_DIAG_S1_LATE_FOLD
    require_shared(s->prepared_voice.late_fold_frames==16,"late-fold span setup",15);
#endif
#if DNBOX_DIAG_S1_KR16
    require_shared(s->prepared_voice.kr16==1,"KR16 span setup",15);
#endif
}
static void mixed_mode_cases(void) {
    static const int initial[]={1,2,8,0,-2,7};
    static const unsigned counts[]={2,1,1,2,2,1};
    static const int voices[]={0,3,4,1,5,2,0,3,4},expired[]={0,-1,-3,0,0,0,0,0,0};
    static const int prepared_modes[]={0,0,1,0,0,1},monos[]={0,1,0,0,1,0};
    static const int filters[]={1,2,0,0,-1,0};
    for(unsigned owner=0;owner<2;owner++) {
        prepared_setup(owner);s1c *s=&parts[owner].e;
#if DNBOX_DIAG_S1_LATE_FOLD
        s->prepared_voice.late_fold_frames=0;
#endif
#if DNBOX_DIAG_S1_KR16
        s->prepared_voice.kr16=0;
#endif
        for(unsigned i=0;i<6;i++)s->v[i].kc=initial[i];scope_reset();
        for(unsigned frame=0;frame<9;frame++)for(unsigned i=0;i<6;i++) {
            s->t[MONO]=prepared_modes[i]?from_raw(0x7fc12345u):monos[i]?.5f:-.5f;
            s->t[FTYPE]=prepared_modes[i]?from_raw(0x7fc23456u):(float)filters[i];
            float value=prepared_modes[i]?voice_run_prepared_edge(s,s->v+i):test_scalar_generic(s,s->v+i);
            emit(&value,sizeof value);
        }
        require_shared(test_control_entries==9&&!memcmp(test_control_voice,counts,sizeof counts),"mixed mode countdown schedule",15);
        for(unsigned j=0;j<9;j++) {
            int v=voices[j];int32_t *r=test_control_log[j];
            require_shared(r[0]==v&&r[1]==expired[j]&&r[2]==monos[v]&&r[3]==filters[v]&&r[5]==prepared_modes[v],"mixed mode captured arguments",15);
        }
        emit(test_control_log,9*sizeof test_control_log[0]);emit_state(owner);test_scope_active=0;
    }
    puts("shared modes: literal nine-entry schedule across generic/poly, generic/mono and prepared");
}
static void captured_and_envelope_cases(void) {
    static const uint32_t words[]={0,0x80000000u,0x3f000000u,0xbf000000u,0x7f800000u,0xff800000u,0x7fc12345u};
    static const int wanted[]={0,0,1,0,1,0,0};
    for(unsigned owner=0;owner<2;owner++)for(unsigned i=0;i<sizeof words/sizeof *words;i++) {
        direct_setup(owner,0);s1c *s=&parts[owner].e;s1c_voice *v=s->v;
        s->t[MONO]=from_raw(words[i]);s->t[FTYPE]=1;s->monos=330;
        v->kc=1;scope_reset();float out=test_scalar_generic(s,v);
        require_shared(test_control_entries==1&&test_control_log[0][2]==wanted[i]&&test_control_log[0][3]==1&&test_control_log[0][5]==0,"raw MONO must use original positive comparison",15);
        emit(&out,sizeof out);emit(test_control_log,sizeof test_control_log[0]);emit_state(owner);test_scope_active=0;
    }
    for(unsigned owner=0;owner<2;owner++)for(unsigned prepared=0;prepared<2;prepared++)for(unsigned attack=0;attack<2;attack++) {
        prepared_setup(owner);s1c *s=&parts[owner].e;s1c_voice *v=s->v;
#if DNBOX_DIAG_S1_LATE_FOLD
        s->prepared_voice.late_fold_frames=0;
#endif
#if DNBOX_DIAG_S1_KR16
        s->prepared_voice.kr16=0;
#endif
        s->t[MONO]=prepared?from_raw(0x7fc12345u):.5f;s->t[FTYPE]=prepared?from_raw(0x7fc23456u):1.f;
        v->ea.mode=v->ef.mode=attack?E_ATK:E_DEC;
        v->ea.y=v->ef.y=v->amp=v->fenv=attack?.984375f:.25f;
        v->ea.a=v->ef.a=.5f;v->kc=1;scope_reset();
        test_capture_flip=1;test_capture_flips=0;
        float out=prepared?voice_run_prepared_edge(s,v):test_scalar_generic(s,v);
        require_shared(!test_capture_flip&&test_capture_flips==1,"capture perturbation executed",15);
        require_shared(test_control_entries==1&&test_control_log[0][2]==(prepared?0:1)&&test_control_log[0][3]==(prepared?0:1)&&test_control_log[0][5]==(int)prepared,"control received pre-envelope captured arguments",15);
        require_shared((uint32_t)test_control_log[0][4]==(attack?0x3f7e0000u:0x3f000000u),"controls observed advanced filter envelope",15);
        require_shared(v->ea.mode==E_DEC&&v->ef.mode==E_DEC,"envelope transition precedes controls",15);
        emit(&out,sizeof out);emit(test_control_log,sizeof test_control_log[0]);emit_state(owner);test_scope_active=0;
    }
    puts("captures: raw MONO, prepared ignored globals, original mono/ft forwarding, literal decay/attack envelope ordering");
}
static void prepared_postlude_cases(void) {
#if DNBOX_DIAG_S1_LATE_FOLD && DNBOX_DIAG_S1_KR16
    static const unsigned late[]={1,1,0,1,1,0,0},long_tick[]={1,1,0,0,0,0,0};
    for(unsigned owner=0;owner<2;owner++)for(unsigned kind=0;kind<7;kind++) {
        prepared_setup(owner);s1c *s=&parts[owner].e;s1c_voice *v=s->v;
        v->fold_stage=0;v->folded_pole=0;v->kc=1;
        if(kind==1){v->ea.mode=v->ef.mode=E_ATK;v->ea.y=v->ef.y=v->amp=v->fenv=.984375f;v->ea.a=v->ef.a=.5f;}
        if(kind==2){v->stage=2;v->gate=v->ea.prev=v->ef.prev=0;v->ea.mode=v->ef.mode=E_REL;}
        if(kind==3)v->freq=451;
        if(kind==4)v->ef.a=.998f;
        if(kind==5)s->prepared_voice.late_fold_frames=0;
        if(kind==6)v->freq=513;
        unsigned before_late=s1c_late_fold_admits,before_kr=s1c_kr16_ticks;
        scope_reset();float out=voice_run_prepared_edge(s,v);
        require_shared(test_control_entries==1&&test_control_log[0][5]==1,"prepared postlude control entry",16);
        require_shared(s1c_late_fold_admits-before_late==late[kind],"late-fold follows fresh coefficients and envelope",16);
        require_shared(s1c_kr16_ticks-before_kr==long_tick[kind]&&v->kc==(long_tick[kind]?16:8),"KR16 follows late-fold admission",16);
        require_shared(v->fold_stage==(late[kind]?1:0),"late-fold state publication",16);
        if(kind==1)require_shared((uint32_t)test_control_log[0][4]==0x3f7e0000u&&v->ef.mode==E_DEC,"threshold transition enters prepared postlude",16);
        emit(&out,sizeof out);emit(test_control_log,sizeof test_control_log[0]);emit_state(owner);test_scope_active=0;
    }
    puts("prepared postlude: held/threshold admit; release/frequency/envelope/span rejects; exact late-fold then KR16");
#endif
}
static void shared_cases(void) {
    captured_and_envelope_cases();mixed_mode_cases();prepared_postlude_cases();
}
