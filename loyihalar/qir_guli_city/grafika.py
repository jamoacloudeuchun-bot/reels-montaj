"""Qir Guli City reklamasi: dasturiy grafika (vektor, 4K da tiniq) va foto sahnalar.

Brend (logodan): to'q yashil #002416 / #03331D, krem #F4ECD9; aksent — oltin.
Shakllar 3x kattalikda chizilib kichraytiriladi (silliq chet). Soya/blur yo'q (CLAUDE.md);
nur kerak joyda — radial gradient (Screen). Fotolar o'z rangida (rang berilmaydi).
Koordinatalar 1080x1920 tizimida, S — masshtab.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SS = 3
YASHIL_TOQ = (0, 30, 18)
YASHIL = (3, 51, 29)
KREM = (244, 236, 217, 255)
OLTIN = (214, 176, 106, 255)
OLTIN_OCH = (236, 205, 140, 255)
KONTUR = (10, 22, 14, 255)
SHRIFT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SHRIFT_QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"


def _ss(w, h):
    return Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def _k(im, w, h):
    return im.resize((int(w), int(h)), Image.LANCZOS)


@lru_cache(maxsize=2)
def fon(S=2):
    """To'q yashil fon: radial oltin nur + nozik diagonal chiziqlar."""
    W, H = 1080 * S, 1920 * S
    y, x = np.mgrid[0:H, 0:W]
    y = y / H
    x = x / W
    r = np.sqrt(((x - 0.5) / 0.9) ** 2 + ((y - 0.42) / 0.6) ** 2)
    k = np.clip(r, 0, 1)[..., None]
    a = np.array(YASHIL) * (1 - k) + np.array(YASHIL_TOQ) * k
    nur = (np.clip(1 - r * 1.4, 0, 1) ** 2 * 0.22)[..., None]
    a = 255 - (255 - a) * (1 - nur * np.array([0.84, 0.69, 0.42]))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(-20, 40):
        x0 = i * 90 * S
        d.line((x0, 0, x0 + H * 0.6, H), fill=(255, 255, 255, 7), width=max(1, S))
    im.alpha_composite(lay)
    return im


# ---------------- fotolar (Ken Burns) ----------------

@lru_cache(maxsize=8)
def _foto_asos(yol, S, zaxira=1.18):
    """Fotoni kadrni to'liq qoplaydigan qilib (cover) zaxira bilan kattalashtiradi."""
    im = ImageOps.exif_transpose(Image.open(yol)).convert("RGB")
    W, H = 1080 * S, 1920 * S
    k = max(W / im.width, H / im.height) * zaxira
    return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def foto_kadr(yol, u, rejim="zoom", S=2, fokus=(0.5, 0.5)):
    """u: 0..1 sahna ichidagi progress. rejim: 'zoom' (sekin yaqinlashish), 'pan' (chapdan o'ngga)."""
    asos = _foto_asos(yol, S)
    W, H = 1080 * S, 1920 * S
    u = max(0.0, min(1.0, u))
    if rejim == "pan":
        # keng rasm: kadr balandligiga moslab, chapdan o'ngga siljish
        x0 = (asos.width - W) * (0.15 + 0.7 * u)
        y0 = (asos.height - H) * fokus[1]
        return asos.crop((round(x0), round(y0), round(x0) + W, round(y0) + H)).convert("RGBA")
    m = 1.0 + 0.10 * (u * u * (3 - 2 * u))         # 100% -> 110% (silliq)
    cw, ch = asos.width / m * (1 / 1.0), asos.height / m
    cw, ch = W / (W / asos.width * 1.0) / m, H / (H / asos.height * 1.0) / m
    # zaxiradan foydalanib kesish oynasi: (W,H) * (asos/kadr)/m
    sx = asos.width / 1.18
    sy = asos.height / 1.18
    cw, ch = sx * (W / max(W, 1)) / m * (asos.width / sx) / (asos.width / W) , 0
    cw = W * (asos.width / (W * 1.0)) / (1.18 * m) * 1.0
    ch = H * (asos.height / (H * 1.0)) / (1.18 * m) * 1.0
    cw, ch = min(cw, asos.width), min(ch, asos.height)
    cx = asos.width * fokus[0]
    cy = asos.height * fokus[1]
    x0 = min(max(0, cx - cw / 2), asos.width - cw)
    y0 = min(max(0, cy - ch / 2), asos.height - ch)
    return asos.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((W, H), Image.BILINEAR).convert("RGBA")


@lru_cache(maxsize=2)
def past_qoraytirish(S=2):
    """Subtitr o'qilishi uchun pastdan tepaga yumshoq qoraytirish (0.55 @ 70%), CLAUDE.md."""
    W, H = 1080 * S, 1920 * S
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip((y - 0.45) / 0.55, 0, 1) ** 1.3 * 0.62 * 255
    a = np.broadcast_to(a, (H, W)).astype(np.uint8)
    im = Image.new("RGBA", (W, H), (0, 12, 6, 255))
    im.putalpha(Image.fromarray(a))
    return im


# ---------------- logo ----------------

@lru_cache(maxsize=8)
def logo_plitka(px):
    """Logo (o'z yashil fonida) yumaloq burchakli plitka, krem ingichka hoshiya."""
    lg = Image.open("asl/logo.jpg").convert("RGBA")
    lg = lg.resize((px, px), Image.LANCZOS)
    m = Image.new("L", (px * SS, px * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, px * SS - 1, px * SS - 1), radius=int(px * SS * 0.16), fill=255)
    m = m.resize((px, px), Image.LANCZOS)
    lg.putalpha(m)
    h = _ss(px, px)
    ImageDraw.Draw(h).rounded_rectangle((0, 0, px * SS - 1, px * SS - 1), radius=int(px * SS * 0.16),
                                        outline=(244, 236, 217, 150), width=max(2, int(px * SS * 0.012)))
    lg.alpha_composite(_k(h, px, px))
    return lg


# ---------------- belgilar ----------------

@lru_cache(maxsize=16)
def raqam_nishon(d_px, raqam):
    im = _ss(d_px, d_px)
    d = ImageDraw.Draw(im)
    n = d_px * SS
    d.ellipse((0, 0, n - 1, n - 1), fill=OLTIN, outline=KREM, width=int(n * 0.05))
    d.text((n / 2, n / 2 + n * 0.02), str(raqam), font=ImageFont.truetype(SHRIFT_SERIF, int(n * 0.58)),
           fill=(0, 36, 22, 255), anchor="mm")
    return _k(im, d_px, d_px)


def gisht_devor(im, u, S, cx=540, cy=640, qator=7, ustun=6, bw=120, bh=52):
    """G'isht devor qurilishi: u 0..1 — g'ishtlar pastdan yuqoriga ketma-ket tushib joylashadi.
    Toq qatorlar yarim g'ishtga siljigan (haqiqiy terim), chetlarida yarim g'isht."""
    x0 = cx - ustun * bw / 2
    y_past = cy + qator * bh / 2
    joylar = []
    for r in range(qator):
        if r % 2 == 0:
            for c in range(ustun):
                joylar.append((r, x0 + c * bw, bw))
        else:
            joylar.append((r, x0, bw // 2))
            for c in range(ustun - 1):
                joylar.append((r, x0 + bw / 2 + c * bw, bw))
            joylar.append((r, x0 + bw / 2 + (ustun - 1) * bw, bw // 2))
    jami = len(joylar)
    for i, (r, xx, w) in enumerate(joylar):
        t0 = i / jami * 0.85
        v = (u - t0) / 0.15
        if v <= 0:
            continue
        tush = 1 - (1 - min(1.0, v)) ** 3
        yy = y_past - (r + 1) * bh - (1 - tush) * 260
        im.alpha_composite(_gisht(int(w), bh, S), (int(xx * S), int(yy * S)))


@lru_cache(maxsize=4)
def _gisht(bw, bh, S):
    w, h = bw * S, bh * S
    g = _ss(w, h)
    d = ImageDraw.Draw(g)
    n = SS
    m = 4 * S * n
    d.rectangle((0, 0, w * n - 1, h * n - 1), fill=(228, 220, 200, 255))           # qorishma
    d.rounded_rectangle((m / 2, m / 2, w * n - m / 2, h * n - m / 2), radius=int(3 * S * n),
                        fill=(176, 82, 52, 255))
    d.rectangle((m, m, w * n - m, m + h * n * 0.18), fill=(200, 106, 72, 255))       # yorug' qirra
    return _k(g, w, h)


def gaz_olov(im, t, S, cx=540, cy=640, r=220):
    """Gaz plitasi: to'q konforka, ko'k olov tillari (titraydi)."""
    n = SS
    k = _ss(r * 2 * S, r * 1.6 * S)
    d = ImageDraw.Draw(k)
    R = r * S * n
    c = (R, R * 0.95)
    d.ellipse((c[0] - R * 0.95, c[1] - R * 0.28, c[0] + R * 0.95, c[1] + R * 0.28), fill=(40, 44, 48, 255))
    d.ellipse((c[0] - R * 0.55, c[1] - R * 0.16, c[0] + R * 0.55, c[1] + R * 0.16), fill=(70, 74, 80, 255))
    for i in range(14):
        a = 2 * math.pi * i / 14
        bx, by = c[0] + math.cos(a) * R * 0.50, c[1] + math.sin(a) * R * 0.14
        hgt = R * (0.42 + 0.10 * math.sin(t * 14 + i * 1.7) + 0.05 * math.sin(t * 23 + i))
        wdt = R * 0.07
        d.polygon([(bx - wdt, by), (bx + wdt, by), (bx + wdt * 0.2, by - hgt), (bx - wdt * 0.2, by - hgt * 0.9)],
                  fill=(60, 130, 255, 235))
        d.polygon([(bx - wdt * 0.5, by), (bx + wdt * 0.5, by), (bx, by - hgt * 0.55)], fill=(170, 210, 255, 255))
    s = _k(k, r * 2 * S, r * 1.6 * S)
    im.alpha_composite(s, (int((cx - r) * S), int((cy - r * 0.95) * S)))


def issiq_toʻlqin(im, t, S, cx=540, cy=560, w=420):
    """Isiqlik to'lqinlari: krem rangli 3 ta to'lqinli chiziq yuqoriga ko'tariladi."""
    n = SS
    lay = _ss(w * S, 300 * S)
    d = ImageDraw.Draw(lay)
    for j in range(3):
        faza = (t * 0.6 + j / 3) % 1
        y0 = (1 - faza) * 260 * S * n
        alfa = int(220 * math.sin(math.pi * faza))
        pts = []
        for xx in range(0, w * S * n, 6 * n):
            pts.append((xx, y0 + math.sin(xx / (w * S * n) * 4 * math.pi + t * 6) * 14 * S * n))
        d.line(pts, fill=(244, 200, 150, alfa), width=int(7 * S * n))
    im.alpha_composite(_k(lay, w * S, 300 * S), (int((cx - w / 2) * S), int((cy - 150) * S)))


@lru_cache(maxsize=16)
def ikonka_karta(w, tur):
    """To'lov usullari uchun karta: krem fon, yashil ikonka (taqvim / tangalar / hujjat+belgi)."""
    h = int(w * 1.15)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.14), fill=KREM, outline=OLTIN, width=int(W_ * 0.025))
    g = (0, 51, 29, 255)
    lw = int(W_ * 0.045)
    if tur == "taqvim":
        d.rounded_rectangle((W_ * 0.2, H_ * 0.25, W_ * 0.8, H_ * 0.75), radius=int(W_ * 0.05), outline=g, width=lw)
        d.rectangle((W_ * 0.2, H_ * 0.25, W_ * 0.8, H_ * 0.37), fill=g)
        for xx in (0.35, 0.65):
            d.line((W_ * xx, H_ * 0.18, W_ * xx, H_ * 0.30), fill=g, width=lw)
        for r in range(2):
            for c in range(3):
                x = W_ * (0.30 + c * 0.2)
                y = H_ * (0.47 + r * 0.14)
                d.rectangle((x - W_ * 0.04, y - W_ * 0.04, x + W_ * 0.04, y + W_ * 0.04), fill=g)
    elif tur == "tanga":
        for i in range(4):
            y = H_ * (0.68 - i * 0.09)
            d.ellipse((W_ * 0.25, y - H_ * 0.06, W_ * 0.75, y + H_ * 0.06), fill=OLTIN, outline=g, width=int(lw * 0.7))
    else:  # hujjat + belgi
        d.rounded_rectangle((W_ * 0.25, H_ * 0.2, W_ * 0.75, H_ * 0.8), radius=int(W_ * 0.04), outline=g, width=lw)
        for i in range(3):
            y = H_ * (0.33 + i * 0.1)
            d.line((W_ * 0.34, y, W_ * 0.66, y), fill=g, width=int(lw * 0.7))
        d.line((W_ * 0.38, H_ * 0.66, W_ * 0.47, H_ * 0.74, W_ * 0.64, H_ * 0.56), fill=(40, 150, 70, 255),
               width=int(lw * 1.3), joint="curve")
    return _k(im, w, h)


def sovga(im, u, S, cx=540, cy=700, w=360):
    """Sovg'a qutisi: u<0.5 — tebranadi, u>=0.5 — qopqog'i uchib ketadi va oltin nur chiqadi."""
    n = SS
    box = _ss(w * S, w * S)
    d = ImageDraw.Draw(box)
    W_ = w * S * n
    d.rectangle((W_ * 0.12, W_ * 0.42, W_ * 0.88, W_ * 0.95), fill=(3, 51, 29, 255), outline=OLTIN, width=int(W_ * 0.02))
    d.rectangle((W_ * 0.45, W_ * 0.42, W_ * 0.55, W_ * 0.95), fill=OLTIN)
    s = _k(box, w * S, w * S)
    tebr = math.sin(u * 40) * 4 * (1 if u < 0.5 else 0)
    s = s.rotate(tebr, resample=Image.BICUBIC)
    im.alpha_composite(s, (int((cx - w / 2) * S), int((cy - w / 2) * S)))
    # qopqoq
    q = _ss(w * S, w * 0.3 * S)
    dq = ImageDraw.Draw(q)
    dq.rectangle((W_ * 0.06, W_ * 0.12, W_ * 0.94, W_ * 0.28), fill=(5, 70, 40, 255), outline=OLTIN, width=int(W_ * 0.02))
    dq.rectangle((W_ * 0.45, W_ * 0.12, W_ * 0.55, W_ * 0.28), fill=OLTIN)
    dq.ellipse((W_ * 0.36, 0, W_ * 0.50, W_ * 0.14), outline=OLTIN, width=int(W_ * 0.03))
    dq.ellipse((W_ * 0.50, 0, W_ * 0.64, W_ * 0.14), outline=OLTIN, width=int(W_ * 0.03))
    qs = _k(q, w * S, w * 0.3 * S)
    v = max(0.0, (u - 0.5) / 0.5)
    qy = cy - w / 2 + w * 0.12 - v * 420
    qa = (1 - v) if v > 0 else 1
    qs = qs.rotate(-25 * v, resample=Image.BICUBIC, expand=True)
    if qa < 1:
        qs.putalpha(qs.getchannel("A").point(lambda p: int(p * qa)))
    im.alpha_composite(qs, (int((cx - qs.width / S / 2) * S), int(qy * S)))


def konfetti(im, t, t0, S, cx=540, cy=640, soni=90):
    """Konfetti: oltin/krem/yashil bo'laklar markazdan otilib, pastga tushadi."""
    v = t - t0
    if v < 0 or v > 2.2:
        return
    rnd = random.Random(5)
    d = ImageDraw.Draw(im)
    for i in range(soni):
        a = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
        sp = rnd.uniform(500, 1100)
        x = cx + math.cos(a) * sp * v
        y = cy + math.sin(a) * sp * v + 700 * v * v
        rang = rnd.choice([(214, 176, 106), (244, 236, 217), (60, 170, 100), (236, 205, 140)])
        if not (170 <= x <= 910 and 250 <= y <= 1360):   # safe zona ichida, subtitrga tegmasin
            continue
        al = int(255 * max(0.0, 1 - v / 2.2))
        s = rnd.uniform(8, 16) * S
        ang = v * rnd.uniform(4, 10)
        dx, dy = math.cos(ang) * s, math.sin(ang) * s * 0.5
        d.polygon([(x * S - dx, y * S - dy), (x * S + dy, y * S - dx), (x * S + dx, y * S + dy),
                   (x * S - dy, y * S + dx)], fill=rang + (al,))


@lru_cache(maxsize=8)
def cta_ikonka(d_px, tur):
    """Krem doira ichida yashil ikonka: telefon trubkasi yoki direkt (qog'oz samolyot)."""
    im = _ss(d_px, d_px)
    d = ImageDraw.Draw(im)
    n = d_px * SS
    d.ellipse((0, 0, n - 1, n - 1), fill=KREM, outline=OLTIN, width=int(n * 0.04))
    g = (0, 51, 29, 255)
    if tur == "telefon":
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(n * 0.62))
        d.text((n / 2, n / 2 + n * 0.03), "\u260E", font=f, fill=g, anchor="mm")
    else:
        d.polygon([(n * 0.22, n * 0.48), (n * 0.80, n * 0.24), (n * 0.62, n * 0.78), (n * 0.50, n * 0.56)], fill=g)
        d.line((n * 0.50, n * 0.56, n * 0.80, n * 0.24), fill=KREM, width=int(n * 0.03))
    return _k(im, d_px, d_px)
