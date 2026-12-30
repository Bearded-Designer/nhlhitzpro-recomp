/* Exercise the actual binding code with a small stand-in for D3D11. */
typedef struct { unsigned marker; } ID3D11Texture2D, ID3D11ShaderResourceView, ID3D11Resource;
typedef struct {
    struct { unsigned Count; } SampleDesc;
    unsigned Width, Height, ArraySize, MipLevels, Format, Usage, BindFlags, MiscFlags;
} D3D11_TEXTURE2D_DESC;
typedef struct {
    uint64_t ana_id;
    ID3D11ShaderResourceView *srv;
    unsigned w, h;
    int repl, mips;
} TexEntry;
static struct { int dev, ctx; } g;
static int s_q_active, s_build_active, fail, uploads, mipgens, released;
static ID3D11Texture2D texture;
static ID3D11ShaderResourceView source_view, led_view;
enum {
    DXGI_FORMAT_B8G8R8A8_UNORM = 87, D3D11_USAGE_DEFAULT = 0,
    D3D11_BIND_SHADER_RESOURCE = 8, D3D11_BIND_RENDER_TARGET = 32,
    D3D11_RESOURCE_MISC_GENERATE_MIPS = 1
};
#define FAILED(x) ((x) < 0)
static int ID3D11Device_CreateTexture2D(int dev, const D3D11_TEXTURE2D_DESC *d,
                                       void *init, ID3D11Texture2D **tex)
{
    assert(dev == g.dev && !init && d->Width == 128 && d->Height == 16);
    assert(d->Format == 87 && d->SampleDesc.Count == 1 && d->ArraySize == 1);
    assert(d->BindFlags == (d->MipLevels ? 8u : 40u));
    if (fail == 1) return -1;
    *tex = &texture;
    return 0;
}
static int ID3D11Device_CreateShaderResourceView(int dev, ID3D11Resource *tex, void *desc,
                                                ID3D11ShaderResourceView **view)
{
    assert(dev == g.dev && tex == &texture && !desc);
    if (fail == 2) return -1;
    *view = &led_view;
    return 0;
}
static void ID3D11Texture2D_Release(ID3D11Texture2D *tex) { assert(tex == &texture); released++; }
static void ID3D11ShaderResourceView_Release(ID3D11ShaderResourceView *view) { assert(view == &led_view); }
static void ID3D11DeviceContext_UpdateSubresource(int ctx, ID3D11Resource *tex, int level,
                                                 void *box, const void *src, unsigned pitch, int depth)
{
    assert(ctx == g.ctx && tex == &texture && !level && !box && src == ana_strip.output);
    assert(pitch == 4*128 && !depth);
    uploads++;
}
static void ID3D11DeviceContext_GenerateMips(int ctx, ID3D11ShaderResourceView *view)
{
    assert(ctx == g.ctx && view == &led_view);
    mipgens++;
}
#include "anaheim_strip.inc"

static void test_ribbon(void)
{
    uint32_t image[128*16], copy[128*16];
    uint64_t id = 0x1234567890abcdefULL;
    TexEntry e = { id, &source_view, 128, 16, 0, 1 };
    float v[8] = {0};
    unsigned i;
    int before;
    assert(ana_parse_id(NULL) == 0 && ana_parse_id("") == 0 && ana_parse_id("1234") == 0);
    assert(!ana_parse_id("0000000000000000") && !ana_parse_id("FFFFFFFFFFFFFFFF"));
    assert(!ana_parse_id("1234567890abcdef0") && !ana_parse_id("1234567890abcdeg"));
    assert(ana_parse_id("1234567890abCDef") == id);
    assert(ana_target == id);
    for (i=0; i<128*16; ++i) image[i] = 0x202020u | ((i & 255u) << 24);
    ana_keep(id-1, 128, 16, image);
    ana_keep(id, 64, 32, image);
    ana_keep(id, 4096, 4, image);
    assert(!ana_strip.original && ana_view(&e) == e.srv && !uploads);
    ana_keep(id, 128, 16, image);
    assert(ana_strip.original && !memcmp(ana_strip.original,image,sizeof image));
    ana_paint(&ana_strip,v);
    assert(!memcmp(ana_strip.output,image,sizeof image));
    ana_target = 0;
    assert(ana_view(&e) == e.srv);
    ana_target = id;
    e.ana_id--;
    assert(ana_view(&e) == e.srv);
    e.ana_id = id;
    e.w++;
    assert(ana_view(&e) == e.srv);
    e.w--;
    e.repl = 1;
    assert(ana_view(&e) == e.srv);
    e.repl = 0;
    s_q_active = 1;
    assert(ana_view(&e) == e.srv);
    s_q_active = 0;
    ar_force = 0;
    tick += 41000;
    assert(ana_view(&e) == e.srv && !uploads);
    ar_event(5, tick);
    tick += 350;
    assert(ana_view(&e) == &led_view && uploads == 1 && mipgens == 1);
    assert(e.srv == &source_view);
    memcpy(copy, ana_strip.output, sizeof copy);
    for (i=0; i<128*16; ++i) {
        assert((copy[i] >> 24) == (image[i] >> 24));
        if (image[i] >> 24) assert(((copy[i] >> 16) & 255u) > (copy[i] & 255u));
    }
    tick += 25;
    assert(ana_view(&e) == &led_view && uploads == 1);
    tick += 11;
    assert(ana_view(&e) == &led_view && uploads == 2);
    assert(memcmp(copy,ana_strip.output,sizeof copy));
    ar_lights = 0;
    assert(ana_view(&e) == &source_view);
    ar_lights = 1;
    tick += 41000;
    ar_event(4,tick);
    tick += 350;
    assert(ana_view(&e) == &led_view && uploads == 3 && mipgens == 3);
    for (i=0; i<128*16; ++i) {
        uint32_t px = ana_strip.output[i];
        if (image[i] >> 24) assert(((px >> 16) & 255u) < (px & 255u));
    }
    assert(!memcmp(image,ana_strip.original,sizeof image));
    ana_drop_gpu();
    e.mips = 0;
    ana_profile = ANA_REDUCED;
    ar_force = 1;
    tick += 10000;
    assert(ana_view(&e) == &led_view && uploads == 4 && mipgens == 3);
    memcpy(copy,ana_strip.output,sizeof copy);
    tick += 3000;
    assert(ana_view(&e) == &led_view && !memcmp(copy,ana_strip.output,sizeof copy));
    ana_drop_gpu();
    before = released;
    for (fail = 1; fail <= 2; ++fail) {
        ana_target = id;
        assert(ana_view(&e) == &source_view && !ana_target && !ana_srv && !ana_tex);
    }
    assert(released == before + 1);
    free(ana_strip.original);
}
