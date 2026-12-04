float variable(float x,float sr){ return x/sr; }
float fixed(float x){ return x/44100.0f; }
float times(float x){ return x*(1.0f/44100.0f); }
float fused_correction(float x){
    float q = x * (1.0f/44100.0f);
    float r = __builtin_fmaf(-q,44100.0f,x);
    return __builtin_fmaf(r,1.0f/44100.0f,q);
}
