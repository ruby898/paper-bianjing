"""Generate crisp Songti-typography RGBA caption overlays and rice-paper end card PNGs."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = '/System/Library/Fonts/Supplemental/Songti.ttc'
W, H = 1920, 1080


def load_font(size, index=1):
    try:
        return ImageFont.truetype(FONT, size, index=index)
    except Exception:
        return ImageFont.truetype(FONT, size)


def make_caption(out_path, title, sub):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_title = load_font(38, index=1)
    f_sub = load_font(22, index=0)

    tw = draw.textbbox((0, 0), title, font=f_title)[2]
    sw = draw.textbbox((0, 0), sub, font=f_sub)[2]
    box_w = max(tw, sw) + 64
    x0, y0, box_h = 56, 922, 104

    # Translucent dark ink card + vermilion left edge
    draw.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(28, 24, 19, 138))
    draw.rectangle([x0, y0, x0 + 5, y0 + box_h], fill=(166, 58, 40, 240))
    draw.text((x0 + 26, y0 + 14), title, font=f_title, fill=(246, 239, 222, 255))
    draw.text((x0 + 26, y0 + 62), sub, font=f_sub, fill=(224, 212, 188, 240))
    img.save(out_path)


def make_endcard(out_path):
    img = Image.new('RGB', (W, H), (237, 228, 207))
    draw = ImageDraw.Draw(img)

    # Double Song-style fine mounting frame
    draw.rectangle([60, 60, W - 60, H - 60], outline=(141, 130, 103), width=2)
    draw.rectangle([72, 72, W - 72, H - 72], outline=(176, 165, 138), width=1)

    f_main = load_font(96, index=1)
    f_sub = load_font(32, index=0)
    f_note = load_font(22, index=0)
    f_seal = load_font(20, index=1)

    title = '纸 上 汴 京'
    tb = draw.textbbox((0, 0), title, font=f_main)
    tx = (W - (tb[2] - tb[0])) // 2
    ty = 380
    draw.text((tx, ty), title, font=f_main, fill=(42, 38, 32))

    # Small vermilion seal right beside the title
    sx, sy, ss = tx + (tb[2] - tb[0]) + 28, ty + 28, 56
    draw.rounded_rectangle([sx, sy, sx + ss, sy + ss], radius=6, fill=(166, 58, 40))
    draw.text((sx + 8, sy + 5), '纸上', font=f_seal, fill=(244, 235, 216))
    draw.text((sx + 8, sy + 28), '汴京', font=f_seal, fill=(244, 235, 216))

    # Thin vermilion rule
    draw.rectangle([W // 2 - 28, 514, W // 2 + 28, 518], fill=(166, 58, 40))

    sub = '展 卷 立 景  ·  步 入 北 宋 汴 京'
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    draw.text(((W - (sb[2] - sb[0])) // 2, 550), sub, font=f_sub, fill=(89, 81, 66))

    note = '《清明上河图》3D 纸艺交互长卷'
    nb = draw.textbbox((0, 0), note, font=f_note)
    draw.text(((W - (nb[2] - nb[0])) // 2, 616), note, font=f_note, fill=(124, 115, 97))

    img.save(out_path)


if __name__ == '__main__':
    out_dir = Path(sys.argv[1])
    chapters = json.loads(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, ch in enumerate(chapters):
        make_caption(out_dir / f'cap_{i}.png', ch['title'], ch['sub'])
    make_endcard(out_dir / 'endcard.png')
    print('CARDS_OK')
