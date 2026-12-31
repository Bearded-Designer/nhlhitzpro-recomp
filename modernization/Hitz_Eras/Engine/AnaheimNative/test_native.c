/* Linux unit harness for the patched Test 06 helpers. No game data or device. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef int32_t LONG;
typedef uint32_t DWORD;
typedef struct { float x, y; } Nv2aVertex;
static DWORD tick = 100;
static DWORD GetTickCount(void) { return tick; }
static LONG InterlockedExchange(volatile LONG *p, LONG v)
{
    LONG old = *p;
    *p = v;
    return old;
}
static LONG InterlockedCompareExchange(volatile LONG *p, LONG v, LONG cmp)
{
    LONG old = *p;
    if (old == cmp) *p = v;
    return old;
}
#include "hitz_eras.h"
#include "eras_arena.h"
#include "anaheim.h"
#include "test_ribbon.inc"

static void select_home(const char *request, const char *mode, const char *reports)
{
    HitzEras e;
    int home;
    eras_init(&e, request);
    assert(e.active);
    home = e.initial[1];
    ana_start(home >= ERAS_CLASSIC, eras_code[home], mode, reports);
}

static void check_report(void)
{
    static const Nv2aVertex triangle[] = {{9, -3}, {4, 7}, {35, 8}};
    static const uint64_t ids[] = { 0x1234ULL, 0, 0xABCDEF1234567890ULL, 0x0102030405060708ULL, 0 };
    int i;
    ana_request();
    assert(!ana_recording);
    ana_flip(10, 0);
    assert(ana_recording);
    ana_draw(ids, 3, triangle, 640, 480, 1, 1, 0, ids[2], ids[3], ids[0], 0);
    for (i = 0; i < ANA_LIMIT; i++) ana_draw(ids, 6, NULL, 640, 480, 1, 0, 1, 0, 0, 0, 0);
    ana_flip(11, 100);
    assert(!ana_recording && !ana_count);
    /* Simulate an identical filename. The first CSV must survive. */
    ana_request();
    ana_flip(10, 0);
    ana_flip(11, 100);
}

static void test_shows(void)
{
    static const struct { unsigned at; int cue, advantage; } demo[] = {
        {0, ANA_INTRO, 0}, {5000, ANA_LIVE, 0}, {6500, ANA_PRESSURE, 0},
        {8500, ANA_POWER, -1}, {11500, ANA_HOME, -1}, {16500, ANA_POWER, -1},
        {19000, ANA_AWAY, 0}, {22500, ANA_LIVE, 0}
    };
    AnaFrame frame;
    AnaShow s;
    unsigned i;
    tick += 160000;
    ar_force = 0;
    assert(!ar_live(tick));
    ana_director.banner = 0;
    assert(ana_control(7,tick));
    for (i=0; i<sizeof demo/sizeof demo[0]; ++i) {
        s = ana_stage(tick+demo[i].at);
        assert(s.demo && s.cue == demo[i].cue && s.advantage == demo[i].advantage);
        ana_frame(&frame,tick+demo[i].at,0);
        assert(frame.lighting[3]==1 && !frame.scene[3]);
        if (s.cue != ANA_INTRO) assert(!s.projection);
    }
    assert(!ana_stage(tick+24000).demo);
    tick += 25000;
    assert(ana_control(1,tick) && ana_control(8,tick));
    ana_frame(&frame,tick+300,0);
    assert(frame.scene[0]==ANA_INTRO && frame.scene[2]==1 && frame.scene[3]==1);
    assert(frame.pixels[0][1] || frame.pixels[0][2]);
    ana_frame(&frame,tick+300,1);
    assert(frame.lighting[3]==0 && !frame.scene[3]);
    s = ana_stage(tick+5570);
    assert(!s.projection && s.band<.2f);
    assert(ana_stage(tick+5999).band>.99f);
    assert(ana_stage(tick+6000).cue==ANA_LIVE);
    assert(ana_stage(tick+6100).returning==1.f && !ana_stage(tick+7500).returning);
    tick += 8000;
    assert(ana_control(3,tick));
    assert(ana_stage(tick+300).advantage==-1);
    ar_event(5,tick+400);
    s = ana_stage(tick+1100);
    assert(s.cue==ANA_HOME && s.advantage==-1);
    assert(ana_stage(tick+8500).cue==ANA_POWER);
    ar_event(4,tick+9000);
    s = ana_stage(tick+9300);
    assert(s.cue==ANA_AWAY && !s.advantage);
    assert(ana_stage(tick+14500).cue==ANA_LIVE);
    tick += 18000;
    ana_control(2,tick);
    ar_event(4,tick+200);
    assert(ana_stage(tick+600).advantage==1);
    assert(ana_stage(tick+5500).cue==ANA_POWER);
    ar_event(5,tick+6000);
    assert(ana_stage(tick+6100).advantage==0);
    tick += 8000;
    ana_control(0,tick);
    s = ana_stage(tick+300);
    assert(s.cue==ANA_LIVE && !s.advantage && !s.projection);
    ana_control(4,tick);
    assert(ana_stage(tick+500).cue==ANA_BREAK);
    ana_control(5,tick+510);
    assert(ana_stage(tick+520).cue==ANA_PRESSURE);
    ana_control(6,tick+560);
    assert(ana_stage(tick+590).cue==ANA_AWAY);
    ana_control(2,0xfffffff0u);
    assert(ana_stage(0x50).advantage==1 && ana_stage(120000).advantage==0);
    tick += 20000;
    ana_control(0,tick);
    assert(!ana_control(9,tick));
    ana_load_lights("ff580e040000240" "ff9e33023000720" "1d6Ca8045000600" "4d9eff051000450"
                    "ff1826050000650" "ff651c030000950" "ff4086060000800");
    assert(ana_custom==7 && ana_recipe(ANA_INTRO).ms==3000);
    ana_load_lights(NULL);
}

int main(void)
{
    int kind;
    float v[8], baseline[8];
    unsigned char header[128] = {'R', 'I', 'F', 'F'};
    ar_start();
    select_home("v1,0,30,0", "show", "1");
    if (!strcmp(getenv("NHL_ERAS_FX"), "off")) {
        assert(!ar_ready && !ana_profile && !ana_reports && !ana_mapped());
        ana_request();
        assert(!ana_pending);
        return 0;
    }
    assert(ar_ready && ar_count == 5 && ana_profile == ANA_SHOW);
    assert(!ar_live(tick));
    if (!strcmp(getenv("NHL_ERAS_FX"), "crowd")) {
        ar_event(5, tick);
        ana_constants(v, tick + 350, 0);
        assert(!v[3] && !v[7] && ar_sound);
        return 0;
    }
    assert(ar_lights && !ar_sound);
    for (kind = 1; kind <= 5; ++kind) {
        tick += 41000;
        header[4] = (unsigned char)kind;
        eras_audio_read(128 * kind, header, 127);
        eras_audio_read(129 * kind, header, 128);
        header[12]++;
        eras_audio_read(128 * kind, header, 128);
        header[12]--;
        assert(!ar_live(tick));
        eras_audio_read(128 * kind, header, 128);
        ana_constants(v, tick + 350, 0);
        assert(v[3] == 1 && v[7] == ANA_SHOW);
        assert((v[0] > .8f) == (kind == 3));
        assert((v[1] > .8f) == (kind == 2));
        assert((v[2] > .9f) == (kind == 4));
        assert((v[6] > .9f) == (kind == 5));
    }
    ar_event(5, tick + 6000); /* Same call as F8, still cooling down. */
    assert((DWORD)ar_home == tick);
    tick += 6001;
    ar_event(5, tick);
    assert((DWORD)ar_home == tick);
    ana_constants(v, tick + 350, 1);
    assert(!v[3]);
    ar_lights = 0;
    ana_constants(v, tick + 350, 0);
    assert(!v[3]);
    ar_lights = 1;
    ana_constants(v, tick + 350, 0);
    assert(v[6] == 1.f);
    ana_constants(v, tick + 6075, 0);
    assert(v[6] == 1.f);
    ana_constants(v, tick + 7100, 0);
    assert(v[6] > .48f && v[6] < .51f);
    ana_constants(v, tick + 8100, 0);
    assert(!v[6] && v[3] == 1);
    ana_constants(v, tick + 33500, 0);
    assert(v[3] == .5f);
    ana_constants(v, tick + 35000, 0);
    assert(!v[3]);
    ar_force = 1;
    select_home("v1,52,30,1", "reduced", "0");
    ana_constants(v, tick + 50000, 0);
    assert(v[7] == ANA_REDUCED && !v[4] && v[3] == 1 && !ana_reports);
    select_home("v1,30,0,0", "show", "1");
    assert(!ana_profile && !ana_reports && !ana_mapped());
    ar_constants(baseline, tick);
    ana_constants(v, tick, 0);
    assert(!memcmp(v, baseline, sizeof v));
    select_home("v1,52,59,1", "show", "1");
    assert(!ana_profile && !ana_reports && !ana_mapped());
    select_home("v1,0,30,0", NULL, "1");
    assert(!ana_profile && !ana_reports && !ana_mapped());
    select_home("v1,0,30,0", "show", "1");
    assert(ana_reports);
    ana_load_lights("bad");
    assert(!ana_custom);
    ana_load_lights("ff580e040000240" "ff9e33023000720" "1d6Ca8045000600" "4d9eff051000450");
    assert(ana_custom);
    tick += 70000;
    ar_event(5, tick);
    ana_constants(v, tick + 350, 0);
    assert(v[5] == -(float)(0x1d6ca8 + 1) && v[6] > .59f && v[6] < .61f);
    ana_constants(v, tick + 4500, 0);
    assert(!v[6] && v[5] == -(float)(0xff580e + 1));
    /* A newly read visiting PA call clears stale home lighting immediately.
       Both imported tints are available, but only the live one goes to ribbons. */
    tick += 9000;
    ar_event(5, tick);
    ar_event(4, tick + 1000);
    ana_constants(v, tick + 1350, 0);
    assert(!v[6] && v[2] > .9f);
    assert(v[5] == -(float)(0xff580e + 1) && v[1] == -(float)(0x4d9eff + 1));
    ana_load_lights(NULL);
    test_shows();
    check_report();
    test_ribbon();
    test_mapped_screens();
    return 0;
}
