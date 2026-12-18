#include "../../native/src/hitz_eras.h"
#include <assert.h>
/* Link the recomp's portable menu renderer. Test its controls without a D3D device. */
static float measure(NuiCanvas *c,const char *str,float x,float y,float size,int style,
                     float wide,uint32_t rgb,int draw) {
    (void)c; (void)x; (void)y; (void)style; (void)rgb; (void)draw;
    return (float)strlen(str)*size*0.55f*wide;
}

static void check_panel(void) {
    static uint32_t pixels[NUI_F1_W*NUI_F1_H];
    NuiCanvas canvas={pixels,NUI_F1_W,NUI_F1_H,1.0f,0,0,NULL,measure};
    NuiHits hits={0};
    NuiSettings u={0};
    HitzEras e;
    int i,prev=0,next=0,buttons=0;
    eras_init(&e,"v1,23,51,0");
    u.f1=1; u.ntabs=3; u.tab=2; u.page=NUI_PAGE_VIDEO;
    u.tabs[0]="VIDEO"; u.tabs[1]="CONTROLS"; u.tabs[2]="ERAS";
    u.sel=0;
    eras_fill(&e,&u);
    nui_settings(&canvas,&u,&hits);
    for(i=0;i<hits.n;i++){
        NuiHit hit=hits.h[i];
        if(hit.kind==NUI_HIT_PREV) prev++;
        if(hit.kind==NUI_HIT_NEXT) next++;
        if(hit.kind==NUI_HIT_BUTTON) buttons++;
    }
    assert(prev==5 && next==5 && buttons==2);
}

int main(void) {
    check_panel();
    HitzEras e;
    char spec[32];
    int a,b,m,s;
    eras_init(&e,NULL); assert(!e.active);
    eras_init(&e,"v1,5,5,1"); assert(!e.active);
    eras_init(&e,"v1,-1,0,0"); assert(!e.active);
    eras_init(&e,"v1,0,62,0"); assert(!e.active);
    eras_init(&e,"v1,0,1,2"); assert(!e.active);
    eras_init(&e,"v1,0,1,1X"); assert(!e.active);
    for(a=0;a<62;a++) {
        printf("%s\n",eras_code[a]);
        for(b=0;b<62;b++) for(m=0;m<=1;m++) {
            NuiSettings u={0};
            if(a==b) continue;
            snprintf(spec,sizeof spec,"v1,%d,%d,%d",a,b,m);
            eras_init(&e,spec); assert(e.active);
            assert(eras_result(&e)==(unsigned)(0x45520000 | (m<<12) | (a<<6) | b));
            eras_fill(&e,&u);
            assert(u.nrows==7 && u.nbuttons==2 && u.rows[0].value && u.rows[3].note);
            s=1; eras_action(&e,&s,1,0,0); eras_action(&e,&s,-1,0,0);
            assert(e.pick[0]==a);
            s=2; eras_action(&e,&s,0,0,1); assert((e.pick[1]<30)!=(b<30));
            eras_reset(&e); s=4; eras_action(&e,&s,0,1,0); assert(s==7);
            assert(eras_action(&e,&s,0,0,1)==ERAS_CLOSE);
            eras_action(&e,&s,1,0,0); assert(s==8);
            assert(eras_action(&e,&s,0,0,1)==ERAS_REDRAW);
            assert(eras_action(&e,&s,0,0,1)==ERAS_SUBMIT);
            eras_action(&e,&s,0,-1,0); assert(s==4 && !e.armed);
            eras_action(&e,&s,0,0,1); assert(e.base==!m);
            s=0; eras_action(&e,&s,0,-1,0); assert(s==-1);
            e.pick[0]=e.pick[1]; s=8;
            eras_action(&e,&s,0,0,1); assert(!e.armed);
        }
    }
    return 0;
}
