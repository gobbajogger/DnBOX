#include <stdint.h>
float triangle_reference(uint32_t p, float f) {
 float t=(float)p*0x1p-32f;
 int low=t<0.5f;
 float q=4.0f*t;
 float y=low ? q-1.0f : 3.0f-q;
 float z=low ? -1.0f : 1.0f;
 if(f>0.0f)y+=f*(z-y);
 return y;
}
float triangle_candidate(uint32_t p, float f) {
#ifdef BROKEN
 int low=p<0x80000000u;
#else
 int low=p<0x7fffffc0u;
#endif
 float q=(float)p*0x1p-30f;
 float y=low ? q-1.0f : 3.0f-q;
 float z=low ? -1.0f : 1.0f;
 if(f>0.0f)y+=f*(z-y);
 return y;
}
float triangle_scaled_compare(uint32_t p, float f) {
 float q=(float)p*0x1p-30f;
 int low=q<2.0f;
 float y=low ? q-1.0f : 3.0f-q;
 float z=low ? -1.0f : 1.0f;
 if(f>0.0f)y+=f*(z-y);
 return y;
}
float pulse_saw_reference(uint32_t p, float f) {
 float t=(float)p*0x1p-32f;
 float y=t<0.125f ? -1.0f : 1.0f;
 float z=2.0f*t-1.0f;
 if(f>0.0f)y+=f*(z-y);
 return y;
}
float pulse_saw_scaled_compare(uint32_t p, float f) {
 float q=(float)p*0x1p-31f;
 float y=q<0.25f ? -1.0f : 1.0f;
 float z=q-1.0f;
 if(f>0.0f)y+=f*(z-y);
 return y;
}
