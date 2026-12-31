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
static ID3D11Texture2D texture, second_texture;
static ID3D11ShaderResourceView source_view, led_view, upper_view;
enum {
    DXGI_FORMAT_B8G8R8A8_UNORM = 87, D3D11_USAGE_DEFAULT = 0,
    D3D11_BIND_SHADER_RESOURCE = 8, D3D11_BIND_RENDER_TARGET = 32,
    D3D11_RESOURCE_MISC_GENERATE_MIPS = 1
};
#define FAILED(x) ((x) < 0)
static int ID3D11Device_CreateTexture2D(int dev, const D3D11_TEXTURE2D_DESC *d,
                                       void *init, ID3D11Texture2D **tex)
{
    assert(dev == g.dev && !init && ((d->Width == 128 && (d->Height == 16 || d->Height == 64)) || (d->Width == 64 && (d->Height == 8 || d->Height == 128))));
    assert(d->Format == 87 && d->SampleDesc.Count == 1 && d->ArraySize == 1);
    assert(d->BindFlags == (d->MipLevels ? 8u : 40u));
    if (fail == 1) return -1;
    *tex = d->Width == 128 ? &texture : &second_texture;
    return 0;
}
static int ID3D11Device_CreateShaderResourceView(int dev, ID3D11Resource *tex, void *desc,
                                                ID3D11ShaderResourceView **view)
{
    assert(dev == g.dev && (tex == &texture || tex == &second_texture) && !desc);
    if (fail == 2) return -1;
    *view = tex == &texture ? &led_view : &upper_view;
    return 0;
}
static void ID3D11Texture2D_Release(ID3D11Texture2D *tex) { assert(tex == &texture || tex == &second_texture); released++; }
static void ID3D11ShaderResourceView_Release(ID3D11ShaderResourceView *view) { assert(view == &led_view || view == &upper_view); }
static void ID3D11DeviceContext_UpdateSubresource(int ctx, ID3D11Resource *tex, int level,
                                                 void *box, const void *src, unsigned pitch, int depth)
{
    assert(ctx == g.ctx && !level && !box && !depth);
    if (tex == &texture) assert(pitch == 4*128 && (src == ana_strips[0].output || src == ana_strips[2].output));
    else assert(tex == &second_texture && pitch == 4*64 && (src == ana_strips[1].output || src == ana_strips[3].output));
    uploads++;
}
static void ID3D11DeviceContext_GenerateMips(int ctx, ID3D11ShaderResourceView *view)
{
    assert(ctx == g.ctx && (view == &led_view || view == &upper_view));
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
    uint64_t other = 0x0123456789abcdefULL;
    TexEntry upper = { other, &source_view, 64, 8, 0, 0 };
    ID3D11ShaderResourceView *views[2] = {&upper_view, &led_view};
    int before;
    AnaShow power;
    assert(ana_parse_id(NULL) == 0 && ana_parse_id("") == 0 && ana_parse_id("1234") == 0);
    assert(!ana_parse_id("0000000000000000") && !ana_parse_id("FFFFFFFFFFFFFFFF"));
    assert(!ana_parse_id("1234567890abcdef0") && !ana_parse_id("1234567890abcdeg"));
    assert(ana_parse_id("1234567890abCDef") == id);
    assert(ana_strips[0].id == id);
    ana_set_targets("1234567890abcdef", "1234567890ABCDEF");
    assert(!ana_strips[1].id && ana_slot(0) == -1);
    ana_set_targets("1234567890abcdef", "0123456789abcdef");
    assert(ana_slot(id) == 0 && ana_slot(other) == 1);
    for (i=0; i<128*16; ++i) image[i] = 0x202020u | ((i & 255u) << 24);
    ana_keep(id-1, 128, 16, image);
    ana_keep(id, 64, 32, image);
    ana_keep(id, 4096, 4, image);
    assert(!ana_strips[0].original && ana_view(&e) == e.srv && !uploads);
    ana_keep(id, 128, 16, image);
    ana_keep(other, 64, 8, image);
    assert(ana_strips[0].original && !memcmp(ana_strips[0].original,image,sizeof image));
    ana_paint(&ana_strips[0],v);
    assert(!memcmp(ana_strips[0].output,image,sizeof image));
    ana_strips[0].id = 0;
    assert(ana_view(&e) == e.srv);
    ana_strips[0].id = id;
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
    memcpy(copy, ana_strips[0].output, sizeof copy);
    for (i=0; i<128*16; ++i) {
        assert((copy[i] >> 24) == (image[i] >> 24));
        if (image[i] >> 24) assert((copy[i] & 0xffffffu) == 0xff580eu);
        else assert(copy[i] == image[i]);
    }
    tick += 25;
    assert(ana_view(&e) == &led_view && uploads == 1);
    tick += 11;
    assert(ana_view(&e) == &led_view && uploads == 1);
    assert(!memcmp(copy,ana_strips[0].output,sizeof copy));
    assert(ana_view(&upper) == &upper_view && uploads == 2 && mipgens == 1);
    assert(!memcmp(copy,ana_strips[1].output,64*8*sizeof(uint32_t)));
    assert(ana_draw_id(0,views,2) == id && ana_draw_id(1,views,2) == other);
    assert(!ana_draw_id(0,views,1) && !ana_draw_id(1,views,0));
    tick += 6500;
    assert(ana_view(&e) == &led_view && uploads == 3 && mipgens == 2);
    assert(memcmp(copy,ana_strips[0].output,sizeof copy));
    ar_lights = 0;
    assert(ana_view(&e) == &source_view && ana_view(&upper) == &source_view);
    ar_lights = 1;
    tick += 41000;
    ar_event(4,tick);
    tick += 350;
    assert(ana_view(&e) == &led_view && uploads == 4 && mipgens == 3);
    /* Same frame phase with a visitor call must match the live look. */
    memcpy(copy,ana_strips[0].output,sizeof copy);
    ana_constants(v,tick,0);
    assert(v[2] > .9f && !v[6]);
    v[1] = v[2] = 0.f;
    ana_paint(&ana_strips[0],v);
    assert(!memcmp(copy,ana_strips[0].output,sizeof copy));
    assert(!memcmp(image,ana_strips[0].original,sizeof image));
    ana_control(3,tick);
    power = ana_constants(v,tick+120,0);
    assert(power.cue==ANA_POWER && power.advantage==-1);
    ana_band(&ana_strips[0],v,0,&power);
    assert(memcmp(copy,ana_strips[0].output,sizeof copy));
    for (i=0;i<128*16;++i) assert((image[i]>>24)==(ana_strips[0].output[i]>>24));
    ana_control(0,tick+130);
    ana_load_lights("ff580e040000240" "ff9e33023000720" "1d6Ca8045001000" "4d9eff051000450");
    ana_constants(v,tick,0);
    ana_paint(&ana_strips[0],v);
    assert(!memcmp(copy,ana_strips[0].output,sizeof copy));
    ar_event(5,tick+1000);
    ana_constants(v,tick+1350,0);
    ana_paint(&ana_strips[0],v);
    assert((ana_strips[0].output[1] & 0xffffffu) == 0x1d6ca8u);
    ana_load_lights(NULL);
    ana_drop_gpu();
    e.mips = 0;
    ana_profile = ANA_REDUCED;
    ar_force = 1;
    tick += 10000;
    assert(ana_view(&e) == &led_view && uploads == 5 && mipgens == 3);
    memcpy(copy,ana_strips[0].output,sizeof copy);
    tick += 3000;
    assert(ana_view(&e) == &led_view && !memcmp(copy,ana_strips[0].output,sizeof copy));
    ana_drop_gpu();
    before = released;
    for (fail = 1; fail <= 2; ++fail) {
        ana_strips[0].id = id;
        assert(ana_view(&e) == &source_view && !ana_strips[0].id && !ana_bindings[0].srv && !ana_bindings[0].tex);
    }
    assert(released == before + 1);
    fail = 0;
    assert(ana_view(&upper) == &upper_view);
    ana_drop_gpu();
    free(ana_strips[0].original);
    free(ana_strips[1].original);
}

static void test_mapped_screens(void)
{
    uint32_t image[128*64];
    TexEntry screen = {0xabcdULL, &source_view, 128, 64, 0, 1};
    TexEntry sheet = {0x1234ULL, &source_view, 64, 128, 0, 1};
    unsigned i;
    int prior;
    memset(ana_strips,0,sizeof ana_strips);
    ana_set_targets(NULL,NULL);
    ana_set_art_targets("000000000000ABCD","0000000000001234");
    assert(ana_mapped() && ana_slot(screen.ana_id)==2 && ana_slot(sheet.ana_id)==3);
    for (i=0;i<128*64;++i) image[i]=0xff999999u;
    ana_keep(screen.ana_id,16,128,image);
    ana_keep(sheet.ana_id,64,256,image);
    assert(!ana_strips[2].original && !ana_strips[3].original);
    ana_keep(screen.ana_id,128,64,image);
    ana_keep(sheet.ana_id,64,128,image);
    ana_profile=ANA_SHOW;
    ar_force=0;
    tick += 50000;
    assert(ana_view(&screen)==screen.srv && ana_view(&sheet)==sheet.srv);
    ana_control(1,tick);
    tick += 400;
    assert(ana_view(&screen)==&led_view && ana_view(&sheet)==&upper_view);
    assert(memcmp(ana_strips[3].output,image,sizeof image));
    assert(memcmp(ana_strips[2].output,image,sizeof image));
    assert(!memcmp(ana_strips[3].original,image,sizeof image));
    prior=uploads;
    tick+=10;
    assert(ana_view(&screen)==&led_view && uploads==prior);
    ana_control(0,tick);
    assert(ana_view(&screen)==screen.srv && ana_view(&sheet)==sheet.srv);
    ana_control(3,tick);
    assert(ana_view(&screen)==screen.srv);
    tick+=110;
    assert(ana_view(&screen)==&led_view && ana_view(&sheet)==sheet.srv);
    sheet.repl=1;
    ar_event(5,tick);
    tick+=600;
    assert(ana_view(&sheet)==sheet.srv);
    sheet.repl=0;
    assert(ana_view(&sheet)==&upper_view);
    ar_lights=0;
    assert(ana_view(&sheet)==sheet.srv && ana_view(&screen)==screen.srv);
    ar_lights=1;
    ana_drop_gpu();
    free(ana_strips[2].original);
    free(ana_strips[3].original);
}
