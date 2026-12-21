"""Generate the optional NBT Evo Simplified Chinese atlas (Pillow + fontTools)."""
import argparse
import json
import re
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def captions():
    labels = json.loads((HERE / "zh-CN.json").read_text(encoding="utf8"))
    labels.update(json.loads((HERE / "dme-zh-CN.json").read_text(encoding="utf8")))
    labels.update(json.loads((HERE / "fullscreen-zh-CN.json").read_text(encoding="utf8")))
    signals = ROOT / "native/src/common/boost_signals.def"
    for line in signals.read_text(encoding="utf8").splitlines():
        if line.startswith("SIGNAL("):
            name, wide, narrow = re.findall('"([^"]*)"', line)
            labels.setdefault(wide, labels[name])
            labels.setdefault(narrow, labels[name])
    return labels


def generate(path, index, output):
    labels = captions()
    codes = sorted({ord(c) for s in labels.values() for c in s if ord(c) > 127 and c != '°'})
    with TTFont(path, fontNumber=index) as face:
        missing = set(codes).difference(face.getBestCmap())
        if missing:
            raise ValueError("Missing glyphs: " + ''.join(map(chr, sorted(missing))))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf8') as out:
        def emit(line):
            print(line, file=out)
        emit('static const struct { const char *key, *value; } translations[] = {')
        for key, value in sorted(labels.items()):
            emit('    {%s,%s},' % (json.dumps(key, ensure_ascii=False), json.dumps(value, ensure_ascii=False)))
        emit('};')
        emit('static const unsigned zh_codes[] = {' + ','.join(map(str, codes)) + '};')
        for size, height in [(24, 29), (64, 72)]:
            font = ImageFont.truetype(str(path), size, index=index)
            emit('static const struct library_glyph zh_glyph_%d[] = {' % size)
            pixels = bytearray()
            for code in codes:
                char = chr(code)
                left, top, right, bottom = font.getbbox(char)
                width = max(right - left, round(font.getlength(char)))
                if bottom - top > height or width > 255:
                    raise ValueError(char)
                cell = Image.new('L', (width, height))
                # Use a shared baseline, including for punctuation.
                y = (height - size) // 2 - font.getbbox('国')[1]
                y = max(-top, min(y, height - bottom))
                ImageDraw.Draw(cell).text((-min(0, left), y), char, font=font, fill=255)
                if not cell.getbbox():
                    raise ValueError('Blank glyph: ' + char)
                emit('    {%d,%d,%d},' % (len(pixels), width, width))
                pixels.extend(cell.tobytes())
            emit('};')
            emit('static const unsigned char zh_ink_%d[] = {' % size)
            for i in range(0, len(pixels), 64):
                emit(','.join(map(str, pixels[i:i+64])) + ',')
            emit('};')
    print(len(labels), 'captions,', len(codes), 'glyphs per size')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font', type=Path)
    parser.add_argument('--index', type=int, default=0)
    parser.add_argument('--output', type=Path, default=ROOT / 'fullscreen/native/generated/zh_font.h')
    args = parser.parse_args()
    generate(args.font, args.index, args.output)
