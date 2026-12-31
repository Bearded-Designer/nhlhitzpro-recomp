/* Same lifetime as the renderer's texture cache. An optional resource per
   measured surface, created on demand with the guest texture's dimensions. */
typedef struct {
    ID3D11Texture2D *tex;
    ID3D11ShaderResourceView *srv;
    DWORD uploaded;
    int solid, cue, advantage;
} AnaBinding;
static AnaBinding ana_bindings[4];

static void ana_release(AnaBinding *binding)
{
    if (binding->srv) ID3D11ShaderResourceView_Release(binding->srv);
    if (binding->tex) ID3D11Texture2D_Release(binding->tex);
    memset(binding, 0, sizeof *binding);
}

static void ana_drop_gpu(void)
{
    int i;
    for (i = 0; i < 4; ++i) ana_release(&ana_bindings[i]);
}

static uint64_t ana_draw_id(unsigned index, ID3D11ShaderResourceView *const *views, unsigned count)
{
    unsigned i;
    ID3D11ShaderResourceView *srv = ana_bindings[index].srv;
    if (srv) for (i = 0; i < count; ++i) if (views[i] == srv) return ana_strips[index].id;
    return 0;
}

static int ana_create(AnaBinding *binding, AnaStrip *strip, int mips)
{
    D3D11_TEXTURE2D_DESC desc;
    memset(&desc, 0, sizeof desc);
    desc.Width = strip->width;
    desc.Height = strip->height;
    desc.ArraySize = 1;
    desc.MipLevels = mips ? 0 : 1;
    desc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    if (mips) {
        desc.BindFlags |= D3D11_BIND_RENDER_TARGET;
        desc.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS;
    }
    if (FAILED(ID3D11Device_CreateTexture2D(g.dev, &desc, NULL, &binding->tex)) ||
        FAILED(ID3D11Device_CreateShaderResourceView(g.dev, (ID3D11Resource *)binding->tex,
                                                    NULL, &binding->srv))) {
        ana_release(binding);
        strip->id = 0;
        return 0;
    }
    return 1;
}

/* The upper and lower bands move in different phases. During a power
   play stagger the changes to the ribbon pair and the center display.
   Both share the same lighting clock, including the manual demo. */
static void ana_band(AnaStrip *strip, const float v[8], int index, const AnaShow *s)
{
    float p[8];
    unsigned x, y;
    memcpy(p, v, sizeof p);
    if (index) p[4] = 3.14f-p[4];
    if (s->cue == ANA_POWER && s->ms >= 65u) {
        unsigned phase = (unsigned)(v[4] * 163.f) + (index ? 370u : 0u);
        unsigned weight = ana_art_weight(v[3]*s->strength*(v[7]==ANA_REDUCED ? .72f : 1.35f));
        uint32_t columns[2048];
        for (x = 0; x < strip->width; ++x) {
            unsigned u = (x * 2048u / strip->width + phase) % 1024u;
            unsigned edge = s->advantage < 0 ? 366u : 660u;
            unsigned tint = u < edge ? ana_recipe(ANA_POWER).color : 0x1359b4u;
            if (u < 24u || (u >= edge && u < edge+24u)) tint = 0xffeddbu;
            columns[x] = tint;
        }
        for (y = 0; y < strip->height; ++y) {
            for (x = 0; x < strip->width; ++x) {
                unsigned i = y*strip->width+x;
                uint32_t pixel = strip->original[i];
                strip->output[i] = !(pixel >> 24) ? pixel : (pixel & 0xff000000u) |
                                  ana_art_mix(pixel,columns[x],weight);
            }
        }
        return;
    }
    if (s->returning > 0.f) {
        p[6] = s->returning;
        p[5] = -(float)(ana_recipe(ANA_LIVE).color+1u);
    }
    if (s->cue == ANA_INTRO || s->cue == ANA_BREAK) {
        p[3] *= s->band;
        p[6] = s->projection > 0.f ? s->strength*.53f : 1.f;
        if (!s->projection) p[5] = -(float)(ana_recipe(ANA_LIVE).color+1u);
    }
    ana_paint(strip, p);
}

/* Only replace the draw's resource view. The original cache entry, sampler,
   texture dimensions, vertex UVs, depth and user replacements stay intact. */
static ID3D11ShaderResourceView *ana_view(const TexEntry *entry)
{
    float v[8];
    DWORD now;
    unsigned wait;
    AnaShow show;
    int index = ana_slot(entry->ana_id), solid;
    AnaStrip *strip;
    AnaBinding *binding;
    if (index < 0 || !entry->srv || entry->repl || !ana_profile || s_q_active ||
        s_build_active || !ar_read(&ar_lights)) return entry->srv;
    strip = &ana_strips[index];
    if (!strip->original || entry->w != strip->width || entry->h != strip->height) return entry->srv;
    now = GetTickCount();
    binding = &ana_bindings[index];
    show = ana_constants(v, now, 0);
    if (!v[3]) return entry->srv;
    /* Do not keep a projection on the surface for even one upload interval
       after a cancel, cue change or resumption of play. */
    if (index == 3 && !(show.projection > 0.f || (show.cue == ANA_HOME && show.strength > 0.f)))
        return entry->srv;
    if (index == 2 && (!show.cue || (show.cue == ANA_POWER && show.ms < 100))) return entry->srv;
    wait = index < 2 ? 34u : strip->width * strip->height > 1024u*1024u ? 160u : 67u;
    solid = index < 2 && v[6] == 1.f && v[3] == 1.f;
    if (binding->srv && binding->cue == show.cue && binding->advantage == show.advantage &&
        ((solid && binding->solid) || now - binding->uploaded < wait)) {
        ana_seen_views |= 1u << index;
        return binding->srv;
    }
    if (!binding->srv && !ana_create(binding, strip, entry->mips)) return entry->srv;
    if (index < 2) ana_band(strip, v, index, &show);
    else ana_art(strip, index == 3, &show, ana_profile == ANA_REDUCED);
    ID3D11DeviceContext_UpdateSubresource(g.ctx, (ID3D11Resource *)binding->tex, 0, NULL,
                                          strip->output, entry->w * 4, 0);
    if (entry->mips) ID3D11DeviceContext_GenerateMips(g.ctx, binding->srv);
    ana_seen_views |= 1u << index;
    binding->uploaded = now;
    binding->solid = solid;
    binding->cue = show.cue;
    binding->advantage = show.advantage;
    return binding->srv;
}
