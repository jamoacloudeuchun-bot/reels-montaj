"""Shohrux 01 — "chidamlilik" qismi uchun to'liq ekranli chizma sahnalar (vektor, 4K).

Sahnalar (vaqtlar subtitr so'z vaqtlaridan):
- uchlik: tezlik (sekundomer) / kuch (gantel) / chidamlilik (yurak) — ikonkalar so'z bilan pop;
- nishon: "maqsadni aniq qo'yish" — strelka uchib kelib nishon markaziga uriladi;
- odamlar: ota-ona / qo'ni-qo'shnilar (uylar) / do'st-u yor — ikonkalar so'z bilan;
- batareya: "chidamlilik bo'lishiga sabab bo'ladi" — batareya 0 -> 100% to'ladi, chaqmoq belgisi.
Fon: to'q grafit, zal chirog'iga mos to'q sariq nur (radial, Screen). Matn yo'q (subtitr bor; bir so'z bir joyda).
Soya/blur yo'q, 3x supersampling. Koordinatalar 1080x1920, chizish 2x (4K).
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

S = 2
W, H = 1080 * S, 1920 * S
SS = 3
OQ = (255, 255, 255, 255)
TOQ_SARIQ = (255, 140, 40, 255)
KUL = (70, 74, 84, 255)
QIZIL = (235, 70, 70, 255)
YASHIL = (80, 210, 120, 255)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def pop(u):
    if u <= 0:
        return 0.80
    if u < 0.55:
        return 0.80 + 0.26 * _ease(u / 0.55)
    if u < 1:
        return 1.06 - 0.06 * _ease((u - 0.55) / 0.45)
    return 1.0


@lru_cache(maxsize=1)
def fon():
    y, x = np.mgrid[0:H, 0:W]
    y, x = y / H, x / W
    a = np.array([16, 17, 22]) * (1 - y[..., None]) + np.array([24, 22, 26]) * y[..., None]
    r = np.sqrt(((x - 0.5) / 0.8) ** 2 + ((y - 0.40) / 0.5) ** 2)
    nur = (np.clip(1 - r, 0, 1) ** 2 * 0.35)[..., None]
    a = 255 - (255 - a) * (1 - nur * np.array([1.0, 0.55, 0.16]))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(0, 1920, 64):                         # nozik gorizontal chiziqlar (texnik fon)
        d.line((0, i * S, W, i * S), fill=(255, 255, 255, 5), width=1)
    im.alpha_composite(lay)
    return im


def _kanvas(px):
    return Image.new("RGBA", (px * SS, px * SS), (0, 0, 0, 0))


def _kichik(im, px):
    return im.resize((px, px), Image.LANCZOS)


@lru_cache(maxsize=16)
def ikonka(tur, px):
    im = _kanvas(px)
    d = ImageDraw.Draw(im)
    n = px * SS
    lw = int(n * 0.055)
    c = n / 2
    if tur == "sekundomer":
        r = n * 0.36
        d.ellipse((c - r, c - r + n * 0.06, c + r, c + r + n * 0.06), outline=OQ, width=lw)
        d.rounded_rectangle((c - n * 0.07, n * 0.06, c + n * 0.07, n * 0.16), radius=int(n * 0.03), fill=OQ)
        d.line((c, c + n * 0.06, c, c - r * 0.6 + n * 0.06), fill=TOQ_SARIQ, width=lw)
        d.line((c, c + n * 0.06, c + r * 0.45, c + r * 0.25 + n * 0.06), fill=TOQ_SARIQ, width=lw)
        for i in range(12):
            a = i * math.pi / 6
            d.line((c + math.cos(a) * r * 0.82, c + n * 0.06 + math.sin(a) * r * 0.82,
                    c + math.cos(a) * r * 0.95, c + n * 0.06 + math.sin(a) * r * 0.95), fill=OQ, width=int(lw * 0.5))
    elif tur == "gantel":
        d.rounded_rectangle((n * 0.22, c - n * 0.035, n * 0.78, c + n * 0.035), radius=int(n * 0.02), fill=OQ)
        for x0, w_ in ((0.10, 0.10), (0.20, 0.07), (0.70, 0.10), (0.80, 0.07)):
            x = n * (x0 if x0 < 0.5 else x0)
            hh = n * (0.32 if w_ == 0.10 else 0.22)
            d.rounded_rectangle((x, c - hh / 2, x + n * w_, c + hh / 2), radius=int(n * 0.02),
                                fill=TOQ_SARIQ if w_ == 0.10 else OQ)
    elif tur == "yurak":
        r = n * 0.18
        d.ellipse((c - 2 * r, n * 0.24, c, n * 0.24 + 2 * r), fill=QIZIL)
        d.ellipse((c, n * 0.24, c + 2 * r, n * 0.24 + 2 * r), fill=QIZIL)
        d.polygon([(c - 2 * r + n * 0.012, n * 0.24 + r * 1.3), (c + 2 * r - n * 0.012, n * 0.24 + r * 1.3),
                   (c, n * 0.82)], fill=QIZIL)
        pts = [(n * 0.18, n * 0.50), (n * 0.36, n * 0.50), (n * 0.44, n * 0.36), (n * 0.54, n * 0.64),
               (n * 0.62, n * 0.50), (n * 0.82, n * 0.50)]
        d.line(pts, fill=OQ, width=int(lw * 0.8), joint="curve")
    elif tur == "oila":
        for x, s_ in ((0.33, 1.0), (0.67, 1.0), (0.5, 0.65)):
            hx = n * x
            hr = n * 0.075 * s_
            top = n * (0.22 if s_ == 1 else 0.42)
            d.ellipse((hx - hr, top, hx + hr, top + 2 * hr), fill=OQ)
            d.rounded_rectangle((hx - hr * 1.5, top + 2.3 * hr, hx + hr * 1.5, n * 0.82), radius=int(hr * 1.2),
                                fill=TOQ_SARIQ if s_ < 1 else OQ)
    elif tur == "uylar":
        for x0, s_ in ((0.12, 0.9), (0.48, 1.0)):
            w_ = n * 0.40 * s_
            bx = n * x0
            by = n * 0.82
            d.rectangle((bx, by - w_ * 0.7, bx + w_, by), fill=OQ)
            d.polygon([(bx - w_ * 0.08, by - w_ * 0.7), (bx + w_ / 2, by - w_ * 1.15), (bx + w_ * 1.08, by - w_ * 0.7)],
                      fill=TOQ_SARIQ)
            d.rectangle((bx + w_ * 0.4, by - w_ * 0.35, bx + w_ * 0.6, by), fill=KUL)
    elif tur == "dostlar":
        for x in (0.33, 0.67):
            hx = n * x
            hr = n * 0.08
            d.ellipse((hx - hr, n * 0.24, hx + hr, n * 0.24 + 2 * hr), fill=OQ)
            d.rounded_rectangle((hx - hr * 1.5, n * 0.24 + 2.3 * hr, hx + hr * 1.5, n * 0.82), radius=int(hr * 1.2),
                                fill=OQ)
        d.line((n * 0.42, n * 0.58, n * 0.58, n * 0.58), fill=TOQ_SARIQ, width=int(lw * 1.4))
    return _kichik(im, px)


@lru_cache(maxsize=4)
def varaq(px):
    """Imtihon varag'i: oq qog'oz, chiziqlar, burchagi bukilgan."""
    im = _kanvas(px)
    d = ImageDraw.Draw(im)
    n = px * SS
    d.polygon([(n * 0.22, n * 0.08), (n * 0.66, n * 0.08), (n * 0.80, n * 0.22), (n * 0.80, n * 0.92),
               (n * 0.22, n * 0.92)], fill=OQ)
    d.polygon([(n * 0.66, n * 0.08), (n * 0.66, n * 0.22), (n * 0.80, n * 0.22)], fill=(200, 200, 205, 255))
    for i in range(6):
        y = n * (0.32 + i * 0.09)
        d.line((n * 0.30, y, n * (0.72 if i % 2 else 0.62), y), fill=KUL, width=int(n * 0.025))
    return _kichik(im, px)


def nishon(im, u_kel, t):
    """Nishon (doiralar) + strelka: u_kel 0..1 — strelka chapdan uchib keladi, 1 da markazga uriladi."""
    cx, cy = 540 * S, 760 * S
    d = ImageDraw.Draw(im)
    for i, (r, rang) in enumerate(((300, OQ), (220, QIZIL), (140, OQ), (60, QIZIL))):
        rr = r * S
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=rang)
    if u_kel <= 0:
        return
    k = _ease(min(1.0, u_kel))
    x = (-200 + (540 + 0 - (-200)) * k) * S
    y = (360 + (760 - 360) * k) * S
    ang = math.atan2(400, 740)
    L = 360 * S
    bx, by = x - math.cos(ang) * L, y - math.sin(ang) * L
    d.line((bx, by, x, y), fill=TOQ_SARIQ, width=22 * S)
    q = 70 * S
    d.polygon([(x + math.cos(ang) * q * 0.4, y + math.sin(ang) * q * 0.4),
               (x - math.cos(ang - 0.5) * q, y - math.sin(ang - 0.5) * q),
               (x - math.cos(ang + 0.5) * q, y - math.sin(ang + 0.5) * q)], fill=TOQ_SARIQ)
    if u_kel >= 1:                                      # zarba to'lqini
        v = min(1.0, (u_kel - 1) / 0.6)
        rr = (60 + 260 * v) * S
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 200, 120, int(255 * (1 - v))), width=10 * S)


def batareya(im, u, t):
    """Batareya 0 -> 100%: segmentlar ketma-ket yonadi (qizil -> sariq -> yashil), tepada chaqmoq."""
    x0, y0, x1, y1 = 330 * S, 430 * S, 750 * S, 1130 * S
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), radius=40 * S, outline=OQ, width=14 * S)
    d.rounded_rectangle((470 * S, 380 * S, 610 * S, y0 + 6 * S), radius=14 * S, fill=OQ)
    segs = 5
    k = min(segs, int(u * segs + 0.999)) if u > 0 else 0
    for i in range(k):
        rang = (QIZIL, (250, 160, 50, 255), (250, 210, 60, 255), YASHIL, YASHIL)[i]
        sy1 = y1 - 30 * S - i * (y1 - y0 - 60 * S) / segs
        sy0 = sy1 - (y1 - y0 - 60 * S) / segs + 14 * S
        d.rounded_rectangle((x0 + 30 * S, sy0, x1 - 30 * S, sy1), radius=12 * S, fill=rang)
    if u >= 1:
        p = 1 + 0.08 * math.sin(t * 8)
        cx, cy = 540 * S, 780 * S
        z = 1.0 * p
        pts = [(cx + 30 * S * z, cy - 170 * S * z), (cx - 70 * S * z, cy + 20 * S * z), (cx + 0, cy + 20 * S * z),
               (cx - 30 * S * z, cy + 170 * S * z), (cx + 70 * S * z, cy - 20 * S * z), (cx + 0, cy - 20 * S * z)]
        d.polygon(pts, fill=OQ)


def qoy(im, s, cx, cy, m=1.0, a=1.0):
    if abs(m - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * m)), max(1, round(s.height * m))), Image.BICUBIC)
    if a < 0.999:
        s = s.copy()
        s.putalpha(s.getchannel("A").point(lambda v: int(v * a)))
    im.alpha_composite(s, (round(cx * S - s.width / 2), round(cy * S - s.height / 2)))


def sahna(tur, t, t0, vaqtlar):
    """To'liq ekranli sahna rasmi (RGBA, 4K)."""
    im = fon().copy()
    if tur == "uchlik":
        for (ik, tv), y in zip(zip(("sekundomer", "gantel", "yurak"), vaqtlar), (480, 820, 1160)):
            if t >= tv:
                m = pop((t - tv) / 0.3) * (1 + (0.1 * _ease((t - tv - 0.3) / 0.3) if ik == "yurak" else 0))
                qoy(im, ikonka(ik, 400 * S), 540, y, m)
    elif tur == "nishon":
        nishon(im, (t - vaqtlar[0]) / 0.45 if t >= vaqtlar[0] else 0.0, t)
    elif tur == "odamlar":
        for (ik, tv), y in zip(zip(("oila", "uylar", "dostlar"), vaqtlar), (480, 820, 1160)):
            if t >= tv:
                qoy(im, ikonka(ik, 400 * S), 540, y, pop((t - tv) / 0.3))
    elif tur == "oqibat":
        # imtihon varag'i (26.1) -> "o'ta olmasa" qizil X (28.5) -> ota-ona (30.6)
        if t >= vaqtlar[0]:
            qoy(im, varaq(400 * S), 540, 600, pop((t - vaqtlar[0]) / 0.3))
        if t >= vaqtlar[1]:
            k = min(1.0, (t - vaqtlar[1]) / 0.25)
            d = ImageDraw.Draw(im)
            q = 150 * S * k
            cx, cy = 540 * S, 600 * S
            d.line((cx - q, cy - q, cx + q, cy + q), fill=QIZIL, width=26 * S)
            d.line((cx + q, cy - q, cx - q, cy + q), fill=QIZIL, width=26 * S)
        if t >= vaqtlar[2]:
            qoy(im, ikonka("oila", 400 * S), 540, 1080, pop((t - vaqtlar[2]) / 0.3))
    elif tur == "batareya":
        batareya(im, (t - vaqtlar[0]) / max(0.1, vaqtlar[1] - vaqtlar[0]), t)
    return im
