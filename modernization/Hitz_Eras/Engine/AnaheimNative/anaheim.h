/* Included after Eras' audio and presentation helpers in the D3D11 backend.
   Only ar_* and ana_*_press timestamps cross the audio/render thread boundary. */
#ifndef HITZ_ANAHEIM_H
#define HITZ_ANAHEIM_H

enum { ANA_OFF, ANA_SHOW, ANA_REDUCED };
static int ana_profile, ana_reports, ana_recording, ana_pending;
#include "anaheim_ribbon.h"

/* Optional web preset. Each of four or seven entries has six hex color digits,
   five decimal milliseconds and four decimal thousandths of wash. */
typedef struct { unsigned color, ms, wash; } AnaLight;
static AnaLight ana_lights[7];
static int ana_custom;

static void ana_load_lights(const char *text)
{
    int i, j, count;
    ana_custom = 0;
    if (!text || (strlen(text) != 60 && strlen(text) != 105)) return;
    count = (int)strlen(text)/15;
    for (i = 0; i < count; ++i, text += 15) {
        AnaLight *p = &ana_lights[i];
        for (j = 0; j < 15; ++j) {
            if (!strchr(j < 6 ? "0123456789abcdefABCDEF" : "0123456789", text[j])) return;
        }
        if (sscanf(text, "%6x%5u%4u", &p->color, &p->ms, &p->wash) != 3 ||
            p->ms < 1000 || p->ms > 60000 || p->wash > 1000) return;
    }
    ana_custom = count;
}

#include "anaheim_presentation.h"
#include "anaheim_art.h"

static void ana_start(int modern, const char *home, const char *profile, const char *report)
{
    ana_reset_director();
    ana_profile = ANA_OFF;
    if (modern && home && !strcmp(home, "ANA") && profile && ar_read(&ar_ready)) {
        if (!strcmp(profile, "show")) ana_profile = ANA_SHOW;
        if (!strcmp(profile, "reduced")) ana_profile = ANA_REDUCED;
    }
    ana_load_lights(ana_profile ? getenv("NHL_ERAS_ANA_CUES") : NULL);
    ana_reports = ana_profile && report && !strcmp(report, "1");
    ana_set_targets(ana_profile ? getenv("NHL_ERAS_RIBBON") : NULL,
                    ana_profile ? getenv("NHL_ERAS_RIBBON_2") : NULL);
    ana_set_art_targets(ana_profile ? getenv("NHL_ERAS_SCREEN") : NULL,
                        ana_profile ? getenv("NHL_ERAS_ICE") : NULL);
}

/* The first two float4s preserve the Test 06 path for every other team.
   Negative values pack an exact 24-bit RGB triplet into one float. */
static AnaShow ana_constants(float *v, DWORD now, int overlay)
{
    AnaShow s = {0};
    ar_constants(v, now);
    if (!ana_profile) return s;
    s = ana_stage(now);
    if (overlay || !ar_read(&ar_lights)) v[3] = 0.f;
    else if (s.cue != ANA_LIVE || s.demo) v[3] = 1.f;
    else if (s.returning > v[3]) v[3] = s.returning;
    if (!v[3]) return s;
    v[0] = s.cue == ANA_PRESSURE ? ana_sat(s.strength/.72f) : 0.f;
    v[1] = !s.demo && ana_director.ignored[3] != (DWORD)ar_read(&ana_away_press) ?
           ar_env(&ana_away_press,now,2300.f) : 0.f;
    v[2] = s.cue == ANA_AWAY ? ana_sat(s.strength/.31f) : 0.f;
    v[4] = ana_profile == ANA_REDUCED ? 0.f : (now % 6000u) * (6.28318531f / 6000.f);
    v[6] = s.cue == ANA_HOME ? s.strength : 0.f;
    v[7] = (float)ana_profile;
    if (ana_custom || s.cue >= ANA_POWER || s.cue == ANA_PRESSURE) {
        unsigned rgb = s.cue == ANA_AWAY ? ana_recipe(ANA_LIVE).color : s.color;
        if (ana_custom) {
            if (v[2] < .35f*v[1]) v[2] = .35f*v[1];
            v[1] = -(float)(ana_recipe(ANA_AWAY).color + 1u);
        }
        v[5] = -(float)(rgb+1u);
    }
    return s;
}

#include "anaheim_banner.h"

/* Optional one-frame draw census. The graphics thread owns all rows. Capture
   only pixel IDs and aggregate shape information, never vertices or pixels. */
#define ANA_LIMIT 4096
typedef struct {
    uint64_t id[5];  /* stage-0 fallback, then four register combiner inputs */
    uint64_t ribbon[4];
    unsigned count, width, height;
    int gpu, combiner, depth, blend, bounds;
    float left, top, right, bottom;
} AnaRow;
static AnaRow ana_rows[ANA_LIMIT];
static unsigned ana_count;

static void ana_request(void)
{
    if (ana_reports && !ana_recording) ana_pending = 1;
}

static void ana_draw(const uint64_t *ids, unsigned count, const Nv2aVertex *vertices,
                     unsigned width, unsigned height, int combiner, int depth, int blend,
                     uint64_t first, uint64_t second, uint64_t screen, uint64_t ice)
{
    unsigned i, n = ana_count++;
    AnaRow *row;
    if (n >= ANA_LIMIT) return;
    row = &ana_rows[n];
    memcpy(row->id, ids, sizeof row->id);
    row->ribbon[0] = first;
    row->ribbon[1] = second;
    row->ribbon[2] = screen;
    row->ribbon[3] = ice;
    row->count = count;
    row->width = width;
    row->height = height;
    row->gpu = vertices == NULL;
    row->combiner = combiner;
    row->depth = depth;
    row->blend = blend;
    row->bounds = 0;
    if (!vertices || !count) return;
    row->left = row->right = vertices[0].x;
    row->top = row->bottom = vertices[0].y;
    for (i = 0; i < count; ++i) {
        float x = vertices[i].x, y = vertices[i].y;
        if (!isfinite(x) || !isfinite(y)) return;
        if (x < row->left) row->left = x;
        if (x > row->right) row->right = x;
        if (y < row->top) row->top = y;
        if (y > row->bottom) row->bottom = y;
    }
    row->bounds = 1;
}

static void ana_save(unsigned frame, DWORD now)
{
    char path[128];
    unsigned i, j, limit = ana_count < ANA_LIMIT ? ana_count : ANA_LIMIT;
    FILE *f;
    snprintf(path, sizeof path, "data/anaheim_draws_%u_%u.csv", (unsigned)now, frame);
    f = fopen(path, "wx"); /* exclusive creation, never overwrite prior observations */
    if (!f) {
        fprintf(stderr, "[Anaheim] Could not create %s\n", path);
        return;
    }
    fputs("frame,attempts,draw,width,height,triangles,gpu,combiner,depth,blend,"
          "left,top,right,bottom,base_id,stage0,stage1,stage2,stage3,ribbon_id,ribbon_id_2,screen_id,ice_id\n", f);
    for (i = 0; i < limit; ++i) {
        const AnaRow *row = &ana_rows[i];
        fprintf(f, "%u,%u,%u,%u,%u,%u,%d,%d,%d,%d,", frame, ana_count, i,
                row->width, row->height, row->count / 3, row->gpu, row->combiner,
                row->depth, row->blend);
        if (row->bounds)
            fprintf(f, "%.1f,%.1f,%.1f,%.1f", row->left, row->top, row->right, row->bottom);
        else fputs(",,,", f);
        for (j = 0; j < 5; ++j) {
            fputc(',', f);
            if (row->id[j]) fprintf(f, "%016llX", (unsigned long long)row->id[j]);
        }
        for (j = 0; j < 4; ++j) {
            fputc(',', f);
            if (row->ribbon[j]) fprintf(f, "%016llX", (unsigned long long)row->ribbon[j]);
        }
        fputc('\n', f);
    }
    {
        int error = ferror(f);
        if (fclose(f) != 0 || error) fprintf(stderr, "[Anaheim] Incomplete %s\n", path);
        else fprintf(stderr, "[Anaheim] %s (%u of %u draws)\n", path, limit, ana_count);
    }
}

static void ana_flip(unsigned frame, DWORD now)
{
    /* Arm at the next boundary. No partial frame if F9 arrives mid-draw. */
    ana_trace(frame, now);
    if (ana_recording) ana_save(frame, now);
    ana_recording = ana_pending;
    ana_pending = 0;
    ana_count = 0;
}
#endif
