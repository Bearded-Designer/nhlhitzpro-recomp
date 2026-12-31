/* Dedicated Anaheim screen and ice art. Included after AnaStrip and AnaShow.
   Original procedural graphics only. All computations start from the immutable
   BGRA copy, so a fading or interrupted cue never leaves a painted trail. */
#ifndef HITZ_ANAHEIM_ART_H
#define HITZ_ANAHEIM_ART_H
#include <stdint.h>
#include <string.h>
#include <math.h>

/* RGB interpolation at 1/256 precision. No alpha arithmetic. */
static uint32_t ana_art_mix(uint32_t a, uint32_t b, unsigned weight)
{
    unsigned k = 256u-weight;
    uint32_t rb = ((a & 0xff00ffu)*k + (b & 0xff00ffu)*weight) >> 8;
    uint32_t g = ((a & 0x00ff00u)*k + (b & 0x00ff00u)*weight) >> 8;
    return (rb & 0xff00ffu) | (g & 0x00ff00u);
}

static unsigned ana_art_weight(float x)
{
    return !(x > 0.f) ? 0u : x >= 1.f ? 256u : (unsigned)(256.f*x+.5f);
}

/* Five-column lettering. Rows are ordered from the crown to the baseline. */
static const unsigned char ana_art_type[][7] = {
    {14,17,17,31,17,17,17}, {30,17,17,30,17,17,30}, {15,16,16,16,16,16,15},
    {30,17,17,17,17,17,30}, {31,16,16,30,16,16,31}, {31,16,16,30,16,16,16},
    {15,16,16,23,17,17,15}, {17,17,17,31,17,17,17}, {31,4,4,4,4,4,31},
    {7,2,2,2,2,18,12}, {17,18,20,24,20,18,17}, {16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17}, {17,25,25,21,19,19,17}, {14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16}, {14,17,17,17,21,18,13}, {30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30}, {31,4,4,4,4,4,4}, {17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4}, {17,17,17,21,21,21,10}, {17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4}, {31,1,2,4,8,16,31}, {4,4,4,4,4,0,4}
};

static int ana_art_ink(const char *word, unsigned columns, int col, unsigned row)
{
    unsigned i;
    char ch;
    if (col < 0 || (unsigned)col >= columns || row >= 7 || col%6 == 5) return 0;
    ch = word[col/6];
    if (ch == ' ') return 0;
    i = ch == '!' ? 26u : (unsigned)(ch-'A');
    return i < 27 && (ana_art_type[i][row] & (16u >> (col%6)));
}

static void ana_art_display(AnaStrip *s, const AnaShow *show, unsigned ms, unsigned level)
{
    const uint32_t dark = 0x09111cu, white = 0xfff7e8u;
    uint32_t hue = show->color & 0xffffffu;
    const char *title = "ANAHEIM", *label = "HONDA CENTER";
    unsigned w = s->width, h = s->height, x, y;
    unsigned title_cols, label_cols;
    int travel = (int)((ms % 2400u)*640u/2400u);
    int quiet = show->cue == ANA_AWAY;
    switch (show->cue) {
        case ANA_INTRO: label = "WELCOME TO"; break;
        case ANA_BREAK: title = "INTERMISSION"; break;
        case ANA_PRESSURE: title = "GET LOUD"; label = "ANAHEIM"; break;
        case ANA_HOME: title = "GOAL!"; label = "ANAHEIM"; break;
        case ANA_AWAY:
            title = "GOAL"; label = "VISITORS";
            hue = 0x718094u; travel = 0; break;
        case ANA_POWER:
            title = "POWER PLAY";
            label = show->advantage < 0 ? "VISITORS" :
                    show->advantage > 0 ? "ANAHEIM" : "HONDA CENTER";
            break;
        default: break;
    }
    title_cols = (unsigned)strlen(title)*6u-1u;
    label_cols = (unsigned)strlen(label)*6u-1u;
    for (y=0; y<h; ++y) {
        /* Use an internal 1024 by 512 design grid to keep the lettering
           readable at small dimensions and allow either square or wide maps. */
        int v = (int)((2*y+1)*256u/h);
        int large = v>=182 && v<399;
        int small = v>=69 && v<133;
        unsigned row = large ? (unsigned)(v-182)*7u/217u :
                       small ? (unsigned)(v-69)*7u/64u : 7u;
        const char *text = large ? title : label;
        unsigned cols = large ? title_cols : label_cols;
        int span = large ? (cols < 32u ? 626 : 800) : (int)cols*6;
        int inset = (1024-span)/2;
        int skew = large ? (290-v)/6 : 0;
        uint32_t band = quiet ? 0x283341u : ana_art_mix(hue,white,(unsigned)(512-v)/12u);
        uint32_t backdrop = ana_art_mix(dark,hue,quiet ? 12u : 32u);
        uint32_t text_color = large ? white : (quiet ? white : ana_art_mix(hue,white,74));
        for (x=0; x<w; ++x) {
            size_t i = (size_t)y*w+x;
            uint32_t src = s->original[i], paint;
            int u = (int)((2*x+1)*512u/w);
            int axis = u+(v-256)/4;
            int dist = axis<512 ? 512-axis : axis-512;
            int edge = v<256 ? v : 511-v;
            int stripe = (axis+v/3+travel+640)%160;
            int tx = u-inset-skew;
            if (!(src>>24)) { s->output[i]=src; continue; }
            paint = backdrop;
            if (edge<40 || dist>438) {
                paint = stripe<35 ? ana_art_mix(band,dark,80) : band;
                if (dist>448 && dist<462) paint = white;
                if (dist>468 && dist<488) paint = dark;
            } else if ((v>=151 && v<157) || (v>=433 && v<440)) {
                paint = band;
            }
            if ((small || large) && tx>=0 && tx<span) {
                int col = tx*(int)cols/span;
                if (ana_art_ink(text,cols,col,row)) paint=text_color;
                else if (large && ana_art_ink(text,cols,col-1,row)) paint=ana_art_mix(band,dark,108);
            }
            s->output[i]=(src&0xff000000u) | ana_art_mix(src,paint,level);
        }
    }
}

static int ana_art_abs(int n) { return n<0 ? -n : n; }

/* Coordinates are tenths of a foot. The four centers and 15 ft radii match
   regulation markings independently of the image's shape and dimensions.
   ANA-CLIP-02 7.10 s, ANA_08. The circular pools fade before normal play. */
static uint32_t ana_art_intro(int x, int z, int c, int sn, uint32_t hue)
{
    int dx=x-220, dz=z-690;
    int d=dx*dx+dz*dz, middle=x*x+z*z;
    int wave=dx*c+dz*sn;
    uint32_t light=0x392c45u;
    if (d<171*171) {
        int side=dz*c-dx*sn;
        light = wave>0 ? (side>0 ? 0xff9646u : 0x70eed6u)
                       : (side>0 ? 0xff5badU : 0x7767ffu);
        if ((d>145*145 && d<155*155) || (d>126*126 && d<132*132)) return 0xfff5dbu;
        if (d>103*103) return ana_art_mix(0x302941u,light,92);
        if (ana_art_abs(wave)<420 || ana_art_abs(side)<420) return 0xfff6d1u;
        return ana_art_mix(light,0xfff5e8u,68);
    }
    if (middle<160*160) return middle>141*141 ? hue : 0x884b32u;
    if (ana_art_abs(z+x/2-511-c/6)<20 || ana_art_abs(z-x/2-808-sn/6)<15)
        return ana_art_mix(hue,0xffe7c7u,115);
    return light;
}

/* ANA-CLIP-01 9.00-9.50 s and ANA_07 motivate a change in palette.
   The faceted mask and chevrons are our own art, with no captured pixels. */
static uint32_t ana_art_break(int x,int z,int front)
{
    int az=ana_art_abs(z), lane=az-x/2;
    int wipe=z+x/2-front;
    unsigned cold=wipe < -128 ? 0u : wipe > 128 ? 256u : (unsigned)(wipe+128);
    int shell = z < -315 ? 288+(z+315)*4/5 :
                z < -100 ? 288+(z+315)/10 :
                z < 410 ? 309-(z+100)*2/5 : 105-(z-410);
    uint32_t ink=0x111729u;
    if (az>510 || x>shell) {
        int line=ana_art_abs(lane-606)<12 || ana_art_abs(lane-823)<21 || x>391;
        int wing=ana_art_abs(lane-497)<69 || ana_art_abs(lane-721)<54;
        uint32_t warm=line ? 0xffad3bu : wing ? 0xb5212du : 0xed3331u;
        uint32_t cool=line ? 0xd5faffu : wing ? 0x2347acu : 0x3c78f4u;
        return ana_art_mix(warm,cool,cold);
    }
    if (az>494 || x>shell-13) return 0xfff4dcu;
    if (az>462 || x>shell-38) return ink;
    if (z < -159 && (x < (-z-38)/4 || (x>45 && ana_art_abs(z+x+152)<64)))
        return x*5 < -z-141 ? ink : 0xff6419u;
    if (x>28 && x<257 && z>-55-x/2 && z<54-x/4) {
        return (x>96 && x<209 && ana_art_abs(z+x/3+9)<21) ? 0xff5a0cu : ink;
    }
    if (z>10 && z<210 && ana_art_abs(x+z/2-232)<25) return ink;
    if (z>108 && z<234 && ana_art_abs(x-z/3-52)<28) return 0xff6311u;
    if (z>35 && z<144 && x<z/3) return ink;
    if (z>237 && z<436) {
        int u=x%73-36, v=(z-237)%73-36;
        if (u*u+v*v < 15*15) return ink;
    }
    return ana_art_mix(0xffefd4u,0xd9f6ffu,cold);
}

/* A home spotlight by the boards is illustrative, never a player tracker.
   ANA-01 at elapsed 06:06. Protect live, power-play and visitor ice. */
static void ana_art(AnaStrip *s, int ice, const AnaShow *show, int reduced)
{
    unsigned x,y,w,h,ms,weight;
    int c=0,sn=0,front=0,spot=0;
    size_t bytes;
    if (!s || !show || !s->original || !s->output || s->original==s->output) return;
    w=s->width; h=s->height;
    if (!w || !h || w>4096 || h>4096) return;
    bytes=(size_t)w*h*sizeof(uint32_t);
    ms = reduced ? 0u : show->ms;
    weight=ana_art_weight(show->strength);
    if (ice && (show->cue==ANA_INTRO || show->cue==ANA_BREAK))
        weight=(ana_art_weight(show->projection)*215u)>>8;
    if (reduced) weight=weight*3u/4u;
    if (!weight || show->cue==ANA_LIVE) { memcpy(s->output,s->original,bytes); return; }
    if (!ice) { ana_art_display(s,show,ms,weight); return; }
    if (show->cue==ANA_INTRO) {
        float phase=(float)(ms%6000u)*(6.28318531f/6000.f);
        c=(int)(256.f*cosf(phase));
        sn=(int)(256.f*sinf(phase));
    } else if (show->cue==ANA_BREAK) {
        int phase=(int)(ms%5000u);
        int travel=phase<2000 ? 0 : phase<2500 ? phase-2000 : phase<4500 ? 500 : 5000-phase;
        front=1350-2700*travel/500;
    } else if (show->cue==ANA_HOME) {
        spot=427+(int)(101.f*sinf((float)(ms%11000u)*(6.28318531f/11000.f)));
        memcpy(s->output,s->original,bytes);
    } else { memcpy(s->output,s->original,bytes); return; }

    /* Longer axis is the goal-to-goal axis, Y on a square sheet. Fixed-point
       center samples keep the scanline loop free of trig and divisions by w. */
    for (y=0; y<h; ++y) {
        int ry=w>h ? 425 : 1000, rx=w>h ? 1000 : 425;
        unsigned dv=(unsigned)ry*65536u/h;
        int v=(int)((y*dv+dv/2)>>15)-ry;
        unsigned du=(unsigned)rx*65536u/w, u=du/2;
        if (show->cue==ANA_HOME && (w>h ? ana_art_abs(v+310)>66 : ana_art_abs(v-spot)>106)) continue;
        for (x=0; x<w; ++x,u+=du) {
            size_t i=(size_t)y*w+x;
            uint32_t src=s->original[i], paint;
            int a=(int)(u>>15)-rx;
            int side=w>h ? v : a, z=w>h ? a : v;
            unsigned level=weight;
            if (!(src>>24)) { s->output[i]=src; continue; }
            if (show->cue==ANA_HOME) {
                int dx=side+310, dz=z-spot;
                int r=dx*dx*5+dz*dz*2;
                if (r>=21780) continue;
                level=(unsigned)(21780-r)*weight/21780u;
                paint=0xfff8e4u;
                /* Lift dark lines gently without bleaching the crease. */
                level=level*3u/4u;
            } else if (show->cue==ANA_INTRO) {
                paint=ana_art_intro(ana_art_abs(side),ana_art_abs(z),c,sn,show->color);
            } else {
                paint=ana_art_break(ana_art_abs(side),z,front);
            }
            s->output[i]=(src&0xff000000u)|ana_art_mix(src,paint,level);
        }
    }
}
#endif
