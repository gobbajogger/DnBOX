/* Additional range and real worker-slot witnesses. Included after shared-cases.inc. */
static void empty_sum_cases(void) {
    static const uint32_t words[]={0,0x80000000u,0x3f800000u,0xbe000000u,
        0x7f7fffffu,0x7f800000u,0xff800000u,0x7fc12345u};
    for(unsigned owner=0;owner<2;owner++)for(unsigned i=0;i<sizeof words/sizeof *words;i++) {
        direct_setup(owner,6);s1c *s=&parts[owner].e;s1c before=*s;
        float terms[6],saved[6];
        for(unsigned j=0;j<6;j++)terms[j]=from_raw(j&1?0x7fc34560u+j:0x80000000u+j);
        memcpy(saved,terms,sizeof terms);
        memset(test_kernel_visits,0,sizeof test_kernel_visits);test_visit_active=1;
        float result=run_range(s,1,0,1,0,terms,from_raw(words[i]));
        test_visit_active=0;
        require_shared(raw(result)==words[i],"empty range preserves incoming sum bits",17);
        require_shared(!memcmp(s,&before,sizeof before)&&!memcmp(terms,saved,sizeof terms),"empty range leaves state and terms unchanged",17);
        for(unsigned j=0;j<6;j++)require_shared(!test_kernel_visits[j],"empty range must not enter a kernel",17);
        emit(&result,sizeof result);emit(terms,sizeof terms);emit_state(owner);
    }
    puts("empty ranges: exact signed zeros/finite/infinite/NaN incoming sums; raw invalid controls untouched");
}
static void worker_slot_cases(void) {
#if DNBOX_S1_WORK_SPLIT && DNBOX_S1_COMMIT_TILE
    _Static_assert(S1C_SPLIT_UPPER>=3,"worker fixture needs inactive, negative-stage and negative-root slots");
    for(unsigned owner=0;owner<2;owner++) {
        direct_setup(owner,0);s1c *s=&parts[owner].e;
        s->v[DNBOX_S1_SPLIT_START].stage=0;
        s->v[DNBOX_S1_SPLIT_START+1].stage=-1;s->v[DNBOX_S1_SPLIT_START+1].root=-1;
        s->v[DNBOX_S1_SPLIT_START+2].root=-2;
        require_shared(!s->prepared_voice.active,"worker sentinel setup is generic",18);
        peer(1);memset(&shared,0,sizeof shared);shared.copy=*s;
        shared.len=2u*S1C_COMMIT_N;
        float sentinels[2][S1C_COMMIT_N][S1C_SPLIT_UPPER];
        for(unsigned slot=0;slot<2;slot++)for(unsigned f=0;f<S1C_COMMIT_N;f++)for(unsigned j=0;j<S1C_SPLIT_UPPER;j++) {
            unsigned n=slot*S1C_COMMIT_N*S1C_SPLIT_UPPER+f*S1C_SPLIT_UPPER+j;
            float value=from_raw(n&1?0x7fc12300u+n:0x80000000u+n);
            sentinels[slot][f][j]=shared.tile[slot].term[f][j]=value;
        }
        memset(test_kernel_visits,0,sizeof test_kernel_visits);test_visit_active=1;
        split_upper(0);test_visit_active=0;
        require_shared(shared.ready==2u*S1C_COMMIT_N&&shared.released==0,"worker publication schedule",18);
        for(unsigned i=0;i<6;i++) {
            unsigned wanted=i>DNBOX_S1_SPLIT_START?2u*S1C_COMMIT_N:0;
            require_shared(test_kernel_visits[i]==wanted,"worker keeps negative-stage/root voices active",18);
        }
        for(unsigned slot=0;slot<2;slot++)for(unsigned f=0;f<S1C_COMMIT_N;f++)
            require_shared(raw(shared.tile[slot].term[f][0])==raw(sentinels[slot][f][0]),"inactive actual worker slot remains unchanged",18);
        s1c state=shared.copy;
        state.rv.off=NULL;state.rv.m=state.rv.e=NULL;state.rv.st=NULL;
        state.wid.buf=NULL;state.wid.len=NULL;state.pool=state.dly_spare=NULL;
        for(unsigned i=0;i<4;i++){state.dl[i].buf=NULL;state.dl[i].m=state.dl[i].ex=NULL;}
        unsigned ready=shared.ready,released=shared.released;
        emit(&state,sizeof state);emit(shared.tile,sizeof shared.tile);
        emit(&ready,sizeof ready);emit(&released,sizeof released);emit(test_kernel_visits,sizeof test_kernel_visits);
        emit(arena[owner],sizeof arena[owner]);peer(0);
    }
    puts("actual worker: inactive sentinel slots preserved; negative stage/root processed; two tiles published");
#endif
}
static void batch_cases(void) {
    direct_cases();empty_sum_cases();worker_slot_cases();
}
