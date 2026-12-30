/* Same lifetime as the renderer's texture cache. An optional resource per
   measured ribbon, created on demand with the guest texture's dimensions. */
typedef struct {
    ID3D11Texture2D *tex;
    ID3D11ShaderResourceView *srv;
    DWORD uploaded;
    int solid;
} AnaBinding;
static AnaBinding ana_bindings[2];

static void ana_release(AnaBinding *binding)
{
    if (binding->srv) ID3D11ShaderResourceView_Release(binding->srv);
    if (binding->tex) ID3D11Texture2D_Release(binding->tex);
    memset(binding, 0, sizeof *binding);
}

static void ana_drop_gpu(void)
{
    ana_release(&ana_bindings[0]);
    ana_release(&ana_bindings[1]);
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

/* Only replace the draw's resource view. The original cache entry, sampler,
   texture dimensions, vertex UVs, depth and user replacements stay intact. */
static ID3D11ShaderResourceView *ana_view(const TexEntry *entry)
{
    float v[8];
    DWORD now;
    int index = ana_slot(entry->ana_id), solid;
    AnaStrip *strip;
    AnaBinding *binding;
    if (index < 0 || !entry->srv || entry->repl || !ana_profile || s_q_active ||
        s_build_active || !ar_read(&ar_lights)) return entry->srv;
    strip = &ana_strips[index];
    if (!strip->original || entry->w != strip->width || entry->h != strip->height) return entry->srv;
    now = GetTickCount();
    if (!ar_live(now)) return entry->srv;
    binding = &ana_bindings[index];
    if (binding->srv && now - binding->uploaded < 34u) return binding->srv;
    ana_constants(v, now, 0);
    if (!v[3]) return entry->srv;
    /* Profile and palette are fixed for a launch. Reuse a steady full-color
       hold until the exit fade starts, even when the camera moves. */
    solid = v[6] == 1.f && v[3] == 1.f;
    if (solid && binding->solid) return binding->srv;
    if (!binding->srv && !ana_create(binding, strip, entry->mips)) return entry->srv;
    ana_paint(strip, v);
    ID3D11DeviceContext_UpdateSubresource(g.ctx, (ID3D11Resource *)binding->tex, 0, NULL,
                                          strip->output, entry->w * 4, 0);
    if (entry->mips) ID3D11DeviceContext_GenerateMips(g.ctx, binding->srv);
    binding->uploaded = now;
    binding->solid = solid;
    return binding->srv;
}
