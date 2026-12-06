"""Futbol AI tahlil — grafika v3 (Athletic 1:1 Real Madrid uchun yangi elementlar).

- var_xona(): katta VAR monitori, ichida kartochka sariqdan qizilga "ag'dariladi" (3D aylanish), daqiqa belgisi.
- jamoa_sxema(): 11 o'yinchi (4-3-3) nuqtalari; bittasi qizil "X" bilan o'chadi -> 10 kishi.
- zarba_xarita(): yarim maydon (yuqoridan), zarba nuqtalari kaskad bilan; darvozaga ketganlari to'ldirilgan.
- qolqop(): Kurtua uchun oltin darvozabon qo'lqopi (vektor) — zarba qaytariladi.
- silkinish(): kadr titrashi (qizil kartochka zarbasi) — siljish vektori.
Matn oq, soya/blur yo'q, 3x supersampling. Klub logotiplari yo'q.
"""
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real_sociedad"))
import grafika2 as G  # noqa: E402

SS = 3
QORA, BOLD = G.QORA, G.BOLD
OQ = (255, 255, 255, 255)
PANEL = (8, 14, 40, 250)
QIZIL = (226, 38, 48, 255)
SARIQ = (250, 205, 40, 255)
OLTIN = (232, 190, 90, 255)
ATH = (214, 40, 46)          # Athletic: qizil-oq
RMA = (245, 245, 245)        # Real Madrid: oq
KONTUR = (10, 14, 24, 255)


def _ss(w, h):
    return Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def _k(im, w, h):
    return im.resize((int(w), int(h)), Image.LANCZOS)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def var_xona(w, u_flip, daqiqa="33'"):
    """u_flip: 0 — sariq kartochka, 0..1 — aylanish, 1 — qizil. Monitor, VAR yozuvi, daqiqa."""
    h = int(w * 0.86)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ * 0.80), radius=int(W_ * 0.04), fill=(22, 26, 36, 255), outline=KONTUR,
                        width=int(W_ * 0.012))
    d.rectangle((W_ * 0.04, H_ * 0.05, W_ * 0.96, H_ * 0.74), fill=(12, 34, 80, 255))
    for i in range(14):                                       # ekran chiziqlari (skan)
        y = H_ * 0.05 + i * H_ * 0.05
        d.line((W_ * 0.04, y, W_ * 0.96, y), fill=(20, 48, 104, 255), width=n)
    d.rectangle((W_ * 0.45, H_ * 0.80, W_ * 0.55, H_ * 0.92), fill=(40, 44, 56, 255))
    d.rounded_rectangle((W_ * 0.28, H_ * 0.92, W_ * 0.72, H_ * 0.99), radius=int(H_ * 0.02), fill=(40, 44, 56, 255))
    d.text((W_ * 0.08, H_ * 0.12), "VAR", font=ImageFont.truetype(QORA, int(H_ * 0.10)), fill=OQ, anchor="lm")
    # daqiqa belgisi
    d.rounded_rectangle((W_ * 0.70, H_ * 0.08, W_ * 0.92, H_ * 0.17), radius=int(H_ * 0.03), fill=SARIQ)
    d.text((W_ * 0.81, H_ * 0.125), daqiqa, font=ImageFont.truetype(QORA, int(H_ * 0.07)), fill=(10, 14, 24, 255),
           anchor="mm")
    # kartochka: aylanish (eni cos bilan), yarmida rang almashadi
    cx, cy = W_ * 0.5, H_ * 0.44
    kw, kh = W_ * 0.22, W_ * 0.30
    sx = abs(math.cos(math.pi * u_flip))
    rang = SARIQ if u_flip < 0.5 else QIZIL
    d.rounded_rectangle((cx - kw / 2 * max(0.04, sx), cy - kh / 2, cx + kw / 2 * max(0.04, sx), cy + kh / 2),
                        radius=int(kw * 0.10), fill=rang, outline=KONTUR, width=int(W_ * 0.008))
    return _k(im, w, h)


def jamoa_sxema(w, u_ochir, rang=RMA, ochirilgan=4):
    """11 nuqta (4-3-3), yuqoridan. u_ochir 0..1 — ochirilgan o'yinchi qizil X bilan so'nadi."""
    h = int(w * 1.1)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.05), fill=(30, 110, 55, 255))
    for i in range(10):
        if i % 2:
            d.rectangle((W_ * 0.02, H_ * i / 10, W_ * 0.98, H_ * (i + 1) / 10), fill=(38, 124, 64, 255))
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.05), outline=(225, 240, 228, 255), width=3 * n)
    d.line((0, H_ * 0.5, W_, H_ * 0.5), fill=(225, 240, 228, 255), width=3 * n)
    joy = [(0.5, 0.92), (0.15, 0.74), (0.38, 0.77), (0.62, 0.77), (0.85, 0.74),
           (0.28, 0.55), (0.5, 0.58), (0.72, 0.55), (0.2, 0.30), (0.5, 0.25), (0.8, 0.30)]
    for i, (x, y) in enumerate(joy):
        r = W_ * 0.05
        cx, cy = x * W_, y * H_
        if i == ochirilgan:
            a = int(255 * (1 - _ease(u_ochir)))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rang + (a,) if a else None, outline=None)
            if u_ochir > 0:
                q = r * 1.3 * min(1.0, u_ochir * 2)
                d.line((cx - q, cy - q, cx + q, cy + q), fill=QIZIL, width=int(r * 0.35))
                d.line((cx + q, cy - q, cx - q, cy + q), fill=QIZIL, width=int(r * 0.35))
            continue
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rang + (255,), outline=KONTUR, width=int(r * 0.18))
    return _k(im, w, h)


ZARBALAR_ATH = None


@lru_cache(maxsize=1)
def _zarba_joylari():
    """Takrorlanuvchan zarba nuqtalari (joylashuv sxematik — statistik soni manbadan: 18/5 va 9/3)."""
    rnd = random.Random(8)
    ath = [(rnd.uniform(0.12, 0.88), rnd.uniform(0.08, 0.55), i < 5) for i in range(18)]
    rma = [(rnd.uniform(0.15, 0.85), rnd.uniform(0.10, 0.55), i < 3) for i in range(9)]
    return ath, rma


def zarba_xarita(w, u, jamoa="ath"):
    """Yarim maydon (darvoza tepada). u 0..1 — nuqtalar ketma-ket chiqadi."""
    h = int(w * 0.72)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.05), fill=(30, 110, 55, 255),
                        outline=(225, 240, 228, 255), width=3 * n)
    oq = (225, 240, 228, 255)
    d.rectangle((W_ * 0.2, 0, W_ * 0.8, H_ * 0.30), outline=oq, width=3 * n)
    d.rectangle((W_ * 0.36, 0, W_ * 0.64, H_ * 0.11), outline=oq, width=3 * n)
    d.arc((W_ * 0.36, H_ * 0.18, W_ * 0.64, H_ * 0.42), 20, 160, fill=oq, width=3 * n)
    d.rectangle((W_ * 0.42, 0, W_ * 0.58, H_ * 0.02), fill=oq)
    nuqtalar = _zarba_joylari()[0 if jamoa == "ath" else 1]
    rang = ATH if jamoa == "ath" else RMA
    k = int(round(len(nuqtalar) * min(1.0, max(0.0, u))))
    for i, (x, y, darvoza) in enumerate(nuqtalar[:k]):
        r = W_ * (0.035 if darvoza else 0.028)
        cx, cy = x * W_, (y * 0.95 + 0.05) * H_
        if darvoza:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rang + (255,), outline=KONTUR, width=int(r * 0.25))
        else:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=rang + (255,), width=int(r * 0.35))
    return _k(im, w, h)


@lru_cache(maxsize=4)
def qolqop(w):
    """Oltin darvozabon qo'lqopi (kaft + 4 barmoq + bosh barmoq)."""
    h = int(w * 1.15)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    lw = int(W_ * 0.025)
    d.rounded_rectangle((W_ * 0.18, H_ * 0.40, W_ * 0.82, H_ * 0.92), radius=int(W_ * 0.14), fill=OLTIN,
                        outline=KONTUR, width=lw)
    for i in range(4):
        x0 = W_ * (0.18 + i * 0.16)
        d.rounded_rectangle((x0, H_ * (0.06 + abs(i - 1.5) * 0.04), x0 + W_ * 0.15, H_ * 0.52),
                            radius=int(W_ * 0.07), fill=OLTIN, outline=KONTUR, width=lw)
    d.rounded_rectangle((W_ * 0.0, H_ * 0.45, W_ * 0.30, H_ * 0.62), radius=int(W_ * 0.07), fill=OLTIN,
                        outline=KONTUR, width=lw)
    d.rounded_rectangle((W_ * 0.18, H_ * 0.80, W_ * 0.82, H_ * 0.98), radius=int(W_ * 0.05), fill=(30, 34, 46, 255),
                        outline=KONTUR, width=lw)
    return _k(im, w, h)


def silkinish(t, t0, kuch=14, davom=0.35):
    """Kadr titrashi: (dx, dy) px (1080 tizimida), t0 dan keyin so'nadi."""
    v = t - t0
    if v < 0 or v > davom:
        return 0.0, 0.0
    a = kuch * (1 - v / davom)
    return a * math.sin(v * 90), a * math.cos(v * 70)
