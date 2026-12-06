"""Obloshka v5 — shoxrux_kosim0v kanalining uslubida (foydalanuvchi namunasi):
qalin qiya (italic) harflar, oq + oltin-sariq gradient so'z, qizil lenta, oltin ramkali to'q panel, savol/undov belgisi.
Bu kanal brendi uslubi (foydalanuvchi talabi) — obloshka uchun; video ustidagi matn qoidasi (oq) bu yerga tegishli emas.
Matn bloki markazi y=1440 (3/4 balandlik). 1080x1920.
  python oblojka5.py rasm.png A|B|C chiqish.png"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, CY = 1080, 1920, 1440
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


def uslub_A(im):
    """Oltin ramkali panel: IMTIHONDAN (oq) / YIQILISHINGIZ (oltin, katta) / MUMKIN! (qizil lenta)."""
    d = ImageDraw.Draw(im)
    oltin_ramka(d, (110, CY - 215, 970, CY + 215))
    qoy(im, oq_matn("IMTIHONDAN", sig(BI, "IMTIHONDAN", 108, 760)), W / 2, CY - 120)
    qoy(im, oltin_matn("YIQILISHINGIZ", sig(BI, "YIQILISHINGIZ", 140, 790)), W / 2, CY + 5)
    f3 = sig(BI, "MUMKIN!", 96, 600)
    lenta(d, W / 2, CY + 140, f3.getlength("MUMKIN!") + 110, 112)
    qoy(im, oq_matn("MUMKIN!", f3, 0), W / 2, CY + 138)


def uslub_B(im):
    """Undov uchburchagi + qiya ikki rangli matn (kanaldagi 'Harbiy imtihonda shu xatoni qilmang!' uslubi)."""
    d = ImageDraw.Draw(im)
    cx, ty = W / 2, CY - 300
    d.polygon([(cx, ty - 70), (cx + 78, ty + 62), (cx - 78, ty + 62)], fill=QIZIL + (255,),
              outline=(255, 255, 255, 255), width=6)
    d.rounded_rectangle((cx - 9, ty - 30, cx + 9, ty + 22), radius=6, fill=(255, 255, 255, 255))
    d.ellipse((cx - 10, ty + 32, cx + 10, ty + 52), fill=(255, 255, 255, 255))
    qoy(im, oq_matn("Jismoniy imtihonda", sig(EBI, "Jismoniy imtihonda", 92, 860)), W / 2, CY - 150)
    f2 = sig(BI, "yiqilishingiz", 132, 860)
    lenta(d, W / 2, CY - 18, f2.getlength("yiqilishingiz") + 90, 150, (250, 205, 30))
    qoy(im, oq_matn("yiqilishingiz", f2, 0, (14, 14, 18)), W / 2, CY - 22)
    qoy(im, oq_matn("mumkin!", sig(BI, "mumkin!", 150, 700), 9), W / 2, CY + 140)


def uslub_C(im):
    """Panelsiz, siqiq (condensed) uch qator + o'ngda katta qizil savol belgisi (kanaldagi 'Nega DXXga kirish...?' uslubi)."""
    x = 500
    qoy(im, oq_matn("TURNIK ZO‘R BO‘LSA HAM", sig(OSW, "TURNIK ZO‘R BO‘LSA HAM", 92, 700, 700)), x, CY - 140)
    qoy(im, oltin_matn("IMTIHONDAN", sig(OSW, "IMTIHONDAN", 190, 700, 700), 9), x, CY + 5)
    qoy(im, oq_matn("YIQILASIZMI?", sig(OSW, "YIQILASIZMI?", 120, 700, 700)), x, CY + 150)
    qoy(im, oq_matn("?", F(BI, 330), 10, (214, 30, 40)), 905, CY + 10)


def yasa(yol, uslub, chiq):
    im = tayyor(yol)
    {"A": uslub_A, "B": uslub_B, "C": uslub_C}[uslub](im)
    im.convert("RGB").save(chiq, quality=95)


if __name__ == "__main__":
    yasa(sys.argv[1], sys.argv[2], sys.argv[3])
