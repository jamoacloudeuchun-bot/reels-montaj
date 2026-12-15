"""ProHome aksiya posti (1080x1350) — vektor chizma, 2x supersampling.
Asosiy urg'u: 50+ maishiy texnika (markazda), iPhone 17 Pro va Umra (Makka + samolyot) kartalari.
Ishlatish: python post.py  ->  natija/prohome_post.png
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2
W, H = 1080, 1350
FONT = 'kesh/Montserrat.ttf'
SARIQ = (255, 214, 48)
OQ = (255, 255, 255)
random.seed(7)


def P(v):
    return int(round(v * S))


def font(px, w=900):
    f = ImageFont.truetype(FONT, P(px))
    f.set_variation_by_axes([w])
    return f


def gradient(w, h, c1, c2, vertical=True):
    t = np.linspace(0, 1, h if vertical else w)
    c1, c2 = np.array(c1, float), np.array(c2, float)
    col = c1[None, :] * (1 - t[:, None]) + c2[None, :] * t[:, None]
    if vertical:
        arr = np.repeat(col[:, None, :], w, axis=1)
    else:
        arr = np.repeat(col[None, :, :], h, axis=0)
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.full(arr.shape[:2] + (1,), 255.)], axis=2)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')


def radial(w, h, cx, cy, r, c, a0, a1=0, power=1.6):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    k = np.clip(1 - d, 0, 1) ** power
    a = a1 + (a0 - a1) * k
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = c
    arr[..., 3] = (a * 255).clip(0, 255)
    return Image.fromarray(arr, 'RGBA')


def maska_shakl(size, fn):
    m = Image.new('L', size, 0)
    fn(ImageDraw.Draw(m))
    return m


def quy(base, layer, mask, xy=(0, 0)):
    """layer'ni mask orqali base ustiga alpha bilan qo'yish."""
    tmp = Image.new('RGBA', base.size, (0, 0, 0, 0))
    l = layer.copy()
    a = np.array(l.split()[3], float) * np.array(mask, float) / 255
    l.putalpha(Image.fromarray(a.astype(np.uint8)))
    tmp.paste(l, xy)
    base.alpha_composite(tmp)


def grad_rrect(base, box, r, c1, c2, vertical=True):
    x0, y0, x1, y1 = [P(v) for v in box]
    w, h = x1 - x0, y1 - y0
    g = gradient(w, h, c1, c2, vertical)
    m = maska_shakl((w, h), lambda d: d.rounded_rectangle((0, 0, w - 1, h - 1), P(r), fill=255))
    quy(base, g, m, (x0, y0))


def matn(d, xy, s, f, fill, anchor='mm', stroke=0, stroke_fill=None):
    d.text((P(xy[0]), P(xy[1])), s, font=f, fill=fill, anchor=anchor,
           stroke_width=P(stroke) if stroke else 0, stroke_fill=stroke_fill)


# ---------------------------------------------------------------- fon
def fon():
    img = gradient(P(W), P(H), (10, 70, 36), (4, 34, 18))
    img.alpha_composite(radial(P(W), P(H), P(540), P(600), P(700), (60, 170, 90), 0.55))
    # nurlar
    nur = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(nur)
    cx, cy = P(540), P(600)
    n = 28
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = a0 + math.pi / n * 0.85
        R = P(1800)
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=(180, 255, 200, 16))
    img.alpha_composite(nur)
    img.alpha_composite(radial(P(W), P(H), P(540), P(600), P(1000), (0, 0, 0), 0, 0.45, 1.0))
    return img


def konfetti(img, n=70, zona=None):
    d = ImageDraw.Draw(img)
    ranglar = [SARIQ, (255, 255, 255), (60, 220, 120), (255, 120, 60), (255, 180, 40)]
    for _ in range(n):
        x, y = random.uniform(10, W - 10), random.uniform(10, H - 10)
        if zona and any(a <= x <= c and b <= y <= e for a, b, c, e in zona):
            continue
        w, h = random.uniform(8, 16), random.uniform(4, 7)
        ang = random.uniform(0, math.pi)
        c = random.choice(ranglar) + (random.randint(150, 235),)
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = sx * w / 2, sy * h / 2
            pts.append((P(x + px * math.cos(ang) - py * math.sin(ang)),
                        P(y + px * math.sin(ang) + py * math.cos(ang))))
        d.polygon(pts, fill=c)


def yulduzcha(img, x, y, r, a=255):
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.22
        ang = math.pi / 4 * i - math.pi / 2
        pts.append((P(x + rr * math.cos(ang)), P(y + rr * math.sin(ang))))
    img.alpha_composite(radial(img.size[0], img.size[1], P(x), P(y), P(r * 1.4), (255, 240, 170), 0.5))
    d.polygon(pts, fill=(255, 248, 200, a))


# ---------------------------------------------------------------- texnika
def muzlatgich(img, x, y, w, h):
    yon = w * 0.14
    d = ImageDraw.Draw(img)
    # yon tomoni (3D)
    d.polygon([(P(x + w - 8), P(y + 6)), (P(x + w + yon), P(y + 22)), (P(x + w + yon), P(y + h - 4)),
               (P(x + w - 8), P(y + h))], fill=(140, 152, 164))
    grad_rrect(img, (x, y, x + w, y + h), 18, (248, 251, 253), (196, 206, 214), vertical=False)
    d = ImageDraw.Draw(img)
    ajr = y + h * 0.36
    d.line([(P(x + 6), P(ajr)), (P(x + w - 6), P(ajr))], fill=(150, 162, 174), width=P(4))
    # tutqichlar
    for y0, y1 in ((ajr - h * 0.25, ajr - h * 0.06), (ajr + h * 0.06, ajr + h * 0.39)):
        d.rounded_rectangle((P(x + w * 0.11), P(y0), P(x + w * 0.17), P(y1)), P(w * 0.03), fill=(110, 122, 134))
    # yaltiroq chiziq
    hl = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).polygon([(P(x + w * 0.55), P(y + 4)), (P(x + w * 0.72), P(y + 4)),
                                (P(x + w * 0.42), P(y + h - 4)), (P(x + w * 0.25), P(y + h - 4))],
                               fill=(255, 255, 255, 60))
    m = maska_shakl(img.size, lambda dd: dd.rounded_rectangle((P(x), P(y), P(x + w), P(y + h)), P(18), fill=255))
    quy(img, hl, m)
    # displey
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((P(x + w - 70), P(ajr + 30), P(x + w - 24), P(ajr + 58)), P(5), fill=(30, 40, 50))
    d.text((P(x + w - 47), P(ajr + 44)), '-18°', font=font(13, 700), fill=(120, 220, 255), anchor='mm')


def televizor(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    cx = x + w / 2
    # oyoq
    d.polygon([(P(cx - 30), P(y + h)), (P(cx + 30), P(y + h)), (P(cx + 50), P(y + h + 46)),
               (P(cx - 50), P(y + h + 46))], fill=(40, 44, 50))
    d.rounded_rectangle((P(cx - 110), P(y + h + 40), P(cx + 110), P(y + h + 52)), P(6), fill=(30, 33, 38))
    d.rounded_rectangle((P(x), P(y), P(x + w), P(y + h)), P(12), fill=(18, 20, 24))
    sx0, sy0, sx1, sy1 = x + 10, y + 10, x + w - 10, y + h - 10
    sw, sh = P(sx1 - sx0), P(sy1 - sy0)
    ekran = gradient(sw, sh, (20, 120, 220), (120, 40, 200), vertical=False)
    ekran.alpha_composite(radial(sw, sh, sw * 0.3, sh * 0.35, sw * 0.5, (255, 200, 60), 0.85))
    ekran.alpha_composite(radial(sw, sh, sw * 0.78, sh * 0.7, sw * 0.45, (40, 230, 150), 0.7))
    # tog' siluetlari (manzara)
    eq = Image.new('RGBA', ekran.size, (0, 0, 0, 0))
    em = ImageDraw.Draw(eq)
    em.polygon([(0, sh), (0, sh * 0.72), (sw * 0.22, sh * 0.5), (sw * 0.42, sh * 0.7), (sw * 0.62, sh * 0.42),
                (sw * 0.85, sh * 0.66), (sw, sh * 0.55), (sw, sh)], fill=(10, 30, 60, 230))
    em.polygon([(0, sh), (0, sh * 0.86), (sw * 0.3, sh * 0.74), (sw * 0.55, sh * 0.86), (sw * 0.8, sh * 0.78),
                (sw, sh * 0.85), (sw, sh)], fill=(5, 15, 35, 255))
    ekran.alpha_composite(eq)
    eq = Image.new('RGBA', ekran.size, (0, 0, 0, 0))
    ImageDraw.Draw(eq).polygon([(sw * 0.55, 0), (sw * 0.68, 0), (sw * 0.36, sh), (sw * 0.23, sh)], fill=(255, 255, 255, 28))
    ekran.alpha_composite(eq)
    m = maska_shakl((sw, sh), lambda dd: dd.rounded_rectangle((0, 0, sw - 1, sh - 1), P(4), fill=255))
    quy(img, ekran, m, (P(sx0), P(sy0)))


def kir_mashina(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    yon = w * 0.12
    d.polygon([(P(x + w - 8), P(y + 6)), (P(x + w + yon), P(y + 20)), (P(x + w + yon), P(y + h - 4)),
               (P(x + w - 8), P(y + h))], fill=(150, 160, 170))
    grad_rrect(img, (x, y, x + w, y + h), 16, (252, 253, 255), (205, 213, 220), vertical=False)
    d = ImageDraw.Draw(img)
    d.line([(P(x + 6), P(y + 52)), (P(x + w - 6), P(y + 52))], fill=(170, 180, 190), width=P(3))
    d.rounded_rectangle((P(x + 18), P(y + 16), P(x + 90), P(y + 38)), P(5), fill=(205, 214, 222))
    d.rounded_rectangle((P(x + w - 110), P(y + 15), P(x + w - 70), P(y + 39)), P(4), fill=(30, 40, 50))
    d.ellipse((P(x + w - 52), P(y + 12), P(x + w - 22), P(y + 42)), fill=(180, 190, 200), outline=(130, 140, 150), width=P(2))
    cx, cy, r = x + w / 2, y + 52 + (h - 52) / 2 + 2, min(w, h - 52) * 0.40
    d.ellipse((P(cx - r - 12), P(cy - r - 12), P(cx + r + 12), P(cy + r + 12)), fill=(160, 170, 182))
    d.ellipse((P(cx - r - 6), P(cy - r - 6), P(cx + r + 6), P(cy + r + 6)), fill=(225, 230, 236))
    # oyna + suv
    R = P(r)
    oy = gradient(2 * R, 2 * R, (30, 50, 80), (20, 90, 160))
    oq_ = Image.new('RGBA', oy.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(oq_)
    od.rectangle((0, int(R * 1.1), 2 * R, 2 * R), fill=(40, 150, 230, 230))
    for _ in range(14):
        bx, by, br = random.uniform(0.3, 1.7) * R, random.uniform(1.15, 1.85) * R, random.uniform(3, 8) * S * r / 80
        od.ellipse((bx - br, by - br, bx + br, by + br), outline=(220, 245, 255, 200), width=S)
    od.polygon([(R * 0.5, R * 0.2), (R * 0.9, R * 0.1), (R * 0.35, R * 1.2), (R * 0.15, R * 0.9)], fill=(255, 255, 255, 50))
    oy.alpha_composite(oq_)
    m = maska_shakl((2 * R, 2 * R), lambda dd: dd.ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255))
    quy(img, oy, m, (P(cx) - R, P(cy) - R))


def sovga(img, x, y, w, h, rang, lenta=SARIQ, egik=0):
    lay = Image.new('RGBA', (P(w + 80), P(h + 80)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ox, oy = P(40), P(40)
    q = P(h * 0.26)
    d.rectangle((ox + P(6), oy + q, ox + P(w - 6), oy + P(h)), fill=rang)
    qor = tuple(max(0, c - 45) for c in rang)
    d.rectangle((ox + P(w * 0.62), oy + q, ox + P(w - 6), oy + P(h)), fill=qor + (255,))
    d.rectangle((ox, oy + P(h * 0.08), ox + P(w), oy + q + P(4)), fill=tuple(min(255, c + 25) for c in rang))
    lw = P(w * 0.16)
    cx = ox + P(w / 2)
    d.rectangle((cx - lw // 2, oy + P(h * 0.08), cx + lw // 2, oy + P(h)), fill=lenta)
    # bant: ikki halqa (chap va o'ng), markazda tugun
    ky = oy + P(h * 0.07)
    bw, bh = P(w * 0.22), P(h * 0.13)
    for sgn in (-1, 1):
        L = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(L)
        x0 = cx if sgn > 0 else cx - 2 * bw
        ld.ellipse((x0, ky - bh, x0 + 2 * bw, ky + bh), fill=lenta)
        ix, iy = max(2, int(bw * 0.30)), max(2, int(bh * 0.45))
        ld.ellipse((x0 + ix, ky - bh + iy, x0 + 2 * bw - ix, ky + bh - iy), fill=(0, 0, 0, 0))
        L = L.rotate(18 * sgn, center=(cx, ky), resample=Image.BICUBIC)
        lay.alpha_composite(L)
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - P(11), ky - P(11), cx + P(11), ky + P(11)), fill=lenta)
    if egik:
        lay = lay.rotate(egik, resample=Image.BICUBIC, expand=False)
    img.alpha_composite(lay, (P(x - 40), P(y - 40)))


# ---------------------------------------------------------------- iPhone
def iphone(img, cx, cy, w, h, burchak):
    lw, lh = P(w + 60), P(h + 60)
    lay = Image.new('RGBA', (lw, lh), (0, 0, 0, 0))
    ox, oy = P(30), P(30)
    g = gradient(P(w), P(h), (255, 150, 60), (225, 85, 15), vertical=False)
    m = maska_shakl((P(w), P(h)), lambda d: d.rounded_rectangle((0, 0, P(w) - 1, P(h) - 1), P(w * 0.16), fill=255))
    quy(lay, g, m, (ox, oy))
    d = ImageDraw.Draw(lay)
    # kamera platosi (butun eni bo'ylab)
    ph = h * 0.30
    d.rounded_rectangle((ox + P(4), oy + P(4), ox + P(w - 4), oy + P(ph)), P(w * 0.14), fill=(255, 140, 50))
    d.rounded_rectangle((ox + P(4), oy + P(ph - 8), ox + P(w - 4), oy + P(ph)), P(3), fill=(230, 100, 25))
    lr = w * 0.13
    for lx, ly in ((0.22, 0.09), (0.22, 0.22), (0.44, 0.155)):
        x0, y0 = ox + P(w * lx), oy + P(h * ly)
        d.ellipse((x0 - P(lr), y0 - P(lr), x0 + P(lr), y0 + P(lr)), fill=(200, 80, 20))
        d.ellipse((x0 - P(lr * 0.8), y0 - P(lr * 0.8), x0 + P(lr * 0.8), y0 + P(lr * 0.8)), fill=(25, 25, 30))
        d.ellipse((x0 - P(lr * 0.45), y0 - P(lr * 0.45), x0 + P(lr * 0.45), y0 + P(lr * 0.45)), fill=(45, 55, 90))
        d.ellipse((x0 - P(lr * 0.42), y0 - P(lr * 0.42), x0 - P(lr * 0.1), y0 - P(lr * 0.1)), fill=(200, 210, 255, 160))
    for fx, fy, fr in ((0.80, 0.09, 0.06), (0.80, 0.22, 0.04)):
        x0, y0 = ox + P(w * fx), oy + P(h * fy)
        d.ellipse((x0 - P(w * fr), y0 - P(w * fr), x0 + P(w * fr), y0 + P(w * fr)), fill=(250, 235, 200))
    # logo o'rni (oddiy doira) va yaltiroq
    hl = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).polygon([(ox + P(w * 0.6), oy), (ox + P(w * 0.85), oy), (ox + P(w * 0.25), oy + P(h)),
                                (ox, oy + P(h)), (ox, oy + P(h * 0.9))], fill=(255, 255, 255, 40))
    mm = Image.new('L', lay.size, 0)
    mm.paste(m, (ox, oy))
    quy(lay, hl, mm)
    lay = lay.rotate(burchak, resample=Image.BICUBIC)
    img.alpha_composite(lay, (P(cx) - lw // 2, P(cy) - lh // 2))


# ---------------------------------------------------------------- Makka
def makka(w, h):
    """Kartaga Makka manzarasi: shom osmoni, Masjidul Harom minoralari, soat minorasi, Ka'ba, samolyot."""
    pw, ph = P(w), P(h)
    img = gradient(pw, ph, (22, 30, 78), (255, 150, 60))
    img.alpha_composite(radial(pw, ph, pw * 0.5, ph * 0.78, pw * 0.6, (255, 210, 120), 0.9))
    d = ImageDraw.Draw(img)
    # yulduzlar
    for _ in range(25):
        sx, sy = random.uniform(0, pw), random.uniform(0, ph * 0.35)
        d.ellipse((sx, sy, sx + S * 1.6, sy + S * 1.6), fill=(255, 255, 255, random.randint(120, 230)))
    sil = (24, 26, 44)
    gx = ph * 0.80  # yer chizig'i
    # soat minorasi (o'ng tomonda)
    tx = pw * 0.80
    tw = pw * 0.11
    d.rectangle((tx - tw * 1.3, gx - ph * 0.20, tx + tw * 1.3, gx), fill=sil)
    d.rectangle((tx - tw * 0.85, gx - ph * 0.50, tx + tw * 0.85, gx), fill=sil)
    d.rectangle((tx - tw * 0.62, gx - ph * 0.66, tx + tw * 0.62, gx - ph * 0.48), fill=sil)
    cr = tw * 0.5
    ccy = gx - ph * 0.575
    d.ellipse((tx - cr, ccy - cr, tx + cr, ccy + cr), fill=(255, 245, 210))
    d.line([(tx, ccy), (tx, ccy - cr * 0.7)], fill=sil, width=S * 2)
    d.line([(tx, ccy), (tx + cr * 0.5, ccy)], fill=sil, width=S * 2)
    d.polygon([(tx - tw * 0.42, gx - ph * 0.66), (tx + tw * 0.42, gx - ph * 0.66), (tx, gx - ph * 0.80)], fill=sil)
    d.line([(tx, gx - ph * 0.80), (tx, gx - ph * 0.92)], fill=sil, width=S * 3)
    d.ellipse((tx - S * 4, gx - ph * 0.935 - S * 4, tx + S * 4, gx - ph * 0.935 + S * 4), fill=(255, 220, 120))
    # minoralar
    for mx, mh in ((0.07, 0.48), (0.20, 0.55), (0.34, 0.45), (0.62, 0.42)):
        x0 = pw * mx
        mw = pw * 0.022
        d.rectangle((x0 - mw, gx - ph * mh, x0 + mw, gx), fill=sil)
        d.rectangle((x0 - mw * 1.6, gx - ph * mh * 0.62, x0 + mw * 1.6, gx - ph * mh * 0.58), fill=sil)
        d.polygon([(x0 - mw, gx - ph * mh), (x0 + mw, gx - ph * mh), (x0, gx - ph * mh - ph * 0.08)], fill=sil)
        d.ellipse((x0 - S * 2.2, gx - ph * mh - ph * 0.10, x0 + S * 2.2, gx - ph * mh - ph * 0.08 + S), fill=(255, 220, 120))
    # masjid ravoqlari
    d.rectangle((0, gx - ph * 0.12, pw, ph), fill=sil)
    aw = pw / 18
    for i in range(18):
        ax = i * aw + aw * 0.2
        d.rounded_rectangle((ax, gx - ph * 0.085, ax + aw * 0.6, gx - ph * 0.01), aw * 0.3, fill=(255, 200, 110))
    # hovli
    d.rectangle((0, gx, pw, ph), fill=(240, 228, 205))
    img.alpha_composite(radial(pw, ph, pw * 0.42, gx + ph * 0.08, pw * 0.35, (255, 255, 255), 0.7))
    # Ka'ba (perspektiv)
    kx, ky = pw * 0.42, gx + ph * 0.13
    kw, kh, ks = pw * 0.15, ph * 0.26, pw * 0.06
    d = ImageDraw.Draw(img)
    d.polygon([(kx - kw / 2, ky - kh), (kx + kw / 2, ky - kh), (kx + kw / 2, ky), (kx - kw / 2, ky)], fill=(14, 14, 16))
    d.polygon([(kx + kw / 2, ky - kh), (kx + kw / 2 + ks, ky - kh - ks * 0.45), (kx + kw / 2 + ks, ky - ks * 0.45),
               (kx + kw / 2, ky)], fill=(30, 30, 34))
    d.polygon([(kx - kw / 2, ky - kh), (kx + kw / 2, ky - kh), (kx + kw / 2 + ks, ky - kh - ks * 0.45),
               (kx - kw / 2 + ks, ky - kh - ks * 0.45)], fill=(40, 40, 44))
    by = ky - kh * 0.72
    bh = kh * 0.08
    d.polygon([(kx - kw / 2, by), (kx + kw / 2, by), (kx + kw / 2, by + bh), (kx - kw / 2, by + bh)], fill=(222, 178, 70))
    d.polygon([(kx + kw / 2, by), (kx + kw / 2 + ks, by - ks * 0.45), (kx + kw / 2 + ks, by - ks * 0.45 + bh),
               (kx + kw / 2, by + bh)], fill=(190, 148, 55))
    d.rectangle((kx + kw * 0.12, ky - kh * 0.42, kx + kw * 0.3, ky - kh * 0.06), fill=(205, 165, 65))
    # samolyot + iz
    samolyot(img, pw * 0.64, ph * 0.24, pw * 0.19, -24)
    return img


def samolyot(img, cx, cy, L, burchak):
    s = int(L * 1.6)
    lay = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = s / 2
    # iz (kontrail) — samolyot ortida
    for i, (dx, al) in enumerate(((-0.55, 150), (-0.8, 110))):
        pass
    oq = (255, 255, 255, 255)
    d.rounded_rectangle((c - L * 0.5, c - L * 0.055, c + L * 0.45, c + L * 0.055), L * 0.055, fill=oq)
    d.polygon([(c + L * 0.42, c - L * 0.05), (c + L * 0.56, c), (c + L * 0.42, c + L * 0.05)], fill=oq)
    d.polygon([(c + L * 0.05, c), (c - L * 0.18, c - L * 0.42), (c - L * 0.26, c - L * 0.42), (c - L * 0.12, c)], fill=(235, 240, 250))
    d.polygon([(c + L * 0.05, c), (c - L * 0.18, c + L * 0.42), (c - L * 0.26, c + L * 0.42), (c - L * 0.12, c)], fill=oq)
    d.polygon([(c - L * 0.40, c), (c - L * 0.50, c - L * 0.20), (c - L * 0.55, c - L * 0.20), (c - L * 0.50, c)], fill=oq)
    d.polygon([(c - L * 0.40, c), (c - L * 0.50, c + L * 0.18), (c - L * 0.55, c + L * 0.18), (c - L * 0.50, c)], fill=oq)
    lay = lay.rotate(-burchak, resample=Image.BICUBIC)
    # kontrail
    iz = Image.new('RGBA', img.size, (0, 0, 0, 0))
    di = ImageDraw.Draw(iz)
    a = math.radians(burchak)
    ux, uy = math.cos(a), math.sin(a)
    N = 160
    for k in range(N):
        t0 = L * 0.45 + k * L * 0.006
        x, y = cx - ux * t0, cy - uy * t0
        r = 1.4 * S + k * 0.012 * S
        di.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(60 * (1 - k / N))))
    img.alpha_composite(iz)
    img.alpha_composite(lay, (int(cx - s / 2), int(cy - s / 2)))


def samolyot_real(L):
    """Yuqoriga ko'tarilayotgan yo'lovchi samolyoti, yumshoq soyalar bilan. L - uzunligi (px, chizish masshtabida)."""
    K = 4
    w, h = int(L * K), int(L * K * 0.9)
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cy = h * 0.5
    x0, x1 = w * 0.04, w * 0.96
    ft = h * 0.075  # fyuzelyaj yarim qalinligi
    # orqa qanot (uzoqdagi)
    d.polygon([(w * 0.50, cy - ft * 0.6), (w * 0.36, cy - h * 0.30), (w * 0.31, cy - h * 0.30), (w * 0.40, cy - ft * 0.6)], fill=(175, 182, 192))
    # dum stabilizatori
    d.polygon([(w * 0.14, cy - ft), (w * 0.05, cy - h * 0.30), (w * 0.10, cy - h * 0.30), (w * 0.24, cy - ft)], fill=(200, 206, 214))
    # fyuzelyaj (gradient)
    fg = gradient(int(x1 - x0), int(2 * ft), (250, 252, 255), (165, 172, 182))
    fm = Image.new('L', fg.size, 0)
    fd = ImageDraw.Draw(fm)
    fd.rounded_rectangle((0, 0, fg.size[0] - 1, fg.size[1] - 1), ft, fill=255)
    fd.rectangle((0, 0, fg.size[0] * 0.12, fg.size[1] * 0.35), fill=0)
    quy(lay, fg, fm, (int(x0), int(cy - ft)))
    d = ImageDraw.Draw(lay)
    # derazalar qatori
    for i in range(22):
        xx = w * 0.30 + i * w * 0.026
        d.ellipse((xx, cy - ft * 0.35, xx + w * 0.011, cy - ft * 0.05), fill=(60, 75, 95))
    d.polygon([(w * 0.90, cy - ft * 0.45), (w * 0.945, cy - ft * 0.25), (w * 0.93, cy - ft * 0.05), (w * 0.89, cy - ft * 0.1)], fill=(50, 60, 80))
    # old qanot (yaqindagi) + dvigatel
    d.polygon([(w * 0.58, cy + ft * 0.4), (w * 0.40, cy + h * 0.36), (w * 0.33, cy + h * 0.36), (w * 0.44, cy + ft * 0.4)], fill=(215, 220, 228))
    d.polygon([(w * 0.58, cy + ft * 0.4), (w * 0.40, cy + h * 0.36), (w * 0.385, cy + h * 0.36), (w * 0.56, cy + ft * 0.4)], fill=(240, 243, 248))
    eg = gradient(int(w * 0.13), int(h * 0.075), (235, 238, 243), (120, 128, 140))
    em = Image.new('L', eg.size, 0)
    ImageDraw.Draw(em).rounded_rectangle((0, 0, eg.size[0] - 1, eg.size[1] - 1), eg.size[1] // 2, fill=255)
    quy(lay, eg, em, (int(w * 0.44), int(cy + h * 0.13)))
    d = ImageDraw.Draw(lay)
    d.ellipse((w * 0.555, cy + h * 0.13, w * 0.575, cy + h * 0.205), fill=(70, 78, 90))
    # dum rangi (yashil chiziq)
    d.polygon([(w * 0.06, cy - h * 0.28), (w * 0.10, cy - h * 0.28), (w * 0.17, cy - ft * 1.6), (w * 0.12, cy - ft * 1.6)], fill=(20, 140, 80))
    return lay.resize((int(L), int(L * 0.9)), Image.LANCZOS)


def umra_foto(w, h, manba, kesim, samolyot=True):
    """Kunduzgi Ka'ba surati + ko'tarilayotgan samolyot va iz."""
    pw, ph = P(w), P(h)
    f = Image.open(manba).convert('RGB').crop(kesim).resize((pw, ph), Image.LANCZOS).convert('RGBA')
    # samolyot izi
    iz = Image.new('RGBA', f.size, (0, 0, 0, 0))
    di = ImageDraw.Draw(iz)
    px, py, a = pw * 0.50, ph * 0.13, math.radians(-14)
    N = 220
    for k in range(N):
        t = P(40) + k * P(0.9)
        x, y = px - math.cos(a) * t, py - math.sin(a) * t
        r = P(1.3) + k * P(0.012)
        di.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(90 * (1 - k / N))))
    if not samolyot:
        return f
    f.alpha_composite(iz.filter(ImageFilter.GaussianBlur(P(1))))
    sm = samolyot_real(P(108)).rotate(14, resample=Image.BICUBIC, expand=True)
    f.alpha_composite(sm, (int(px - sm.size[0] * 0.45), int(py - sm.size[1] * 0.5)))
    return f


# ---------------------------------------------------------------- yig'ish
def oltin_matn(img, xy, s, f, anchor='mm', c1=(255, 236, 140), c2=(214, 150, 20)):
    """Matnni vertikal oltin gradient bilan yozish."""
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).text((P(xy[0]), P(xy[1])), s, font=f, fill=255, anchor=anchor)
    bb = m.getbbox()
    if not bb:
        return
    g = gradient(bb[2] - bb[0], bb[3] - bb[1], c1, c2)
    quy(img, g, m.crop(bb), (bb[0], bb[1]))


def podium(img, x0, x1, top, bottom, chuq=26, yorqin=False):
    """3D shohsupa pog'onasi: oltin ust yuza, zumrad old yuza, oltin qirralar."""
    # ust yuza (perspektiv)
    ust = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ust).polygon([(P(x0), P(top)), (P(x1), P(top)), (P(x1 - 14), P(top - chuq)), (P(x0 + 14), P(top - chuq))],
                                fill=(255, 224, 120, 255) if yorqin else (240, 200, 90, 255))
    img.alpha_composite(ust)
    c1, c2 = ((30, 130, 72), (8, 58, 30)) if yorqin else ((22, 104, 58), (6, 46, 24))
    g = gradient(P(x1 - x0), P(bottom - top), c1, c2)
    quy(img, g, Image.new('L', g.size, 255), (P(x0), P(top)))
    d = ImageDraw.Draw(img)
    d.rectangle((P(x0), P(top), P(x1), P(top + 6)), fill=(255, 210, 80))
    d.line([(P(x0), P(top)), (P(x0), P(bottom))], fill=(200, 150, 40), width=P(2))
    d.line([(P(x1), P(top)), (P(x1), P(bottom))], fill=(200, 150, 40), width=P(2))
    # old yuzadagi yaltiroq
    hl = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).polygon([(P(x0 + (x1 - x0) * 0.55), P(top + 6)), (P(x0 + (x1 - x0) * 0.75), P(top + 6)),
                                (P(x0 + (x1 - x0) * 0.45), P(bottom)), (P(x0 + (x1 - x0) * 0.25), P(bottom))],
                               fill=(255, 255, 255, 14))
    img.alpha_composite(hl)


def projektor(img, x_top, x_bot, w_bot, y_bot):
    """Tepadan tushayotgan yumshoq yorug'lik nuri."""
    nur = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(nur).polygon([(P(x_top - 12), 0), (P(x_top + 12), 0), (P(x_bot + w_bot / 2), P(y_bot)),
                                 (P(x_bot - w_bot / 2), P(y_bot))], fill=(255, 245, 200, 30))
    img.alpha_composite(nur.filter(ImageFilter.GaussianBlur(P(14))))


def doira_podium(img, cx, cy, rx, ry, hh, yorqin=1.0):
    """Dumaloq (silindr) podium: oltin ust yuza, zumrad yon tasma, oltin qirralar, nur halqasi."""
    img.alpha_composite(radial(img.size[0], img.size[1], P(cx), P(cy), P(rx * 1.25), (255, 220, 120), 0.55 * yorqin))
    # yon tasma (silindr soyasi: chetlari to'q, o'rtasi ochroq)
    w, h = P(2 * rx), P(hh + ry)
    t = np.linspace(-1, 1, w)
    k = 1 - np.abs(t) ** 1.6
    c_ch, c_or = np.array((6, 40, 22)), np.array((34, 128, 72))
    row = c_ch[None, :] * (1 - k[:, None]) + c_or[None, :] * k[:, None]
    arr = np.repeat(row[None, :, :], h, axis=0)
    yan = Image.fromarray(np.concatenate([arr, np.full((h, w, 1), 255.)], axis=2).astype(np.uint8), 'RGBA')
    m = Image.new('L', (w, h), 0)
    md = ImageDraw.Draw(m)
    md.rectangle((0, 0, w, P(hh)), fill=255)
    md.ellipse((0, P(hh) - P(ry), w - 1, P(hh) + P(ry) - 1), fill=255)
    quy(img, yan, m, (P(cx - rx), P(cy)))
    d = ImageDraw.Draw(img)
    # pastki oltin qirra
    qm = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(qm).arc((P(cx - rx), P(cy + hh - ry), P(cx + rx), P(cy + hh + ry)), 0, 180, fill=(220, 165, 40, 255), width=P(4))
    img.alpha_composite(qm)
    # ust yuza
    ust = gradient(P(2 * rx), P(2 * ry), (255, 236, 150), (220, 160, 40))
    um = maska_shakl(ust.size, lambda dd: dd.ellipse((0, 0, ust.size[0] - 1, ust.size[1] - 1), fill=255))
    quy(img, ust, um, (P(cx - rx), P(cy - ry)))
    d = ImageDraw.Draw(img)
    d.ellipse((P(cx - rx * 0.86), P(cy - ry * 0.80), P(cx + rx * 0.86), P(cy + ry * 0.80)), outline=(255, 248, 200), width=P(2))


def medal(img, cx, cy, r, raqam):
    img.alpha_composite(radial(img.size[0], img.size[1], P(cx), P(cy), P(r * 1.8), (255, 220, 120), 0.6))
    g = gradient(P(2 * r), P(2 * r), (255, 240, 160), (205, 140, 20))
    m = maska_shakl(g.size, lambda dd: dd.ellipse((0, 0, g.size[0] - 1, g.size[1] - 1), fill=255))
    quy(img, g, m, (P(cx - r), P(cy - r)))
    d = ImageDraw.Draw(img)
    d.ellipse((P(cx - r * 0.80), P(cy - r * 0.80), P(cx + r * 0.80), P(cy + r * 0.80)), outline=(150, 100, 10), width=P(2))
    matn(d, (cx, cy + r * 0.04), raqam, font(r * 1.15, 900), (10, 60, 30))


def main():
    img = fon()
    konfetti(img, 110, zona=[(150, 130, 930, 300), (40, 310, 1040, 1225)])

    # logo (asl postdan, plitka)
    asl = Image.open('asl/post_asl.jpg').convert('RGB')
    logo = asl.crop((330, 46, 694, 134)).resize((P(340), P(82)), Image.LANCZOS)
    lm = maska_shakl(logo.size, lambda d: d.rounded_rectangle((0, 0, logo.size[0] - 1, logo.size[1] - 1), P(20), fill=255))
    img.paste(logo, (P(540) - logo.size[0] // 2, P(26)), lm)

    d = ImageDraw.Draw(img)
    matn(d, (540, 146), "DO'STINGIZNI TAKLIF QILING", font(32, 800), SARIQ)
    matn(d, (540, 204), "SOVG'ALARNI", font(70, 900), OQ)
    matn(d, (540, 278), "YUTIB OLING!", font(70, 900), SARIQ)

    # ===== 1. BOSH SOVRIN — iPhone 17 Pro (markaz, eng katta)
    img.alpha_composite(radial(P(W), P(H), P(540), P(540), P(330), (255, 215, 120), 0.7))
    doira_podium(img, 540, 686, 230, 34, 58)
    tel = Image.open('kesh/tel_kesim.png').convert('RGBA')
    th = P(360)
    tel = tel.resize((int(tel.size[0] * th / tel.size[1]), th), Image.LANCZOS)
    img.alpha_composite(tel, (P(540) - tel.size[0] // 2, P(686 - 345)))
    d = ImageDraw.Draw(img)
    matn(d, (540, 732), "iPhone 17 Pro", font(48, 900), OQ)
    medal(img, 352, 420, 42, "1")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((P(640), P(352), P(860), P(394)), P(21), fill=(225, 30, 45), outline=OQ, width=P(2))
    matn(d, (750, 373), "BOSH SOVRIN", font(23, 900), OQ)
    for x, y, r in ((780, 470, 18), (300, 600, 13), (790, 640, 12), (420, 360, 11)):
        yulduzcha(img, x, y, r)

    # ===== 2. UMRA (chap) va 3. MAISHIY TEXNIKA (o'ng)
    PY = 1010
    doira_podium(img, 280, PY, 205, 30, 66, 0.8)
    doira_podium(img, 800, PY, 205, 30, 66, 0.8)

    # Umra: ravoq ramkada Ka'ba surati
    ax0, ax1, ay0, ay1 = 182, 378, 802, PY + 8
    aw, ah = ax1 - ax0, ay1 - ay0
    src_w = 900
    src_h = int(src_w * ah / aw)
    foto = umra_foto(aw, ah, 'asl/kaba_kun.png', (150, 1690 - src_h, 150 + src_w, 1690))

    def ravoq(dd, w, h):
        r = w / 2
        dd.ellipse((0, 0, w, 2 * r), fill=255)
        dd.rectangle((0, r, w, h), fill=255)
    ram = Image.new('RGBA', (P(aw + 14), P(ah + 10)), (0, 0, 0, 0))
    rm = maska_shakl(ram.size, lambda dd: ravoq(dd, ram.size[0] - 1, ram.size[1] - 1))
    quy(img, gradient(ram.size[0], ram.size[1], (255, 232, 130), (205, 145, 25)), rm, (P(ax0 - 7), P(ay0 - 7)))
    fm = maska_shakl(foto.size, lambda dd: ravoq(dd, foto.size[0] - 1, foto.size[1] - 1))
    quy(img, foto, fm, (P(ax0), P(ay0)))
    medal(img, 122, 850, 32, "2")
    d = ImageDraw.Draw(img)
    matn(d, (280, PY + 52), "UMRA safari", font(34, 900), OQ)

    # Maishiy texnika
    tq = Image.new('RGBA', img.size, (0, 0, 0, 0))
    televizor(tq, 712, PY - 166, 186, 110)
    muzlatgich(tq, 652, PY - 206, 94, 204)
    kir_mashina(tq, 828, PY - 126, 108, 116)
    sovga(tq, 770, PY - 50, 48, 44, (220, 40, 60), egik=-6)
    sovga(tq, 930, PY - 40, 36, 34, (120, 60, 200), egik=8)
    img.alpha_composite(tq)
    medal(img, 958, 850, 32, "3")
    d = ImageDraw.Draw(img)
    matn(d, (800, PY + 52), "50+ MAISHIY TEXNIKA", font(28, 900), OQ)

    d = ImageDraw.Draw(img)
    matn(d, (540, 1132), "muzlatgich, televizor, kir yuvish mashinasi va boshqalar", font(22, 700), OQ)

    # --- qadamlar
    for cx, s in ((205, "1. Yuklab oling"), (540, "2. Do'st taklif qiling"), (875, "3. Yutib oling")):
        f = font(23, 700)
        tw = d.textlength(s, font=f) / S
        q = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(q).rounded_rectangle((P(cx - tw / 2 - 18), P(1166), P(cx + tw / 2 + 18), P(1208)), P(12),
                                            fill=(0, 0, 0, 80), outline=(255, 214, 48, 120), width=P(2))
        img.alpha_composite(q)
        d = ImageDraw.Draw(img)
        matn(d, (cx, 1187), s, f, OQ)
    # CTA
    grad_rrect(img, (184, 1230, 896, 1318), 44, (255, 255, 255), (255, 255, 255))
    grad_rrect(img, (191, 1237, 889, 1311), 38, (60, 220, 120), (20, 170, 80))
    d = ImageDraw.Draw(img)
    matn(d, (540, 1275), "BEPUL YUKLAB OLING", font(40, 900), OQ)

    out = img.convert('RGB').resize((W, H), Image.LANCZOS)
    out.save('natija/prohome_post.png')
    print('ok')


if __name__ == '__main__':
    main()
