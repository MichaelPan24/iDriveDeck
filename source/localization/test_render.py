"""Host smoke test with real text routines, without QNX or a vehicle."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
native = ROOT / 'fullscreen/native'
src = (native / 'src/surface_draw.c').read_text(encoding='utf8')


def section(start, end):
    i = src.index(start)
    return src[i:src.index(end, i)]


program = """
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "library_font.h"
#include "dme_descriptions.h"
enum canvas_channel_order {canvas_rgba, canvas_bgra};
enum {theme_frutiger=2, theme_hud=3};
""" + section('enum { logical_width', 'static unsigned canvas_color')
for signature in ('static unsigned canvas_color', 'static unsigned blend_rgb'):
    program += section(signature, '\n}') + '\n}\n'
program += section('#include "zh_text.h"', 'static void rounded')
program += section('static const char *const boost_names', 'static void dial')
program += r"""
static unsigned char buf[480*1280*4];
int main(void) {
    struct themed_canvas c = {buf,1280,480,5120,canvas_rgba,0,0,0};
#ifdef ID6_ZH_CN
    char buffer[160];
    assert(!strcmp(display_caption("Engine: 1 code",buffer),"发动机故障码：1 条"));
    assert(!strcmp(display_caption("Clear accepted; 1 code remains",buffer),"清除请求已接受，仍有 1 条故障码"));
    assert(!strcmp(display_caption("Engine: 23 codes (pending/confirmed only)",buffer),"发动机故障码：23 条（仅待确认和已确认）"));
    assert(!strcmp(display_caption("Read rejected (NRC 7F)",buffer),"读取被拒绝（NRC 7F）"));
    assert(!strcmp(display_caption("Engine: 2 codes extra",buffer),"Engine: 2 codes extra"));
    assert(!strcmp(display_caption("Clear accepted; recheck refused (NRC 33)",buffer),"清除请求已接受，复查被拒绝（NRC 33）"));
    assert(!strcmp(caption_for(dme_code_description(0xffffff)),"暂无故障描述"));
    for (unsigned i=0; i<sizeof kDmeDescriptions/sizeof *kDmeDescriptions; ++i) {
        const char *s=dme_code_description(kDmeDescriptions[i].code);
        assert(strcmp(caption_for(s),s));
        assert(word_width(s,12)<=558);
        center(c,320,100,s,bright,15);
    }
    assert(!strcmp(caption_for("Oil temp"),"油温"));
    assert(word_width("油温",17)==34);
    assert(word_width("油温",32)==64);
    assert(word_width("98°C",17)==word_width("98\260C",17));
    assert(word_width("\xe4\xb8",17)>0);
    assert(word_width("😀",17)==word_width("?",17));
    for (unsigned i=0; i<sizeof translations/sizeof *translations; i++) {
        const char *s = translations[i].value;
        assert(!strcmp(s,caption_for(translations[i].key)));
        while (*s) {
            const unsigned char *ink;
            unsigned ch = (unsigned char)*s;
            next_glyph(17,&s,&ink);
            if (ch>=128 && ch!=194) assert(ink==zh_ink_24);
        }
    }
    center(c,320,40,"Oil temp",bright,17);
    assert(memcmp(buf,buf+1280*240*4,1280*240*4)!=0);
#else
    assert(!strcmp(caption_for("Oil temp"),"Oil temp"));
#endif
    for (unsigned i=0;i<sizeof boost_names/sizeof *boost_names;i++) {
        for(int j=0;j<2;j++) {
            const char *s=boost_names[i][j];
            int w=word_width(s,17);
#ifdef ID6_ZH_CN
            assert(w<=(j?61:102));
#else
            assert(w>0);
#endif
            center(c,320,100,s,bright,32);
        }
    }
    center(c,320,150,"98°C",bright,17);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / 'check.c'
    file.write_text(program, encoding='utf8')
    for flags in ([], ['-DID6_ZH_CN']):
        subprocess.run(['cc', '-std=c99', '-Wall', '-Werror', *flags, '-I', native/'src',
                        '-I', native/'generated', '-I', ROOT/'native/src/common',
                        file, '-o', file.with_suffix('')], check=True)
        subprocess.run([file.with_suffix('')], check=True)
