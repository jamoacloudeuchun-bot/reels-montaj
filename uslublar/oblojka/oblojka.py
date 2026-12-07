"""OBLOSHKA ANDOZASI (foydalanuvchi tasdiqlagan, 2026-12-07) — HECH QACHON O'ZGARMAYDI: uslub va joy.
Har safar faqat RASM va MATN almashadi.

Kompozitsiya (1080x1920):
- fon: rasm ImageOps.fit (markaz x=0.5, y=0.3), pastdan qoraytirish (y>55%, 0.85 gacha);
- blok markazi CY=1320:
  * qizil ogohlantirish uchburchagi (oq kontur, oq undov) — CY-300;
  * 1-qator: oq, InterDisplay ExtraBold Italic, ~92 px, qora kontur 7 px — CY-150;
  * 2-qator: sariq (#FACD1E) qiya lenta ustida qora-to'q harflar, InterDisplay Black Italic ~132 px — CY-18;
  * 3-qator: oq, Black Italic ~150 px, qora kontur 9 px — CY+140.
Eni: 1–2-qator maks 860 px, 3-qator maks 700 px (shrift avtomatik kichrayadi).
  python oblojka.py rasm.png "1-qator" "2-qator (sariq)" "3-qator" chiqish.png
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, CY = 1080, 1920, 1320   # TASDIQLANGAN joy (o'zgarmaydi)
BI = "/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf"
EBI = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBoldItalic.otf"
OSW = "/home/user/reels-montaj/shriftlar/Oswald/Oswald-VariableFont_wght.ttf"
OQ = (255, 255, 255)
QIZIL = (200, 22, 30)
TOQ = (8, 14, 36)


def F(y, o, wght=None):
    f = ImageFont.truetype(y, o)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def sig(y, t, o, maks, wght=None):
    while F(y, o, wght).getlength(t) > maks:
        o -= 2
    return F(y, o, wght)


def tayyor(yol):
    im = ImageOps.fit(ImageOps.exif_transpose(Image.open(yol)).convert("RGB"), (W, H), Image.LANCZOS,
                      centering=(0.5, 0.3)).convert("RGBA")
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip((y - 0.55) / 0.35, 0, 1) ** 1.2 * 0.85
    q = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    q.putalpha(Image.fromarray((np.broadcast_to(a, (H, W)) * 255).astype(np.uint8)))
    im.alpha_composite(q)
    return im


def oltin_matn(t, f, kontur=8):
    """Oltin-sariq vertikal gradientli matn, qora kontur bilan (kanal uslubi)."""
    l, tt, r, b = f.getbbox(t)
    w, h = r - l + 2 * kontur + 20, b - tt + 2 * kontur + 20
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((kontur + 10 - l, kontur + 10 - tt), t, font=f, fill=255)
    y = np.linspace(0, 1, h)[:, None, None]
    g = np.array([255, 236, 120]) * (1 - y) + np.array([238, 150, 20]) * y
    g = np.broadcast_to(g, (h, w, 3)).astype(np.uint8)
    rang = Image.fromarray(g).convert("RGBA")
    rang.putalpha(m)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(out).text((kontur + 10 - l, kontur + 10 - tt), t, font=f, fill=(0, 0, 0, 255),
                             stroke_width=kontur, stroke_fill=(10, 8, 4, 255))
    out.alpha_composite(rang)
    return out


def oq_matn(t, f, kontur=7, rang=OQ):
    l, tt, r, b = f.getbbox(t)
    w, h = r - l + 2 * kontur + 20, b - tt + 2 * kontur + 20
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(out).text((kontur + 10 - l, kontur + 10 - tt), t, font=f, fill=rang + (255,),
                             stroke_width=kontur, stroke_fill=(10, 10, 14, 255))
    return out


def qoy(im, s, cx, cy):
    im.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))


def oltin_ramka(d, box, r=26, qalin=8):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=r, fill=TOQ + (225,))
    for i, rang in enumerate(((255, 226, 130), (214, 160, 40), (255, 226, 130))):
        k = i * qalin / 3
        d.rounded_rectangle((x0 + k, y0 + k, x1 - k, y1 - k), radius=r, outline=rang + (255,), width=int(qalin / 3) + 1)


def lenta(d, cx, cy, w, h, rang=QIZIL):
    d.polygon([(cx - w / 2 + 16, cy - h / 2), (cx + w / 2 + 16, cy - h / 2), (cx + w / 2 - 16, cy + h / 2),
               (cx - w / 2 - 16, cy + h / 2)], fill=rang + (255,))




RAMKA = True   # 2026-12-07: matn ramka ichida (foydalanuvchi so'rovi)


def ramka(im):
    """To'q yarim shaffof panel + oq ingichka hoshiya + sariq burchaklar; ogohlantirish uchburchagi yuqori chiziq ustida."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    box = (70, CY - 260, W - 70, CY + 250)
    d.rounded_rectangle(box, radius=34, fill=(6, 8, 14, 150))
    d.rounded_rectangle(box, radius=34, outline=(255, 255, 255, 235), width=6)
    x0, y0, x1, y1 = box
    L, q = 90, 14
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx + sx * 20, cy, cx + sx * L, cy), fill=(250, 205, 30, 255), width=q)
        d.line((cx, cy + sy * 20, cx, cy + sy * L), fill=(250, 205, 30, 255), width=q)
    im.alpha_composite(lay)


def yasa(yol, q1, q2, q3, chiq):
    im = tayyor(yol)
    if RAMKA:
        ramka(im)
    d = ImageDraw.Draw(im)
    cx, ty = W / 2, CY - 300
    d.polygon([(cx, ty - 70), (cx + 78, ty + 62), (cx - 78, ty + 62)], fill=QIZIL + (255,),
              outline=(255, 255, 255, 255), width=6)
    d.rounded_rectangle((cx - 9, ty - 30, cx + 9, ty + 22), radius=6, fill=(255, 255, 255, 255))
    d.ellipse((cx - 10, ty + 32, cx + 10, ty + 52), fill=(255, 255, 255, 255))
    qoy(im, oq_matn(q1, sig(EBI, q1, 92, 860)), W / 2, CY - 150)
    f2 = sig(BI, q2, 132, 860)
    lenta(d, W / 2, CY - 18, f2.getlength(q2) + 90, 150, (250, 205, 30))
    qoy(im, oq_matn(q2, f2, 0, (14, 14, 18)), W / 2, CY - 22)
    qoy(im, oq_matn(q3, sig(BI, q3, 150, 700), 9), W / 2, CY + 140)
    im.convert("RGB").save(chiq, quality=95)


if __name__ == "__main__":
    yasa(*sys.argv[1:6])
