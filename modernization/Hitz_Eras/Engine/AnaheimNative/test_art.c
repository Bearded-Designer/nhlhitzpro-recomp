/* cc -std=c11 -O2 -Wall -Wextra -Werror test_art.c -lm -o test_art
   Run test_art for assertions or test_art --samples PREFIX for PPM previews.
   Outputs use exclusive creation. Use a fresh folder or prefix. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#undef NDEBUG
#include <assert.h>

typedef struct { uint32_t *original, *output; unsigned width,height; } AnaStrip;
enum { ANA_LIVE,ANA_PRESSURE,ANA_HOME,ANA_AWAY,ANA_POWER,ANA_INTRO,ANA_BREAK };
typedef struct {
    int cue, advantage;
    unsigned ms;
    float projection;
    unsigned color;
    float strength;
} AnaShow;
#include "art.h"

static void sample(const char *prefix, const char *name, int ice, int cue, int advantage, unsigned ms)
{
    unsigned x,y,w=ice?340u:512u,h=ice?800u:256u;
    char path[2048];
    int n=snprintf(path,sizeof path,"%s%s.ppm",prefix,name);
    FILE *f;
    uint32_t *data=(uint32_t *)malloc((size_t)w*h*2*sizeof *data);
    AnaStrip s;
    AnaShow show={cue,advantage,ms,1.f,0xff580eu,1.f};
    assert(data && n>0 && n<(int)sizeof path);
    s.original=data;
    s.output=data+(size_t)w*h;
    s.width=w;
    s.height=h;
    /* Match presentation.h at the brightest point of each sample cue. */
    if (cue==ANA_POWER) { show.color=advantage<0 ? 0x306fceu : 0xff1826u; show.strength=.65f; }
    if (cue==ANA_BREAK) { show.color=0xff4086u; show.strength=.8f; }
    if (cue==ANA_PRESSURE) { show.color=0xff9e33u; show.strength=.72f; }
    if (cue==ANA_INTRO) { show.color=0xff651cu; show.strength=.95f; }
    if (cue==ANA_AWAY) { show.color=0x4d9effu; show.strength=.31f; }
    /* Synthetic sheet, with red and blue markings underneath the projection. */
    for (y=0; y<h; ++y) for (x=0; x<w; ++x) {
        int a=abs((int)x-170),b=abs((int)y-400);
        int r=(a-88)*(a-88)+(b-276)*(b-276);
        uint32_t rgb=0xe0edf3u;
        if (b<2 || abs(b-356)<2 || abs(r-3600)<125 || r<18) rgb=0xc62d38u;
        if (abs(b-100)<2) rgb=0x304a9bu;
        s.original[y*w+x]=0xff000000u|(ice ? rgb : 0x192330u);
    }
    ana_art(&s,ice,&show,0);
    f=fopen(path,"wbx");
    if (!f) { perror(path); exit(1); }
    fprintf(f,"P6\n%u %u\n255\n",w,h);
    for (x=0; x<w*h; ++x) {
        uint32_t pixel=s.output[x];
        fputc((int)((pixel>>16)&255u),f);
        fputc((int)((pixel>>8)&255u),f);
        fputc((int)(pixel&255u),f);
    }
    assert(!ferror(f));
    assert(!fclose(f));
    free(data);
}

static void tests(void)
{
    enum { W=101,H=209,N=W*H };
    static uint32_t src[N],dst[N+2],cached[N],other[N];
    AnaStrip s={src,dst+1,W,H}, rotated={src,other,H,W};
    AnaShow show={ANA_LIVE,0,0,1.f,0xff580eu,1.f};
    int ice,c,i;
    dst[0]=dst[N+1]=0x12345678u;
    for (i=0;i<N;++i) src[i]=((uint32_t)i<<24)|0xdcecf7u;
    for (ice=0;ice<=1;++ice) for (c=ANA_LIVE;c<=ANA_BREAK;++c) {
        int unchanged=c==ANA_LIVE || (ice && (c==ANA_AWAY || c==ANA_PRESSURE || c==ANA_POWER));
        show.cue=c; show.ms=400;
        ana_art(&s,ice,&show,0);
        assert((memcmp(src,s.output,sizeof src)==0)==unchanged);
        for (i=0;i<N;++i) {
            assert(src[i]==(((uint32_t)i<<24)|0xdcecf7u));
            assert(!((src[i]^s.output[i])&0xff000000u));
            if (!(src[i]>>24)) assert(src[i]==s.output[i]);
        }
        assert(dst[0]==0x12345678u && dst[N+1]==dst[0]);
        ana_art(&s,ice,&show,1);
        memcpy(cached,s.output,sizeof src);
        show.ms=2700;
        ana_art(&s,ice,&show,1);
        assert(!memcmp(cached,s.output,sizeof src));
    }
    for(i=0;i<N;++i) src[i]=0xff8899aau;
    for(c=ANA_HOME;c<=ANA_BREAK;++c) {
        if(c==ANA_AWAY || c==ANA_POWER) continue;
        show.cue=c;show.ms=1500;
        ana_art(&s,1,&show,0);
        memcpy(cached,s.output,sizeof src);
        ana_art(&rotated,1,&show,0);
        for(i=0;i<N;++i) assert(other[(i%W)*H+i/W]==s.output[i]);
        show.ms=3000;
        ana_art(&s,1,&show,0);
        assert(memcmp(cached,s.output,sizeof src));
        if(c==ANA_HOME)assert(s.output[N/2]==src[N/2]);
    }
    show.projection=0.f;ana_art(&s,1,&show,0);
    assert(!memcmp(s.output,src,sizeof src));
    show.cue=ANA_POWER;show.advantage=1;
    ana_art(&s,0,&show,0);memcpy(cached,s.output,sizeof src);
    show.advantage=-1;ana_art(&s,0,&show,0);
    assert(memcmp(cached,s.output,sizeof src));
    show.strength=0.f;ana_art(&s,0,&show,0);
    assert(!memcmp(src,s.output,sizeof src));
    puts("Anaheim display and sheet tests passed.");
}

int main(int argc,char **argv)
{
    tests();
    if (argc==1) return 0;
    if (argc!=3 || strcmp(argv[1],"--samples"))return 2;
    sample(argv[2],"home",0,ANA_HOME,0,400);
    sample(argv[2],"away",0,ANA_AWAY,0,400);
    sample(argv[2],"intro",0,ANA_INTRO,0,400);
    sample(argv[2],"pressure",0,ANA_PRESSURE,0,400);
    sample(argv[2],"break",0,ANA_BREAK,0,400);
    sample(argv[2],"power",0,ANA_POWER,1,400);
    sample(argv[2],"kill",0,ANA_POWER,-1,400);
    sample(argv[2],"ice-intro",1,ANA_INTRO,0,400);
    sample(argv[2],"ice-warm",1,ANA_BREAK,0,400);
    sample(argv[2],"ice-cold",1,ANA_BREAK,0,3000);
    sample(argv[2],"ice-home",1,ANA_HOME,0,400);
    return 0;
}
