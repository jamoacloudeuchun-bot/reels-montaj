"""Obloshka v3 (1080x1920): matn RAMKA ichida, pastki yarmining o'rtasidan biroz yuqorida (blok markazi y=1340).
Fon: ChatGPT'da yasalgan yangi rasm (boshqa joy, boshqa kiyim, emotsiya). Matn oq; ramka oq, burchak belgilari qizil.
  python oblojka3.py rasm.png chiqish.png [yuz_y]"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1920
QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
QIZIL = (214, 32, 40, 255)
OQ = (255, 255, 255, 255)
CY = 1340


def sig(yol, t, o, maks):
    while ImageFont.truetype(yol, o).getlength(t) > maks:
        o -= 2
    return ImageFont.truetype(yol, o)


def fon(yol):
    im = ImageOps.exif_transpose(Image.open(yol)).convert("RGB")
    return ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, 0.35)).convert("RGBA")


def yasa(kirish, chiq):
    im = fon(kirish) if kirish != "-" else Image.new("RGBA", (W, H), (40, 44, 40, 255))
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip((y - 0.50) / 0.50, 0, 1) ** 1.2 * 0.75
    q = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    q.putalpha(Image.fromarray((np.broadcast_to(a, (H, W)) * 255).astype(np.uint8)))
    im.alpha_composite(q)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, x1 = 150, 930
    y0, y1 = CY - 190, CY + 190
    d.rectangle((x0, y0, x1, y1), fill=(10, 12, 16, 170))
    d.rectangle((x0, y0, x1, y1), outline=OQ, width=6)
    L = 70                                    # qizil burchak belgilari
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx, cy, cx + sx * L, cy), fill=QIZIL, width=14)
        d.line((cx, cy, cx, cy + sy * L), fill=QIZIL, width=14)
    f1 = sig(BOLD, "EHTIYOT BO‘LING:", 62, 660)
    f2 = sig(QORA, "IMTIHONDAN", 140, 700)
    f3 = sig(QORA, "YIQILISHINGIZ MUMKIN", 70, 700)
    d.text((W / 2, CY - 110), "EHTIYOT BO‘LING:", font=f1, fill=OQ, anchor="mm")
    d.text((W / 2, CY + 5), "IMTIHONDAN", font=f2, fill=OQ, anchor="mm")
    d.text((W / 2, CY + 118), "YIQILISHINGIZ MUMKIN", font=f3, fill=OQ, anchor="mm")
    im.alpha_composite(lay)
    im.convert("RGB").save(chiq, quality=95)


if __name__ == "__main__":
    yasa(sys.argv[1], sys.argv[2])
