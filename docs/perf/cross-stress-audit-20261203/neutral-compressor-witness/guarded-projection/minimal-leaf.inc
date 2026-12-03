static inline unsigned word(float f) { return ((FB){.f=f}).u; }
static inline int small(unsigned a) {return a==0 || a-0x00800000u<=0x3f000000u;}
static inline int canon(const float s[4]){
 return word(s[0])<0x7f800000u && word(s[1])==0 && word(s[2])<0x7f800000u && word(s[3])==0x3f800000u;
}
static inline uint64_t neutral(float st[2][4],float l,float r,const s1u_cc *k,int up){
 const unsigned a=word(l)&0x7fffffffu,b=word(r)&0x7fffffffu;
 if(!small(a)||!small(b)||!canon(st[0])||!canon(st[1]))
  return (up?s1u_comp_pair_refresh:s1u_comp_pair_advance)(st,l,r,k);
 st[0][0]=((FB){.u=a}).f;
 st[1][0]=((FB){.u=b}).f;
 if(up) st[0][2]=st[1][2]=0;
 return (union {float ch[2];uint64_t bits;}){.ch={l,r}}.bits;
}
static uint64_t nr(float st[2][4],float l,float r,const s1u_cc *k){return neutral(st,l,r,k,1);}
static uint64_t na(float st[2][4],float l,float r,const s1u_cc *k){return neutral(st,l,r,k,0);}
