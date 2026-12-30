/* Same lifetime as the renderer's other process-wide texture caches. One
   additional resource at most, allocated only for a measured, live strip. */
static ID3D11Texture2D *ana_tex;
static ID3D11ShaderResourceView *ana_srv;
static DWORD ana_upload_time;

static void ana_drop_gpu(void)
{
    if (ana_srv) ID3D11ShaderResourceView_Release(ana_srv);
    if (ana_tex) ID3D11Texture2D_Release(ana_tex);
    ana_srv = NULL;
    ana_tex = NULL;
}

static int ana_create(unsigned w, unsigned h, int mips)
{
    D3D11_TEXTURE2D_DESC desc;
    memset(&desc, 0, sizeof desc);
    desc.Width = w;
    desc.Height = h;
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
    if (FAILED(ID3D11Device_CreateTexture2D(g.dev, &desc, NULL, &ana_tex)) ||
        FAILED(ID3D11Device_CreateShaderResourceView(g.dev, (ID3D11Resource *)ana_tex,
                                                    NULL, &ana_srv))) {
        ana_drop_gpu();
        ana_target = 0;
        return 0;
    }
    return 1;
}

/* Bind a separate view. Neither the source cache entry nor a user replacement
   is modified. get_sampler, texture dimensions, vertex UVs and depth stay intact. */
static ID3D11ShaderResourceView *ana_view(const TexEntry *entry)
{
    float v[8];
    DWORD now;
    if (!ana_target || entry->ana_id != ana_target || !entry->srv || entry->repl ||
        !ana_strip.original || entry->w != ana_strip.width || entry->h != ana_strip.height ||
        !ana_profile || s_q_active || s_build_active || !ar_read(&ar_lights)) return entry->srv;
    now = GetTickCount();
    if (!ar_live(now)) return entry->srv;
    if (ana_srv && now - ana_upload_time < 34u) return ana_srv;
    ana_constants(v, now, 0);
    if (!v[3]) return entry->srv;
    if (!ana_srv && !ana_create(entry->w, entry->h, entry->mips)) return entry->srv;
    ana_paint(&ana_strip, v);
    ID3D11DeviceContext_UpdateSubresource(g.ctx, (ID3D11Resource *)ana_tex, 0, NULL,
                                          ana_strip.output, entry->w * 4, 0);
    if (entry->mips) ID3D11DeviceContext_GenerateMips(g.ctx, ana_srv);
    ana_upload_time = now;
    return ana_srv;
}
