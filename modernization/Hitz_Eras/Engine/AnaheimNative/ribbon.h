/* One explicitly measured pixel ID. No addresses, guesses or global remaps.
   The renderer computes this ID over the original dimensions and BGRA image. */
#ifndef HITZ_ANAHEIM_RIBBON_H
#define HITZ_ANAHEIM_RIBBON_H

static uint64_t ana_target;

static uint64_t ana_parse_id(const char *text)
{
    uint64_t result = 0;
    unsigned i;
    if (!text || strlen(text) != 16) return 0;
    for (i = 0; i < 16; i++) {
        char c = text[i];
        unsigned nibble;
        if (c >= '0' && c <= '9') nibble = c - '0';
        else if (c >= 'A' && c <= 'F') nibble = 10 + c - 'A';
        else if (c >= 'a' && c <= 'f') nibble = 10 + c - 'a';
        else return 0;
        result = (result << 4) | nibble;
    }
    return result == UINT64_MAX ? 0 : result;
}

typedef struct {
    uint32_t *original, *output;
    unsigned width, height;
} AnaStrip;
static AnaStrip ana_strip;

/* Keep one immutable CPU copy before the optional replacement pack lookup.
   When a replacement is active, the binding path always takes precedence. */
static void ana_keep(uint64_t id, unsigned w, unsigned h, const uint32_t *src)
{
    size_t size;
    if (!ana_target || id != ana_target || ana_strip.original || !src) return;
    if (w < 64 || w > 2048 || h < 8 || h > 256 || w < 4*h) return;
    size = (size_t)w * h;
    ana_strip.original = (uint32_t *)malloc(2 * size * sizeof(uint32_t));
    if (!ana_strip.original) {
        ana_target = 0;
        return;
    }
    memcpy(ana_strip.original, src, size * sizeof(uint32_t));
    ana_strip.output = ana_strip.original + size;
    ana_strip.width = w;
    ana_strip.height = h;
}

static float ana_sat(float x)
{
    return x < 0.f ? 0.f : x > 1.f ? 1.f : x;
}

/* Preserve the strip's graphic and alpha under broad, wrapping LED bands.
   All trig is per column. The inner loop uses integer channel blends. */
static void ana_paint(AnaStrip *strip, const float v[8])
{
    unsigned x, y, w = strip->width, h = strip->height;
    uint32_t colors[2048];
    unsigned mix[2048];
    float gain = v[7] == ANA_REDUCED ? .55f : 1.f;
    float home = ana_sat(v[6] + .45f * v[0]);
    float away = ana_sat(v[2] + .45f * v[1]) * (1.f - home);
    float blue = ana_sat(away * 1.8f);
    for (x = 0; x < w; ++x) {
        float u = ((float)x + .5f) / (float)w;
        float crest = .5f + .5f * cosf(12.56637061f * u - v[4]);
        float shimmer = .5f + .5f * cosf(25.13274123f * u + v[4]);
        float gold = crest * crest * (.35f + .65f * home);
        float level = .16f + .26f * crest + .48f * home + .32f * away;
        unsigned r = (unsigned)(255.f - 205.f * blue);
        unsigned g = (unsigned)(88.f + 100.f * gold * (1.f - blue) + 59.f * blue);
        unsigned b = (unsigned)(14.f + 68.f * gold * (1.f - blue) + 241.f * blue);
        colors[x] = (r << 16) | (g << 8) | b;
        if (v[5] < 0.f) colors[x] = (unsigned)(-v[5]) - 1u;
        mix[x] = (unsigned)(256.f * ana_sat(v[3] * gain * level * (.83f + .17f * shimmer)));
    }
    for (y = 0; y < h; ++y) {
        /* Dim seams and a restrained two-row modulation for an LED surface. */
        unsigned row = (y == 0 || y == h-1) ? 112u : (y & 1u) ? 230u : 256u;
        for (x = 0; x < w; ++x) {
            unsigned i = y*w+x, a = (mix[x]*row) >> 8, inv = 256u-a;
            uint32_t src = strip->original[i], lit = colors[x];
            if (!(src >> 24)) {
                strip->output[i] = src;
                continue;
            }
            uint32_t rb = ((src & 0x00ff00ffu)*inv + (lit & 0x00ff00ffu)*a) >> 8;
            uint32_t g = ((src & 0xff00u)*inv + (lit & 0xff00u)*a) >> 8;
            strip->output[i] = (src & 0xff000000u) | (rb & 0x00ff00ffu) | (g & 0xff00u);
        }
    }
}
#endif
