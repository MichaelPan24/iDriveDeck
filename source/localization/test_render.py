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
