/* Included after library_font.h. No file I/O or heap allocation at runtime. */
#ifdef ID6_ZH_CN
#include "zh_font.h"
static const char *caption_for(const char *s)
{
    unsigned lo = 0, hi = sizeof translations / sizeof translations[0];
    while (lo < hi) {
        unsigned mid = lo + (hi - lo) / 2;
        int cmp = strcmp(s, translations[mid].key);
        if (!cmp) return translations[mid].value;
        if (cmp < 0) hi = mid;
        else lo = mid + 1;
    }
    return s;
}

/* Call only on nonempty strings. Keep compatibility with legacy single-byte degrees. */
static unsigned read_code(const char **cursor)
{
    const unsigned char *s = (const unsigned char *)*cursor;
    unsigned first = *s++, n, code, minimum;
    *cursor = (const char *)s;
    if (first < 128 || first == 176) return first;
    if (first < 194 || first > 244) return '?';
    n = first < 224 ? 1 : first < 240 ? 2 : 3;
    code = first & (63u >> n);
    minimum = n == 1 ? 128 : n == 2 ? 2048 : 65536;
    while (n--) {
        if ((*s & 192) != 128) return '?';
        code = (code << 6) | (*s++ & 63);
    }
    *cursor = (const char *)s;
    if (code < minimum || code > 0x10ffff || (code >= 0xd800 && code <= 0xdfff)) return '?';
    return code;
}
#else
#define caption_for(s) (s)
#endif

static const struct library_glyph *next_glyph(int size, const char **cursor,
                                               const unsigned char **ink)
{
#ifdef ID6_ZH_CN
    unsigned ch = read_code(cursor);
    if (ch > 126 && ch != 176) {
        unsigned lo = 0, hi = sizeof zh_codes / sizeof zh_codes[0];
        while (lo < hi) {
            unsigned mid = lo + (hi - lo) / 2;
            if (ch == zh_codes[mid]) {
                if (ink) *ink = size >= 21 ? zh_ink_64 : zh_ink_24;
                return (size >= 21 ? zh_glyph_64 : zh_glyph_24) + mid;
            }
            if (ch < zh_codes[mid]) hi = mid;
            else lo = mid + 1;
        }
        ch = '?';
    }
#else
    unsigned ch = (unsigned char)*(*cursor)++;
#endif
    if (ink) *ink = size >= 21 ? ink_64 : ink_24;
    if (ch == 176) ch = 127;
    else if (ch < 32 || ch > 126) ch = '?';
    return (size >= 21 ? glyph_64 : glyph_24) + ch - 32;
}
