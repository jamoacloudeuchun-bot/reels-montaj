"""Instagram obloshka (1080x1920). Kadr: akaning yuzi (asl kamera rangi, rang berilmaydi).
Matn 3/4 balandlikda (y ~1440), markazda, oq (CLAUDE.md), soyasiz; o'qilishi uchun pastdan qoraytirish.
Instagram profil setkasi 3:4 (y 240–1680) ichida qoladi.
  python oblojka.py "1-QATOR" "2-QATOR" chiqish.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

KADR = "kesh/obl/s11.6.png"
SHRIFT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
W, H = 1080, 1920

def yasa(q1, q2, chiq):
    im = Image.open(KADR).convert("RGB").resize((W, H), Image.LANCZOS)
    # yuz yuqoriroq va kattaroq ko'rinishi uchun 115% zoom (yuz atrofida)
    k = 1.15
    cw, ch = W / k, H / k
    im = im.resize((W, H), Image.LANCZOS, box=(W / 2 - cw / 2, 380 - 380 / k, W / 2 + cw / 2, 380 - 380 / k + ch))
    im = im.convert("RGBA")
    y = np.linspace(0, 1, H)[:, None]
    a = (np.clip((y - 0.50) / 0.50, 0, 1) ** 1.2 * 0.80 * 255).astype(np.uint8)
    q = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    q.putalpha(Image.fromarray(np.broadcast_to(a, (H, W)).copy()))
    im.alpha_composite(q)
    d = ImageDraw.Draw(im)
    def sig(t, o, maks=900):
        while ImageFont.truetype(SHRIFT, o).getlength(t) > maks:
            o -= 4
        return ImageFont.truetype(SHRIFT, o)
    f1, f2 = sig(q1, 118), sig(q2, 96)
    d.text((W / 2, 1390), q1, font=f1, fill=(255, 255, 255), anchor="mm")
    d.text((W / 2, 1515), q2, font=f2, fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle((W / 2 - 70, 1590, W / 2 + 70, 1600), radius=5, fill=(255, 255, 255))
    im.convert("RGB").save(chiq, quality=95)

if __name__ == "__main__":
    yasa(sys.argv[1], sys.argv[2], sys.argv[3])
