"""Obloshka v2 — dizayn tipografiya (1080x1920). Matn oq (CLAUDE.md), rangli faqat fon shakllari.
Kompozitsiya: matn bloki markazi y=1440 (pastki yarmining o'rtasi, 3/4 balandlik).
  python oblojka2.py kirish.png chiqish.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
QIZIL = (214, 32, 40)


def f(yol, o):
    return ImageFont.truetype(yol, o)


def sig(yol, t, o, maks):
    while f(yol, o).getlength(t) > maks:
        o -= 2
    return f(yol, o)


def yasa(kirish, chiq, zoom=1.12, yuz_y=380):
    im = Image.open(kirish).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    cw, ch = W / zoom, H / zoom
    x0 = (im.width - cw) / 2
    y0 = max(0, yuz_y - yuz_y / zoom)
    im = im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
    # pastdan qoraytirish (matn o'qilishi uchun), tepada yengil vinyetka
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip((y - 0.45) / 0.55, 0, 1) ** 1.1 * 0.88 + np.clip((0.12 - y) / 0.12, 0, 1) * 0.35
    q = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    q.putalpha(Image.fromarray((np.broadcast_to(a, (H, W)) * 255).astype(np.uint8)))
    im.alpha_composite(q)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # 1) "DIQQAT" yorlig'i: qizil plashka + ogohlantirish uchburchagi
    fy = f(BOLD, 44)
    t1 = "DIQQAT"
    tw = fy.getlength(t1)
    bw = tw + 130
    bx, by = W / 2 - bw / 2, 1228
    d.rounded_rectangle((bx, by, bx + bw, by + 74), radius=37, fill=QIZIL + (255,))
    tx = bx + 34
    d.polygon([(tx + 22, by + 17), (tx + 44, by + 57), (tx, by + 57)], outline=(255, 255, 255, 255), width=5)
    d.line((tx + 22, by + 30, tx + 22, by + 44), fill=(255, 255, 255, 255), width=5)
    d.ellipse((tx + 19, by + 48, tx + 25, by + 54), fill=(255, 255, 255, 255))
    d.text((tx + 66, by + 37), t1, font=fy, fill=(255, 255, 255, 255), anchor="lm")
    # 2) IMTIHONDAN — asosiy, eng katta
    fi = sig(QORA, "IMTIHONDAN", 170, 960)
    d.text((W / 2, 1400), "IMTIHONDAN", font=fi, fill=(255, 255, 255, 255), anchor="mm")
    # 3) YIQILISHINGIZ MUMKIN — qizil "lenta" ustida
    t3 = "YIQILISHINGIZ MUMKIN"
    f3 = sig(QORA, t3, 82, 880)
    w3 = f3.getlength(t3) + 60
    d.polygon([(W / 2 - w3 / 2 + 14, 1490), (W / 2 + w3 / 2 + 14, 1490), (W / 2 + w3 / 2 - 14, 1590),
               (W / 2 - w3 / 2 - 14, 1590)], fill=QIZIL + (255,))
    d.text((W / 2, 1541), t3, font=f3, fill=(255, 255, 255, 255), anchor="mm")
    im.alpha_composite(lay)
    im.convert("RGB").save(chiq, quality=95)


if __name__ == "__main__":
    yasa(sys.argv[1], sys.argv[2])
