static int cert(const s1c *s,const s1c_voice *v)
{
 const uint32_t dt=raw(v->osc_dt[0]);
 const uint32_t amp=raw(v->vamp),vol2=raw(P(VOL2));
 return raw(v->kbal)==0x3f800000u &&
        s->prepared_voice.osc_kind[0]==3 &&
        s->prepared_voice.osc_kind[1]==5 &&
        v->ph[1]-0x90000000u<=0x50000000u &&
        v->osc_step[1]<=0x10000000u &&
        dt>=0x00800000u&&dt<=0x3f000000u &&
        raw(s->prepared_voice.osc_frac[0])<=0x3f800000u &&
        raw(s->prepared_voice.osc_frac[1])<=0x3f800000u &&
        raw(P(VOL1))<=0x3f800000u &&
        amp>=0x3b800000u&&amp<=0x3f800000u &&
        (TEST_BAD || (vol2>=0x3b800000u&&vol2<=0x3f800000u));
}
static float trial(s1c *s,s1c_voice *v,int bl)
{
 float a,b;
 if(cert(s,v)){a=0.f;v->ph[0]+=v->osc_step[0];++hits;}
 else a=morph_decoded(&v->ph[0],v->osc_dt[0],s->prepared_voice.osc_kind[0],
                       s->prepared_voice.osc_frac[0],bl,v->osc_step[0] S1_TAG_ARG(1))*v->vamp*P(VOL1);
 b=morph_decoded(&v->ph[1],v->osc_dt[1],s->prepared_voice.osc_kind[1],
                  s->prepared_voice.osc_frac[1],bl,v->osc_step[1] S1_TAG_ARG(1))*v->vamp*P(VOL2);
 return fm_mac_add((1.f-v->kbal)*a,v->kbal,b);
}
