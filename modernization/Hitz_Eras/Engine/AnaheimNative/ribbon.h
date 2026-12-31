/* Two ribbons, one screen and one full sheet, each opt-in. No addresses, guesses or global remaps.
   The renderer computes this ID over the original dimensions and BGRA image. */
#ifndef HITZ_ANAHEIM_RIBBON_H
#define HITZ_ANAHEIM_RIBBON_H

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
    uint64_t id;
    uint32_t *original, *output;
    unsigned width, height;
} AnaStrip;
static AnaStrip ana_strips[4];

static void ana_set_targets(const char *first, const char *second)
{
    ana_strips[0].id = ana_parse_id(first);
    ana_strips[1].id = ana_parse_id(second);
    if (ana_strips[1].id == ana_strips[0].id) ana_strips[1].id = 0;
}

static void ana_set_art_targets(const char *screen, const char *ice)
{
    int i, j;
    ana_strips[2].id = ana_parse_id(screen);
    ana_strips[3].id = ana_parse_id(ice);
    for (i = 2; i < 4; ++i) for (j = 0; j < i; ++j)
        if (ana_strips[i].id == ana_strips[j].id) ana_strips[i].id = 0;
}

static int ana_mapped(void)
{
    return ana_strips[0].id || ana_strips[1].id || ana_strips[2].id || ana_strips[3].id;
}

static int ana_slot(uint64_t id)
{
    int i;
    if (id) for (i = 0; i < 4; ++i) if (ana_strips[i].id == id) return i;
    return -1;
}

/* Keep immutable CPU copies before the optional replacement pack lookup.
   When a replacement is active, the binding path always takes precedence. */
static void ana_keep(uint64_t id, unsigned w, unsigned h, const uint32_t *src)
{
    size_t size;
    int index = ana_slot(id);
    AnaStrip *strip;
    if (index < 0 || !src) return;
    strip = &ana_strips[index];
    if (strip->original) return;
    if (w < 64 || w > 2048 || h < 8 || h > 2048) return;
    if (index < 2 ? (h > 256 || w < 4*h) : (h < 64 || w > 3*h || h > 3*w)) return;
    size = (size_t)w * h;
    strip->original = (uint32_t *)malloc(2 * size * sizeof(uint32_t));
    if (!strip->original) {
        strip->id = 0;
        return;
    }
    memcpy(strip->original, src, size * sizeof(uint32_t));
    strip->output = strip->original + size;
    strip->width = w;
    strip->height = h;
}

static float ana_sat(float x)
{
    return x < 0.f ? 0.f : x > 1.f ? 1.f : x;
}

/* ANA-01 at 06:04 shows two solid orange bands on different levels.
   Each measured strip fills independently. Leave the original alpha and
   any transparent pixels intact. Visitor events do not control this pass. */
static void ana_paint(AnaStrip *strip, const float v[8])
{
    unsigned x, y, w = strip->width, h = strip->height;
    unsigned mix[2048];
    float gain = v[7] == ANA_REDUCED ? .55f : 1.f;
    float home = v[6];
    uint32_t lit = v[5] < 0.f ? (unsigned)(-v[5]) - 1u : 0xff580eu;
    /* Dim the solid color for reduced motion without adding a pattern. */
    if (v[7] == ANA_REDUCED && home > 0.f) {
        unsigned factor = (unsigned)(256.f - 64.f * home);
        lit = ((((lit & 0xff00ffu) * factor) >> 8) & 0xff00ffu) |
              ((((lit & 0x00ff00u) * factor) >> 8) & 0x00ff00u);
    }
    for (x = 0; x < w; ++x) {
        float u = ((float)x + .5f) / (float)w;
        float crest = .5f + .5f * cosf(12.56637061f * u - v[4]);
        float level = (.12f + .16f * crest + .24f * v[0]) * gain;
        mix[x] = (unsigned)(256.f * ana_sat(v[3] * (level * (1.f - home) + home)));
    }
    for (y = 0; y < h; ++y) {
        for (x = 0; x < w; ++x) {
            unsigned i = y*w+x, a = mix[x], inv = 256u-a;
            uint32_t src = strip->original[i];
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
