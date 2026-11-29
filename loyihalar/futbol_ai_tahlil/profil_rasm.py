"""'Futbol AI tahlil' Instagram profili uchun 5 ta avatar (1080x1080, aylana kesimga mos).
Grafika: real_alaves/grafika.py (To'pchi, to'p, stadion). Matn oq/qora, minimal (kichik o'lchamda o'qilsin)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real_alaves"))
import grafika as g  # noqa: E402

N = 1080
QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
OUT = Path(__file__).parent / "profil"


def gradient(c1, c2, radial=False):
    y, x = np.mgrid[0:N, 0:N] / N
    k = np.sqrt((x - 0.5) ** 2 + (y - 0.45) ** 2) / 0.72 if radial else y
    k = np.clip(k, 0, 1)[..., None]
    a = np.array(c1) * (1 - k) + np.array(c2) * k
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")


def matn(im, xy, t, o, fill=(255, 255, 255, 255), stroke=0, sf=(0, 0, 0, 255)):
    d = ImageDraw.Draw(im)
    d.text(xy, t, font=ImageFont.truetype(QORA, o), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sf)


def ai_nishon(im, cx, cy, r):
    d = ImageDraw.Draw(im)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 205, 40, 255), outline=(12, 14, 24, 255), width=max(4, r // 9))
    matn(im, (cx, cy + r * 0.04), "AI", int(r * 0.95), fill=(12, 14, 24, 255))


def aylana_korinish(im):
    """Instagramdagi ko'rinish (aylana) — tekshirish uchun."""
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).ellipse((0, 0, N - 1, N - 1), fill=255)
    o = Image.new("RGBA", (N, N), (255, 255, 255, 255))
    o.paste(im, (0, 0), m)
    return o


# 1 — To'pchi yuzi, yashil maydon fonida + AI nishoni
v1 = gradient((70, 175, 90), (20, 90, 40), radial=True)
t = g.topchi("salom", "A", False, 1150)
v1.alpha_composite(t, ((N - t.width) // 2 + 20, 40))
ai_nishon(v1, 800, 300, 120)

# 2 — Katta to'p + AI nishoni, to'q ko'k
v2 = gradient((20, 40, 110), (4, 8, 30), radial=True)
b = g.top(680)
v2.alpha_composite(b, ((N - 680) // 2, (N - 680) // 2))
ai_nishon(v2, 760, 760, 150)

# 3 — Matnli: "FUTBOL" / to'p / "AI TAHLIL"
v3 = gradient((10, 18, 48), (2, 4, 16))
matn(v3, (N // 2, 300), "FUTBOL", 175)
b = g.top(300)
v3.alpha_composite(b, ((N - 300) // 2, 400))
matn(v3, (N // 2, 830), "AI TAHLIL", 130, fill=(250, 205, 40, 255))

# 4 — Taktika taxtasi: maydon chiziqlari, to'p, ko'tarilgan "tahlil" chizig'i
v4 = gradient((40, 140, 62), (28, 110, 48))
d = ImageDraw.Draw(v4)
w = (255, 255, 255, 230)
d.rectangle((150, 150, 930, 930), outline=w, width=10)
d.line((150, 540, 930, 540), fill=w, width=10)
d.ellipse((440, 440, 640, 640), outline=w, width=10)
d.rectangle((370, 150, 710, 290), outline=w, width=10)
d.rectangle((370, 790, 710, 930), outline=w, width=10)
pts = [(220, 820), (380, 700), (520, 760), (680, 520), (860, 330)]
d.line(pts, fill=(250, 205, 40, 255), width=26, joint="curve")
for p in pts:
    d.ellipse((p[0] - 26, p[1] - 26, p[0] + 26, p[1] + 26), fill=(250, 205, 40, 255), outline=(12, 14, 24, 255), width=6)
b = g.top(200)
v4.alpha_composite(b, (860 - 100, 330 - 100 - 110))
ai_nishon(v4, 300, 300, 110)

# 5 — Stadion foni, oldinda To'pchi (hayron), AI nishoni
st = g.stadion_fon(1).crop((0, 120, 1080, 1200)).resize((N, N))
v5 = st.copy()
t = g.topchi("korsat", "O", False, 900)
v5.alpha_composite(t, ((N - t.width) // 2 - 30, N - 900 + 60))
ai_nishon(v5, 820, 270, 115)

for i, v in enumerate((v1, v2, v3, v4, v5), 1):
    v.convert("RGB").save(OUT / f"profil_{i}.png")
    aylana_korinish(v).convert("RGB").save(OUT / f"profil_{i}_aylana.png")
# taqqoslash varag'i: aylana ko'rinish + kichik (110 px) ko'rinish
var = Image.new("RGB", (5 * 420 + 60, 620), (245, 245, 245))
dd = ImageDraw.Draw(var)
for i in range(5):
    a = Image.open(OUT / f"profil_{i + 1}_aylana.png")
    var.paste(a.resize((400, 400), Image.LANCZOS), (20 + i * 420, 20))
    var.paste(a.resize((110, 110), Image.LANCZOS), (165 + i * 420, 450))
    dd.text((220 + i * 420, 590), f"{i + 1}", fill=(0, 0, 0), anchor="mm",
            font=ImageFont.truetype(QORA, 36))
var.save(OUT / "profil_variantlar.png")
print("ok")
