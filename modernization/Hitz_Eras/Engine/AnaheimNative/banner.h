/* Optional on-air cue graphic. It uses the same lettering as the mapped
   center screen, with no extra draw or game assets. Match HLSL cbuffer C. */
#ifndef HITZ_ANA_BANNER_H
#define HITZ_ANA_BANNER_H
typedef struct {
    float src[4], lighting[8], scene[4];
    uint32_t pixels[7][4];
} AnaFrame;
typedef char AnaFrameSizeCheck[sizeof(AnaFrame)==176 ? 1 : -1];

static void ana_frame(AnaFrame *frame, DWORD now, int overlay)
{
    AnaShow s;
    const char *text;
    unsigned x, y, width, offset;
    memset(frame, 0, sizeof *frame);
    s = ana_constants(frame->lighting, now, overlay);
    if (!ana_profile || !frame->lighting[3]) return;
    frame->scene[0] = (float)s.cue;
    frame->scene[1] = s.strength;
    frame->scene[2] = s.projection;
    if (!ana_director.banner || (!s.cue && !s.demo)) return;
    /* 104 logical columns, maximum 17 characters. Keep the compact overlay
       out of sustained play. Show the advantage again after a shorty. */
    if (!s.demo && s.cue == ANA_POWER && s.ms > 4400u &&
        !(s.advantage < 0 && (DWORD)ar_read(&ar_home) &&
          now-(DWORD)ar_read(&ar_home) < ana_recipe(ANA_HOME).ms+3000u) &&
        !(s.advantage > 0 && (DWORD)ar_read(&ar_away) &&
          now-(DWORD)ar_read(&ar_away) < ana_recipe(ANA_AWAY).ms+3000u)) return;
    text = ana_names[s.cue];
    if (s.cue == ANA_HOME) text = s.advantage < 0 ? "SHORT HANDED GOAL" : "ANAHEIM GOAL!";
    if (s.cue == ANA_AWAY) text = "VISITOR GOAL";
    if (s.cue == ANA_POWER) text = s.advantage > 0 ? "ANA POWER PLAY" : "VISITOR POWER PLAY";
    if (s.cue == ANA_PRESSURE) text = "GET LOUD";
    if (!s.cue) text = "LIVE PLAY";
    width = (unsigned)strlen(text)*6u-1;
    if (width > 112u) return;
    offset = (112u-width)/2u;
    for (y=0; y<7; ++y) for (x=0; x<width; ++x)
        if (ana_art_ink(text,width,(int)x,y))
            frame->pixels[y][(x+offset)>>5] |= 1u << ((x+offset)&31);
    frame->scene[3] = s.demo ? 1.f : ana_ease(s.ms/110.f);
}

/* Diagnostics are opt-in and local. File IO runs on the rendering thread
   only at a changed state or at a one-second heartbeat, never in the mixer.
   Draw selections cannot prove visibility on the final image. */
static unsigned ana_seen_views;
static void ana_trace(unsigned frame, DWORD now)
{
    static FILE *log;
    static DWORD origin, last;
    static unsigned rows, last_frame;
    static int opened, previous = -1;
    AnaShow s = ana_stage(now);
    int lights = !!ar_read(&ar_lights), force = !!ar_read(&ar_force);
    int signal = s.cue + 8*(s.advantage+1) + 32*s.demo + 64*lights + 128*force + 256*ana_director.banner;
    if (!opened) {
        char name[96];
        opened = 1;
        origin = last = now;
        last_frame = frame;
        snprintf(name, sizeof name, "data/anaheim_cues_%u.csv", (unsigned)now);
        log = fopen(name,"wx");
        if (log) {
            fputs("elapsed_ms,frame,cue,advantage,demo,lights,forced,banner,selected_views,interval_ms,frames\n", log);
            fprintf(stderr,"[Anaheim] Diagnostics in %s\n",name);
        } else fprintf(stderr,"[Anaheim] Could not create cue log. Lighting stays enabled.\n");
    }
    if (!log || (previous == signal && now-last < 1000u)) return;
    fprintf(log,"%u,%u,%s,%d,%d,%d,%d,%d,%u,%u,%u\n",(unsigned)(now-origin),frame,
            ana_names[s.cue],s.advantage,s.demo,lights,force,ana_director.banner,ana_seen_views,
            (unsigned)(now-last),frame-last_frame);
    ana_seen_views = 0;
    previous = signal;
    last = now;
    last_frame = frame;
    if (fflush(log) || ++rows == 7200) {
        fclose(log);
        log = NULL;
    }
}
#endif
