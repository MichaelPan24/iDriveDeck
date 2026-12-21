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

/* Only recognize complete messages from engine_codes_worker.c. Keep the
 * wire format and raw fault records unchanged. Both layout passes use this. */
static const char *display_caption(const char *s, char out[160])
{
    static const char coverage[] = " (pending/confirmed only)";
    static const char *const prefixes[] = {
        "Read rejected (NRC ", "Clear rejected by DME (NRC ",
        "Clear accepted; recheck refused (NRC "
    };
    static const char *const messages[] = {
        "Read rejected (NRC %02X)", "Clear rejected by DME (NRC %02X)",
        "Clear accepted; recheck refused (NRC %02X)"
    };
    const char *pattern = NULL, *slot, *suffix = "";
    char number[8];
    int clear = !strncmp(s, "Clear accepted; ", 16);
    if (clear || !strncmp(s, "Engine: ", 8)) {
        const char *p = s + (clear ? 16 : 8);
        size_t n = strspn(p, "0123456789");
        if (n && n <= 5) {
            int one = n == 1 && *p == '1';
            const char *tail = clear ? (one ? " code remains" : " codes remain")
                                     : (one ? " code" : " codes");
            memcpy(number, p, n);
            number[n] = 0;
            p += n;
            if (strncmp(p, tail, strlen(tail))) return s;
            p += strlen(tail);
            if (*p && strcmp(p, coverage)) return s;
            if (*p) suffix = caption_for(coverage);
            pattern = caption_for(clear ? "Clear accepted; %u codes remain" : "Engine: %u codes");
        }
    }
    if (!pattern && (*s == 'R' || *s == 'C')) {
        for (unsigned i = 0; i < sizeof prefixes / sizeof prefixes[0]; ++i) {
            size_t n = strlen(prefixes[i]);
            if (strncmp(s, prefixes[i], n)) continue;
            const char *p = s + n;
            if (strspn(p, "0123456789ABCDEF") != 2 || strcmp(p+2, ")")) break;
            memcpy(number, p, 2);
            number[2] = 0;
            pattern = caption_for(messages[i]);
            break;
        }
    }
    if (!pattern) return caption_for(s);
    slot = strstr(pattern, "%u");
    int length = 2;
    if (!slot) {
        slot = strstr(pattern, "%02X");
        length = 4;
    }
    if (!slot) return s;
    int n = snprintf(out, 160, "%.*s%s%s%s", (int)(slot-pattern), pattern,
                     number, slot+length, suffix);
    return n >= 0 && n < 160 ? out : s;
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
