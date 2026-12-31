/* Presentation clock only. No simulation, score, possession or penalty writes.
   The renderer thread handles controls and sampling. The mixer only supplies
   interlocked timestamps. All intervals use unsigned time differences. */
#ifndef HITZ_ANA_PRESENTATION_H
#define HITZ_ANA_PRESENTATION_H
enum { ANA_LIVE, ANA_PRESSURE, ANA_HOME, ANA_AWAY, ANA_POWER, ANA_INTRO, ANA_BREAK };
typedef struct {
    int cue, advantage, demo;
    unsigned ms, color;
    float projection, strength, band, returning;
} AnaShow;
typedef struct {
    int control, advantage, banner;
    DWORD start, ignored[4];
} AnaDirector;
static AnaDirector ana_director;
static const char *const ana_names[] = {"LIVE", "PRESSURE", "HOME GOAL", "AWAY GOAL",
                                        "POWER PLAY", "TEAM INTRO", "INTERMISSION"};

static float ana_ease(float t)
{
    t = ana_sat(t);
    return t*t*(3.f-2.f*t);
}

static AnaLight ana_recipe(int cue)
{
    static const AnaLight defaults[] = {
        {0xff681c,4000,240}, {0xff9e33,2300,720}, {0xff580e,8100,1000},
        {0x4d9eff,5100,310}, {0xff1826,5000,650}, {0xff651c,6000,950}, {0xff4086,6000,800}
    };
    return cue < ana_custom ? ana_lights[cue] : defaults[cue];
}

static void ana_reset_director(void)
{
    const char *banner = getenv("NHL_ERAS_BROADCAST");
    memset(&ana_director, 0, sizeof ana_director);
    ana_director.banner = banner && !strcmp(banner, "1");
}

static int ana_control(unsigned key, DWORD now)
{
    AnaDirector *d = &ana_director;
    if (!ana_profile || key > 8) return 0;
    if (key == 8) {
        d->banner = !d->banner;
        return 1;
    }
    d->control = key;
    d->start = now;
    d->advantage = key == 2 ? 1 : key == 3 ? -1 : 0;
    /* Ignore previous presentation stamps without modifying the game's audio.
       Explicit pressure and visitor tests do not touch the real PA cooldown. */
    d->ignored[0] = (DWORD)ar_read(&ar_home);
    d->ignored[1] = (DWORD)ar_read(&ar_away);
    d->ignored[2] = (DWORD)ar_read(&ana_home_press);
    d->ignored[3] = (DWORD)ar_read(&ana_away_press);
    fprintf(stderr, "[Anaheim] Ctrl+%u at %u ms\n", key, (unsigned)now);
    return 1;
}

/* Fixed-length manual demonstration. The second power-play segment models
   the TOR advantage after the ANA shorthanded goal in ANA-01. The timing is
   condensed for testing. No score, clock or skater data is fabricated. */
static int ana_demo(AnaShow *s, DWORD elapsed)
{
    static const struct { int cue, advantage; unsigned ms; } reel[] = {
        {ANA_INTRO,0,5000}, {ANA_LIVE,0,1500}, {ANA_PRESSURE,0,2000},
        {ANA_POWER,-1,3000}, {ANA_HOME,-1,5000}, {ANA_POWER,-1,2500},
        {ANA_AWAY,0,3500}, {ANA_LIVE,0,1500}
    };
    unsigned i;
    for (i=0; i<sizeof reel/sizeof reel[0]; ++i) {
        if (elapsed < reel[i].ms) {
            s->cue = reel[i].cue;
            s->advantage = reel[i].advantage;
            s->ms = elapsed;
            s->demo = 1;
            return (int)reel[i].ms;
        }
        elapsed -= reel[i].ms;
    }
    return 0;
}

static AnaShow ana_stage(DWORD now)
{
    AnaShow s = {0};
    AnaDirector *d = &ana_director;
    DWORD elapsed = now - d->start;
    DWORD home = (DWORD)ar_read(&ar_home), away = (DWORD)ar_read(&ar_away);
    DWORD press = (DWORD)ar_read(&ana_home_press);
    unsigned duration = 0;
    AnaLight recipe;
    s.band = 1.f;
    if (d->control == 7) {
        duration = (unsigned)ana_demo(&s, elapsed);
        if (!duration) ana_control(0, now);
    }
    if (!duration) {
        int goal;
        if (home == d->ignored[0]) home = 0;
        if (away == d->ignored[1]) away = 0;
        if (press == d->ignored[2]) press = 0;
        /* An advantage is explicitly selected, never inferred from a name call.
           Expire it after two real minutes or an advantaged-side goal cue. */
        if (elapsed >= 120000u || (d->advantage == 1 && home) ||
            (d->advantage == -1 && away)) d->advantage = 0;
        s.advantage = d->advantage;
        goal = home && (!away || now-home < now-away) ? ANA_HOME : ANA_AWAY;
        if ((home || away) && now-(goal == ANA_HOME ? home : away) < ana_recipe(goal).ms) {
            if (d->control != 2 && d->control != 3) d->control = 0;
            s.cue = goal;
            s.ms = now-(goal == ANA_HOME ? home : away);
        } else if (d->control == 1 || d->control == 4 || d->control == 5 || d->control == 6) {
            int cue = d->control == 1 ? ANA_INTRO : d->control == 4 ? ANA_BREAK :
                      d->control == 5 ? ANA_PRESSURE : ANA_AWAY;
            if (elapsed < ana_recipe(cue).ms) {
                s.cue = cue;
                s.ms = elapsed;
            }
        }
        if (!s.cue && s.advantage) {
            s.cue = ANA_POWER;
            s.ms = elapsed;
        } else if (!s.cue && press && now-press < ana_recipe(ANA_PRESSURE).ms) {
            s.cue = ANA_PRESSURE;
            s.ms = now-press;
        }
        duration = ana_recipe(s.cue).ms;
    }
    /* The first live segment of the reel and a manual intro both hold
       the returning orange strips briefly, then dissolve to the stock art. */
    if (!s.cue && ((s.demo && elapsed < 6500u) || (!s.demo && d->control == 1))) {
        DWORD since = s.demo ? s.ms : elapsed - ana_recipe(ANA_INTRO).ms;
        if (since < 1500u) s.returning = ana_ease((1500u-since)/670.f);
    }
    recipe = ana_recipe(s.cue);
    s.color = recipe.color;
    s.strength = recipe.wash * .001f;
    if (s.cue == ANA_POWER) {
        if (s.advantage < 0) s.color = 0x306fce;
    } else if (s.cue == ANA_HOME) {
        float ramp = duration < 1750 ? .20f*duration : 350.f;
        s.strength *= ana_ease(s.ms/ramp) * ana_ease((duration-s.ms)/(.25f*duration));
    } else if (s.cue == ANA_BREAK || s.cue == ANA_INTRO) {
        /* ANA-CLIP-02, 7.10–8.60s. The ice clears first, followed by
           both orange strips. A manual cancel immediately disengages art. */
        float left = (float)(duration - s.ms);
        s.projection = ana_ease(s.ms/220.f)*ana_ease((left-430.f)/350.f);
        s.band = .14f + .86f*(ana_ease((left-480.f)/230.f)+ana_ease((440.f-left)/380.f));
        s.strength *= ana_ease(left/450.f);
    } else if (s.cue != ANA_LIVE) {
        s.strength *= ana_ease((duration-s.ms)/(.25f*duration));
    }
    return s;
}
#endif
