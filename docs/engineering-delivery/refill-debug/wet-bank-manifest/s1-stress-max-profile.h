/* Diagnostic only: a pair of legal edits over factory preset #637.
 * Both profiles retain direct six-voice operation and intentionally differ
 * in oscillator shape/rates. This is a workload hypothesis, not worst-case proof. */
typedef struct { unsigned id; float a,b; } stress_max_edit;
static const stress_max_edit stress_max_edits[] = {
    {139,0,0}, /* tempo sync off, so fast lane Delay/LFO settings are literal */
    {0,.49f,.73f},{1,.57f,.51f},{2,.48f,.54f},{3,12,24},{4,24,12},
    {5,.72f,.67f},{6,.63f,.73f},{7,.20f,.24f},{9,0,0}, /* sine sub */
    {10,.68f,.71f},{11,4.35f,3.8f},{12,.15f,.12f}, /* FM, positive index, noise */
    {13,0,0},{14,.45f,.40f},{15,3.5f,4.7f},
    {45,0,0},{46,.40f,.51f},{47,5.9f,3.4f},
    {16,2400,2900},{17,.60f,.53f},{18,1,1},{19,.5f,.6f},
    {20,0,0},{22,.23f,.31f},{23,.34f,.45f},{24,.58f,.62f},{25,.75f,.83f},
    {26,.22f,.30f},{27,.38f,.46f},{28,.63f,.68f},{29,.71f,.81f},
    {35,.35f,.48f},{36,1.3f,1.9f},{37,1,1},{38,.76f,.72f},{40,.43f,.39f},
    {41,1,1},{42,.49f,.61f},{43,.028f,.034f},{44,.46f,.40f},
    {48,3,3},{49,3,3},{50,3,3},{51,3,3},{53,3,3},{54,3,3},{55,3,3},{56,3,3},{57,3,3},
    {115,0,0},{116,.46f,.51f},{117,2.1f,2.7f},{118,.65f,.72f},{119,.35f,.41f},
    {121,.42f,.47f},{122,3.0f,3.3f},{123,3.1f,2.8f},{124,2.8f,3.0f},
    {125,-36,-35},{126,-35,-36},{127,-36,-35},{146,1,1},{149,.65f,.72f}
};
