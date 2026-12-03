"""Futbol AI tahlil — grafika v2 (oldingi Real–Alaves videosidan boyroq).

Yangi elementlar:
- kamera(): stadion sahnasida sekin "kran" harakati (parallaks: osmon/tribuna/maydon har xil tezlikda).
- chaqnashlar(): tribunada fotoaparat chaqnashlari (tasodifiy, takrorlanuvchan).
- tv_hisob(): teleko'rsatuv uslubidagi hisob paneli (jamoa ranglari chiziqlari, daqiqa).
- stat_karta(): ikki jamoa statistikasi — animatsiyali taqqoslash chiziqlari (zarba, xG, egalik).
- taktika(): yuqoridan ko'rinish — maydon, o'yinchi nuqtalari, animatsiyali pas/zarba strelkalari.
- otish(): diagonal "wipe" o'tish (brend rangida), whoosh bilan.
Hamma narsa vektor (3x supersampling), soya/blur yo'q, matn oq (CLAUDE.md). Klub logotiplari yo'q.
Koordinatalar 1080x1920 tizimida, S — masshtab.
"""
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real_alaves"))
import grafika as g  # noqa: E402

SS = 3
QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
OQ = (255, 255, 255, 255)
PANEL = (8, 14, 40, 250)
AKSENT = (250, 205, 40, 255)


def _ss(w, h):
    return Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def _k(im, w, h):
    return im.resize((int(w), int(h)), Image.LANCZOS)


def _f(yol, o):
    return ImageFont.truetype(yol, int(o))


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def _ease_io(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---------------- kamera (parallaks) ----------------

@lru_cache(maxsize=2)
def _katta_fon(S):
    """Stadionni 12% kattaroq chizamiz — kamera harakati uchun zaxira."""
    f = g.stadion_fon(S)
    k = 1.12
    return f.resize((round(f.width * k), round(f.height * k)), Image.BICUBIC)


def kamera(t, S=2, tezlik=1.0):
    """Sekin kran: yuqoridan pastga va biroz o'ngga, 9 s davrda sinusoidal (silliq, qaytuvchi)."""
    k = _katta_fon(S)
    W, H = 1080 * S, 1920 * S
    zx, zy = k.width - W, k.height - H
    u = 0.5 + 0.5 * math.sin(2 * math.pi * t / 9.0 * tezlik)
    v = 0.5 + 0.5 * math.sin(2 * math.pi * t / 13.0 * tezlik + 1.1)
    x0, y0 = zx * (0.25 + 0.5 * v), zy * (0.20 + 0.6 * u)
    return k.crop((round(x0), round(y0), round(x0) + W, round(y0) + H)), (x0, y0)


def chaqnashlar(im, t, S=2, ofset=(0, 0), soni=14):
    """Tribunada fotoaparat chaqnashlari: har biri 0.12 s, joyi va vaqti takrorlanuvchan."""
    d = ImageDraw.Draw(im)
    rnd = random.Random(int(t * 8))
    for _ in range(soni):
        if rnd.random() > 0.55:
            continue
        x = rnd.uniform(0, 1080 * 1.12) * S - ofset[0]
        y = rnd.uniform(300, 560) * 1.12 * S - ofset[1]
        r = rnd.uniform(3, 7) * S
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 230))
        d.ellipse((x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2), outline=(255, 255, 255, 70), width=S)


# ---------------- TV hisob paneli ----------------

@lru_cache(maxsize=64)
def tv_hisob(w, chap, ong, hisob, daqiqa, rang_chap=(245, 245, 245), rang_ong=(30, 90, 200)):
    """Teleko'rsatuv uslubidagi panel: [rang|JAMOA  1 : 0  JAMOA|rang] + pastda daqiqa."""
    h = int(w * 0.20)
    im = _ss(w, h + w * 0.08)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(H_ * 0.22), fill=PANEL,
                        outline=(255, 255, 255, 80), width=2 * n)
    d.rectangle((W_ * 0.02, H_ * 0.18, W_ * 0.035, H_ * 0.82), fill=rang_chap + (255,))
    d.rectangle((W_ * 0.965, H_ * 0.18, W_ * 0.98, H_ * 0.82), fill=rang_ong + (255,))
    o = H_ * 0.30
    while _f(BOLD, o).getlength(max(chap, ong, key=len)) > W_ * 0.29:
        o -= n
    fi = _f(BOLD, o)
    d.text((W_ * 0.06, H_ / 2), chap, font=fi, fill=OQ, anchor="lm")
    d.text((W_ * 0.94, H_ / 2), ong, font=fi, fill=OQ, anchor="rm")
    d.rounded_rectangle((W_ * 0.38, H_ * 0.12, W_ * 0.62, H_ * 0.88), radius=int(H_ * 0.16), fill=(36, 44, 74, 255))
    d.text((W_ / 2, H_ / 2), hisob, font=_f(QORA, H_ * 0.50), fill=OQ, anchor="mm")
    if daqiqa:
        dw = max(W_ * 0.16, _f(QORA, H_ * 0.26).getlength(daqiqa) + W_ * 0.06)
        d.rounded_rectangle((W_ / 2 - dw / 2, H_ + 6 * n, W_ / 2 + dw / 2, H_ + w * n * 0.075), radius=int(H_ * 0.15),
                            fill=AKSENT)
        d.text((W_ / 2, H_ + 6 * n + (w * n * 0.075 - 6 * n) / 2), daqiqa, font=_f(QORA, H_ * 0.26),
               fill=(8, 14, 40, 255), anchor="mm")
    return _k(im, w, h + w * 0.08)


# ---------------- statistika kartasi ----------------

def stat_karta(w, qatorlar, u, sarlavha="STATISTIKA", chap="RSO", ong="RMA",
               rang_chap=(30, 90, 200), rang_ong=(245, 245, 245)):
    """qatorlar: [(nom, chap_qiymat, ong_qiymat, matn_chap, matn_ong)], u: 0..1 animatsiya.
    Har qator ketma-ket to'ladi (0.12 kechikish bilan)."""
    qh = w * 0.15
    h = int(w * 0.20 + qh * len(qatorlar) + w * 0.04)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.05), fill=PANEL, outline=(255, 255, 255, 80),
                        width=2 * n)
    d.text((W_ / 2, W_ * 0.07), sarlavha, font=_f(QORA, W_ * 0.055), fill=OQ, anchor="mm")
    d.text((W_ * 0.07, W_ * 0.07), chap, font=_f(BOLD, W_ * 0.04), fill=OQ, anchor="lm")
    d.text((W_ * 0.93, W_ * 0.07), ong, font=_f(BOLD, W_ * 0.04), fill=OQ, anchor="rm")
    for i, (nom, a, b, ma, mb) in enumerate(qatorlar):
        uu = _ease((u - i * 0.12) / 0.6)
        y = W_ * 0.17 + i * qh * n
        d.text((W_ / 2, y + qh * n * 0.18), nom, font=_f(BOLD, W_ * 0.038), fill=OQ, anchor="mm")
        d.text((W_ * 0.07, y + qh * n * 0.18), ma, font=_f(QORA, W_ * 0.05), fill=OQ, anchor="lm")
        d.text((W_ * 0.93, y + qh * n * 0.18), mb, font=_f(QORA, W_ * 0.05), fill=OQ, anchor="rm")
        by0, by1 = y + qh * n * 0.42, y + qh * n * 0.58
        mid = W_ / 2
        tot = max(1e-6, a + b)
        L = W_ * 0.42
        d.rounded_rectangle((W_ * 0.07, by0, W_ * 0.93, by1), radius=int((by1 - by0) / 2), fill=(44, 52, 82, 255))
        d.rounded_rectangle((mid - L * a / tot * uu, by0, mid, by1), radius=int((by1 - by0) / 2),
                            fill=rang_chap + (255,))
        d.rounded_rectangle((mid, by0, mid + L * b / tot * uu, by1), radius=int((by1 - by0) / 2),
                            fill=rang_ong + (255,))
    return _k(im, w, h)


# ---------------- taktika taxtasi ----------------

def taktika(w, u, nuqtalar, yollar, sarlavha=""):
    """Yuqoridan ko'rinish (vertikal maydon, hujum yuqoriga). nuqtalar: [(x,y,rang,belgi)] 0..1 koordinatada.
    yollar: [(x0,y0,x1,y1,tur,t0,t1)] — tur 'pas' (punktir) yoki 'zarba' (qalin, sariq); t0..t1 u bo'yicha chiziladi.
    To'p oxirgi faol yo'l bo'ylab harakatlanadi."""
    h = int(w * 1.25)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), radius=int(W_ * 0.05), fill=(30, 110, 55, 255),
                        outline=(255, 255, 255, 120), width=3 * n)
    for i in range(10):
        if i % 2:
            d.rectangle((0, H_ * i / 10, W_, H_ * (i + 1) / 10), fill=(38, 124, 64, 255))
    lw = int(3 * n)
    oq = (225, 240, 228, 255)
    m = W_ * 0.06
    d.rectangle((m, m, W_ - m, H_ - m), outline=oq, width=lw)
    d.line((m, H_ / 2, W_ - m, H_ / 2), fill=oq, width=lw)
    d.ellipse((W_ / 2 - W_ * 0.14, H_ / 2 - W_ * 0.14, W_ / 2 + W_ * 0.14, H_ / 2 + W_ * 0.14), outline=oq, width=lw)
    for yy, s in ((m, 1), (H_ - m, -1)):
        d.rectangle((W_ * 0.22, min(yy, yy + s * H_ * 0.16), W_ * 0.78, max(yy, yy + s * H_ * 0.16)), outline=oq, width=lw)
        d.rectangle((W_ * 0.38, min(yy, yy + s * H_ * 0.06), W_ * 0.62, max(yy, yy + s * H_ * 0.06)), outline=oq, width=lw)
    d.rectangle((W_ * 0.42, m - H_ * 0.02, W_ * 0.58, m), fill=oq)        # darvoza (yuqorida)

    def P(x, y):
        return m + x * (W_ - 2 * m), m + y * (H_ - 2 * m)

    top = None
    for x0, y0, x1, y1, tur, t0, t1 in yollar:
        v = (u - t0) / max(1e-6, t1 - t0)
        if v <= 0:
            continue
        v = _ease_io(min(1.0, v))
        a, b = P(x0, y0), P(x1, y1)
        e = (a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v)
        rang = AKSENT if tur == "zarba" else (255, 255, 255, 235)
        if tur == "pas":
            L = math.hypot(e[0] - a[0], e[1] - a[1])
            q = 18 * n
            for s in range(0, int(L), int(q * 2)):
                k0, k1 = s / max(L, 1), min(1.0, (s + q) / max(L, 1))
                d.line((a[0] + (e[0] - a[0]) * k0, a[1] + (e[1] - a[1]) * k0,
                        a[0] + (e[0] - a[0]) * k1, a[1] + (e[1] - a[1]) * k1), fill=rang, width=int(5 * n))
        else:
            d.line((a, e), fill=rang, width=int(9 * n))
        if v >= 0.98:     # uchi — strelka
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            r = 24 * n
            d.polygon([b, (b[0] - r * math.cos(ang - 0.45), b[1] - r * math.sin(ang - 0.45)),
                       (b[0] - r * math.cos(ang + 0.45), b[1] - r * math.sin(ang + 0.45))], fill=rang)
        if v < 1 or top is None:
            top = e
    for x, y, rang, belgi in nuqtalar:
        cx, cy = P(x, y)
        r = W_ * 0.042
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rang + (255,), outline=(10, 14, 30, 255), width=int(3 * n))
        if belgi:
            d.text((cx, cy), belgi, font=_f(QORA, r * 1.0), anchor="mm",
                   fill=(10, 14, 30, 255) if sum(rang) > 500 else OQ)
    if top is not None:
        b = g.top(int(W_ * 0.06))
        im.alpha_composite(b, (int(top[0] - b.width / 2), int(top[1] - b.height / 2)))
    if sarlavha:
        d.text((W_ / 2, H_ - m * 0.5), sarlavha, font=_f(BOLD, W_ * 0.04), fill=OQ, anchor="mm")
    return _k(im, w, h)


# ---------------- o'tish ----------------

def otish(im, u, S=2, rang=(8, 14, 40)):
    """Diagonal wipe: u 0..0.5 — panel kadrni yopadi, 0.5..1 — ochadi. Chetida sariq chiziq."""
    if u <= 0 or u >= 1:
        return
    W, H = 1080 * S, 1920 * S
    k = _ease_io(u * 2) if u < 0.5 else _ease_io((u - 0.5) * 2)
    q = H * 0.6
    if u < 0.5:
        x = -q + (W + 2 * q) * k
        pts = [(-q, 0), (x, 0), (x - q, H), (-q * 2, H)]
    else:
        x = -q + (W + 2 * q) * k
        pts = [(x, 0), (W + q * 2, 0), (W + q * 2, H), (x - q, H)]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon(pts, fill=rang + (255,))
    e = pts[1] if u < 0.5 else pts[0]
    e2 = pts[2] if u < 0.5 else pts[3]
    d.line((e, e2), fill=AKSENT, width=14 * S)
    im.alpha_composite(lay)
