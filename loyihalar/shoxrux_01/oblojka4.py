"""Obloshka v4 — 3 xil tipografik uslub, matn bloki markazi y=1440 (3/4 balandlik). Harflar oq (CLAUDE.md),
rang faqat fon shakllarida. Soyasiz; o'qilish uchun pastdan qoraytirish.
  python oblojka4.py rasm.png A|B|C chiqish.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, CY = 1080, 1920, 1440
QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
OQ = (255, 255, 255, 255)
QIZIL = (220, 30, 40, 255)
SARIQ = (250, 196, 0, 255)
T1, T2, T3 = "EHTIYOT BO‘LING:", "IMTIHONDAN", "YIQILISHINGIZ MUMKIN"


def F(y, o):
    return ImageFont.truetype(y, o)


def sig(y, t, o, maks):
    while F(y, o).getlength(t) > maks:
        o -= 2
    return F(y, o)


def tayyor(yol, qora=0.85):
    im = ImageOps.fit(ImageOps.exif_transpose(Image.open(yol)).convert("RGB"), (W, H), Image.LANCZOS,
                      centering=(0.5, 0.3)).convert("RGBA")
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip((y - 0.52) / 0.40, 0, 1) ** 1.3 * qora
    q = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    q.putalpha(Image.fromarray((np.broadcast_to(a, (H, W)) * 255).astype(np.uint8)))
    im.alpha_composite(q)
    return im


def uslub_A(d):
    """Lenta: yuqorida ikki yon chiziqli kichik sarlavha, o'rtada ulkan IMTIHONDAN, pastda qiya qizil lenta."""
    f1 = F(BOLD, 46)
    w1 = f1.getlength(T1)
    d.text((W / 2, CY - 150), T1, font=f1, fill=OQ, anchor="mm")
    for s in (-1, 1):
        x = W / 2 + s * (w1 / 2 + 26)
        d.line((x, CY - 150, x + s * 90, CY - 150), fill=QIZIL, width=6)
    f2 = sig(QORA, T2, 176, 940)
    d.text((W / 2, CY - 30), T2, font=f2, fill=OQ, anchor="mm")
    f3 = sig(QORA, T3, 74, 800)
    w3 = f3.getlength(T3) + 70
    d.polygon([(W / 2 - w3 / 2 + 18, CY + 70), (W / 2 + w3 / 2 + 18, CY + 70),
               (W / 2 + w3 / 2 - 18, CY + 165), (W / 2 - w3 / 2 - 18, CY + 165)], fill=QIZIL)
    d.text((W / 2, CY + 118), T3, font=f3, fill=OQ, anchor="mm")


def uslub_B(d, lay):
    """Ogohlantirish lentasi: tepada va pastda sariq-qora diagonal chiziqli tasma, o'rtada qora blok."""
    x0, x1 = 120, 960
    y0, y1 = CY - 175, CY + 175
    d.rectangle((x0, y0, x1, y1), fill=(12, 12, 14, 235))
    for yy in (y0 - 34, y1):
        band = Image.new("RGBA", (x1 - x0, 34), SARIQ)
        bd = ImageDraw.Draw(band)
        for k in range(-40, x1 - x0 + 40, 46):
            bd.polygon([(k, 0), (k + 22, 0), (k - 12, 34), (k - 34, 34)], fill=(15, 15, 15, 255))
        lay.alpha_composite(band, (x0, yy))
    f1 = sig(BOLD, "⚠ " + T1, 50, 700)
    d.text((W / 2, CY - 110), T1, font=F(BOLD, 50), fill=OQ, anchor="mm")
    f2 = sig(QORA, T2, 150, 780)
    d.text((W / 2, CY + 5), T2, font=f2, fill=OQ, anchor="mm")
    f3 = sig(QORA, T3, 66, 760)
    d.text((W / 2, CY + 115), T3, font=f3, fill=OQ, anchor="mm")


def uslub_C(d):
    """Kino-titr: chap tomonda qalin qizil vertikal chiziq, chapga tekislangan 3 qator, o'rta qator ulkan."""
    x = 170
    d.rectangle((x - 40, CY - 175, x - 22, CY + 170), fill=QIZIL)
    d.text((x, CY - 150), T1, font=F(BOLD, 52), fill=OQ, anchor="lm")
    f2 = sig(QORA, T2, 170, 760)
    d.text((x - 6, CY - 25), T2, font=f2, fill=OQ, anchor="lm")
    f3 = sig(QORA, T3, 76, 760)
    d.text((x, CY + 110), T3, font=f3, fill=OQ, anchor="lm")
    d.line((x, CY + 160, x + 220, CY + 160), fill=OQ, width=6)


def yasa(yol, uslub, chiq):
    im = tayyor(yol)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    {"A": lambda: uslub_A(d), "B": lambda: uslub_B(d, lay), "C": lambda: uslub_C(d)}[uslub]()
    im.alpha_composite(lay)
    im.convert("RGB").save(chiq, quality=95)


if __name__ == "__main__":
    yasa(sys.argv[1], sys.argv[2], sys.argv[3])
