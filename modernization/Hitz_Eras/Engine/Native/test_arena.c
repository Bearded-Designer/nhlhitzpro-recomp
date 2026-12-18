/* Build on Linux with the patched native/src on the include path. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
typedef int32_t LONG;
typedef uint32_t DWORD;
static DWORD now=300;
static DWORD GetTickCount(void){return now;}
static LONG InterlockedExchange(volatile LONG *p,LONG x){LONG old=*p;*p=x;return old;}
static LONG InterlockedCompareExchange(volatile LONG *p,LONG x,LONG cmp){LONG old=*p;if(old==cmp)*p=x;return old;}
#include "eras_arena.h"
int main(void){
    FILE *f=fopen("events.bin","rb");unsigned char buf[128];unsigned off;
    float v[8];int i,j,k;int16_t pcm[1024],old[1024];
    assert(f);ar_start();assert(ar_ready && ar_count && !ar_live(now));
    for(i=1;i<=5;i++){
        assert(fread(&off,4,1,f)==1 && fread(buf,128,1,f)==1);
        now+=40000;assert(!ar_live(now));
        buf[88]^=4;eras_audio_read(off,buf,128);assert(!ar_live(now));buf[88]^=4;
        eras_audio_read(off,buf,128);now+=380;
        ar_constants(v,now);assert(v[3]==1);
        if(i==1)assert(!v[5]);
        if(i>=2)assert(v[5]>.15f);
        if(i==5)assert(v[6]>.9f);
        else assert(!v[6]);
    }
    fclose(f);
    now+=41000;assert(!ar_live(now));eras_audio_read(0xffffffffu,buf,128);
    now+=400;assert(ar_live(now));
    for(j=0;j<400;j++){
        for(k=0;k<1024;k++)pcm[k]=old[k]=(int16_t)(14000*sin((j*1024+k)*.02));
        eras_ambience(pcm,512);now+=11;
    }
    assert(memcmp(pcm,old,sizeof old));
    now+=40000;
    for(i=0;i<200;i++)eras_ambience(pcm,512);
    memcpy(old,pcm,sizeof pcm);eras_ambience(pcm,512);assert(!memcmp(pcm,old,sizeof old));
    puts("Cue identity, brightness, reaction, stereo mix and fade passed.");return 0;
}
