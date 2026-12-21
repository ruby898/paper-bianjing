"""Generate all Songti RGBA overlays, aligned 1920x1080 Rainbow Bridge original plate,
glowing scanline wipe beam, and Xuan-paper interactive-invite end card for the King-Bomb trailer."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT = '/System/Library/Fonts/Supplemental/Songti.ttc'
W, H = 1920, 1080


def load_font(size, index=1):
    try:
        return ImageFont.truetype(FONT, size, index=index)
    except Exception:
        return ImageFont.truetype(FONT, size)


def make_original_plate(src_path, out_path):
    """Crop & fit 03-02-arch-and-boat.png cleanly to 1920x1080 with subtle museum vignette."""
    im = Image.open(src_path).convert('RGB')
    sw, sh = im.size
    target_ratio = W / H
    if sw / sh > target_ratio:
        nw = int(sh * target_ratio)
        left = (sw - nw) // 2
        im = im.crop((left, 0, left + nw, sh))
    else:
        nh = int(sw / target_ratio)
        top = (sh - nh) // 2
        im = im.crop((0, top, sw, top + nh))
    im = im.resize((W, H), Image.Resampling.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(0.86)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im.save(out_path, quality=95)


def make_center_hook(out_path, text, y=490, size=76, color=(248, 242, 226, 255), accent=False):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = load_font(size, index=1)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (W - tw) // 2
    ty = y - th // 2

    # Soft dark ink shadow behind text for instant legibility over both ancient silk and 3D scene
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    pad_x, pad_y = 54, 24
    sdraw.rounded_rectangle(
        [tx - pad_x, ty - pad_y, tx + tw + pad_x, ty + th + pad_y + 10],
        radius=8,
        fill=(18, 15, 11, 145),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    if accent:
        draw.rectangle([W // 2 - 36, ty + th + 20, W // 2 + 36, ty + th + 24], fill=(196, 66, 44, 245))
    draw.text((tx, ty), text, font=font, fill=color)
    img.save(out_path)


def make_scan_beam(out_path):
    """Vertical warm golden-vermilion glowing scanline beam (80x1080 RGBA) for the wipe edge."""
    bw = 80
    img = Image.new('RGBA', (bw, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    mid = bw // 2
    for x in range(bw):
        dist = abs(x - mid) / mid
        alpha = int(max(0.0, (1.0 - dist) ** 2.6) * 230)
        # Warm vermilion-gold glow with bright cream-white core
        if dist < 0.14:
            col = (255, 248, 232, min(255, alpha + 25))
        else:
            col = (218, 142, 74, alpha)
        draw.line([(x, 0), (x, H)], fill=col)
    img.save(out_path)


def make_heartbeat_label(out_path, text):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = load_font(46, index=1)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx, ty = (W - tw) // 2, 910
    draw.rounded_rectangle([tx - 36, ty - 14, tx + tw + 36, ty + th + 20], radius=6, fill=(22, 18, 14, 152))
    draw.rectangle([tx - 36, ty - 14, tx - 30, ty + th + 20], fill=(186, 62, 42, 245))
    draw.text((tx, ty), text, font=font, fill=(248, 241, 224, 255))
    img.save(out_path)


def make_chapter_caption(out_path, title, sub):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_title = load_font(36, index=1)
    f_sub = load_font(21, index=0)
    tw = draw.textbbox((0, 0), title, font=f_title)[2]
    sw = draw.textbbox((0, 0), sub, font=f_sub)[2]
    box_w = max(tw, sw) + 64
    x0, y0, box_h = 56, 924, 100
    draw.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(28, 24, 19, 138))
    draw.rectangle([x0, y0, x0 + 5, y0 + box_h], fill=(166, 58, 40, 240))
    draw.text((x0 + 26, y0 + 13), title, font=f_title, fill=(246, 239, 222, 255))
    draw.text((x0 + 26, y0 + 59), sub, font=f_sub, fill=(224, 212, 188, 240))
    img.save(out_path)


def make_endcard(out_path):
    img = Image.new('RGB', (W, H), (237, 228, 207))
    draw = ImageDraw.Draw(img)
    draw.rectangle([60, 60, W - 60, H - 60], outline=(141, 130, 103), width=2)
    draw.rectangle([72, 72, W - 72, H - 72], outline=(176, 165, 138), width=1)

    f_main = load_font(96, index=1)
    f_sub = load_font(36, index=1)
    f_note = load_font(23, index=0)
    f_seal = load_font(20, index=1)

    title = '纸 上 汴 京'
    tb = draw.textbbox((0, 0), title, font=f_main)
    tx = (W - (tb[2] - tb[0])) // 2
    ty = 372
    draw.text((tx, ty), title, font=f_main, fill=(42, 38, 32))

    sx, sy, ss = tx + (tb[2] - tb[0]) + 28, ty + 28, 56
    draw.rounded_rectangle([sx, sy, sx + ss, sy + ss], radius=6, fill=(166, 58, 40))
    draw.text((sx + 8, sy + 5), '纸上', font=f_seal, fill=(244, 235, 216))
    draw.text((sx + 8, sy + 28), '汴京', font=f_seal, fill=(244, 235, 216))

    draw.rectangle([W // 2 - 32, 508, W // 2 + 32, 512], fill=(166, 58, 40))

    sub = '别 只 看 画  ·  走 进 来 走 走'
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    draw.text(((W - (sb[2] - sb[0])) // 2, 546), sub, font=f_sub, fill=(76, 66, 52))

    note = '《清明上河图》3D 纸艺交互长卷'
    nb = draw.textbbox((0, 0), note, font=f_note)
    draw.text(((W - (nb[2] - nb[0])) // 2, 616), note, font=f_note, fill=(124, 115, 97))
    img.save(out_path)


if __name__ == '__main__':
    out_dir = Path(sys.argv[1])
    orig_src = Path(sys.argv[2])
    payload = json.loads(sys.argv[3])
    out_dir.mkdir(parents=True, exist_ok=True)

    make_original_plate(orig_src, out_dir / 'orig_bridge.jpg')
    make_center_hook(out_dir / 'hook_flat.png', '900 年前，它是平的。', y=520, size=72)
    make_center_hook(out_dir / 'hook_alive.png', '今天，它活了。', y=520, size=82, accent=True)
    make_scan_beam(out_dir / 'scan_beam.png')

    for i, label in enumerate(payload['beats']):
        make_heartbeat_label(out_dir / f'beat_{i}.png', label)
    for i, ch in enumerate(payload['chapters']):
        make_chapter_caption(out_dir / f'cap_{i}.png', ch['title'], ch['sub'])
    make_endcard(out_dir / 'endcard.png')
    print('KINGBOMB_CARDS_OK')
