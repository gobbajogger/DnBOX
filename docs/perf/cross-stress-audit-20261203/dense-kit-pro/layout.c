#include <stddef.h>
#include <stdint.h>
#include "drum808.h"
#include "drum909.h"
#include "breaks.h"
#define O(T,F) offsetof(T,F)
const uint32_t fields[] = {
sizeof(drum909_t), sizeof(drum808_t), sizeof(breaks_t),
O(drum909_t,bt[0].mute),O(drum909_t,bt[1].mute),O(drum909_t,tom[0].mute), O(drum909_t,tom[1].mute),O(drum909_t,tom[2].mute),O(drum909_t,rim.mute),O(drum909_t,clap.mute),
O(drum909_t,smp[0].playing),O(drum909_t,smp[1].playing),O(drum909_t,smp[2].playing),O(drum909_t,smp[3].playing),
O(drum808_t,bd.active),O(drum808_t,sd.active),O(drum808_t,tom[0].active),O(drum808_t,tom[1].active),O(drum808_t,tom[2].active),
O(drum808_t,rs.active),O(drum808_t,cl.active),O(drum808_t,cp.active),O(drum808_t,ma.active),O(drum808_t,cb.active),O(drum808_t,cy.active), O(drum808_t,ch.active),O(drum808_t,oh.active),
O(breaks_t,running),O(breaks_t,cur),O(breaks_t,st_slice),O(breaks_t,v[0].on),O(breaks_t,v[0].snap),O(breaks_t,v[0].pos),O(breaks_t,v[0].g),
O(breaks_t,v[1].on),O(breaks_t,v[1].snap),O(breaks_t,v[1].pos),O(breaks_t,v[1].g),O(brk_bank_t,adpcm) };
