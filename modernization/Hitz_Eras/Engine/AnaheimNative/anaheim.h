/* Included after Eras' audio and presentation helpers in the D3D11 backend.
   Only ar_* and ana_*_press timestamps cross the audio/render thread boundary. */
#ifndef HITZ_ANAHEIM_H
#define HITZ_ANAHEIM_H

enum { ANA_OFF, ANA_SHOW, ANA_REDUCED };
static int ana_profile, ana_reports, ana_recording, ana_pending;
#include "anaheim_ribbon.h"

/* Optional web preset. Each of four entries has six hex color digits,
   five decimal milliseconds and four decimal thousandths of wash. */
typedef struct { unsigned color, ms, wash; } AnaLight;
static AnaLight ana_lights[4];
static int ana_custom;

static void ana_load_lights(const char *text)
{
    int i, j;
    ana_custom = 0;
    if (!text || strlen(text) != 60) return;
    for (i = 0; i < 4; ++i, text += 15) {
        AnaLight *p = &ana_lights[i];
        for (j = 0; j < 15; ++j) {
            if (!strchr(j < 6 ? "0123456789abcdefABCDEF" : "0123456789", text[j])) return;
        }
        if (sscanf(text, "%6x%5u%4u", &p->color, &p->ms, &p->wash) != 3 ||
            p->ms < 1000 || p->ms > 60000 || p->wash > 1000) return;
    }
    ana_custom = 1;
}

/* Use the strongest recent event to blend from the live tint. The negative
   integer in pulse.y carries 24 exact color bits within a float. */
static void ana_profile_constants(float *v, DWORD now)
{
    int shift;
    unsigned rgb = 0;
    const AnaLight *p = ana_lights;
    float gain = p[1].wash / 720.f;
    v[0] = ana_sat(ar_env(&ana_home_press, now, (float)p[1].ms) * gain);
    v[1] = ana_sat(ar_env(&ana_away_press, now, (float)p[1].ms) * gain);
    v[6] = ar_env(&ar_home, now, (float)p[2].ms) * (p[2].wash / 1000.f);
    v[2] = ana_sat(ar_env(&ar_away, now, (float)p[3].ms) * (p[3].wash / 450.f));
    {
        float peak = v[0];
        int choice = 1;
        if (v[1] > peak) { peak = v[1]; choice = 3; }
        if (v[2] > peak) { peak = v[2]; choice = 3; }
        if (v[6] > peak) { peak = v[6]; choice = 2; }
        for (shift = 0; shift <= 16; shift += 8) {
            float base = (float)((p[0].color >> shift) & 255u);
            float color = (float)((p[choice].color >> shift) & 255u);
            rgb |= (unsigned)(base + (color - base)*ana_sat(peak*3.f) + .5f) << shift;
        }
    }
    v[5] = -(float)(rgb+1u);
}

static void ana_start(int modern, const char *home, const char *profile, const char *report)
{
    ana_profile = ANA_OFF;
    if (modern && home && !strcmp(home, "ANA") && profile && ar_read(&ar_ready)) {
        if (!strcmp(profile, "show")) ana_profile = ANA_SHOW;
        if (!strcmp(profile, "reduced")) ana_profile = ANA_REDUCED;
    }
    ana_load_lights(ana_profile ? getenv("NHL_ERAS_ANA_CUES") : NULL);
    ana_reports = ana_profile && report && !strcmp(report, "1");
    ana_target = ana_profile ? ana_parse_id(getenv("NHL_ERAS_RIBBON")) : 0;
}

/* Reuse the existing 48-byte buffer. pulse.w == 0 selects the original Eras
   shader. Anaheim uses club.xyz for the three additional cue envelopes. */
static void ana_constants(float *v, DWORD now, int overlay)
{
    ar_constants(v, now);
    if (!ana_profile) return;
    if (overlay) v[3] = 0.f;
    if (!v[3]) return;
    v[0] = ar_env(&ana_home_press, now, 2300.f);
    v[1] = ar_env(&ana_away_press, now, 2300.f);
    v[2] = ar_env(&ar_away, now, 5100.f);
    /* One turn every six seconds. Avoid long-session precision loss. */
    v[4] = ana_profile == ANA_REDUCED ? 0.f : (now % 6000u) * (6.28318531f / 6000.f);
    v[7] = (float)ana_profile;
    if (ana_custom) ana_profile_constants(v, now);
}

/* Optional one-frame draw census. The graphics thread owns all rows. Capture
   only pixel IDs and aggregate shape information, never vertices or pixels. */
#define ANA_LIMIT 4096
typedef struct {
    uint64_t id[5];  /* stage-0 fallback, then four register combiner inputs */
    uint64_t ribbon;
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
                     uint64_t ribbon)
{
    unsigned i, n = ana_count++;
    AnaRow *row;
    if (n >= ANA_LIMIT) return;
    row = &ana_rows[n];
    memcpy(row->id, ids, sizeof row->id);
    row->ribbon = ribbon;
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
          "left,top,right,bottom,base_id,stage0,stage1,stage2,stage3,ribbon_id\n", f);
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
        fputc(',', f);
        if (row->ribbon) fprintf(f, "%016llX", (unsigned long long)row->ribbon);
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
    if (ana_recording) ana_save(frame, now);
    ana_recording = ana_pending;
    ana_pending = 0;
    ana_count = 0;
}
#endif
