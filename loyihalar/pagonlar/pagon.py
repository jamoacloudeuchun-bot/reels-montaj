"""Harbiy pagonlar — vektor chizma (4K da tiniq). Faqat matnda aytilgan 13 ta unvon.

Shakl rasmdagidek (asl/unvonlar.jpg): tepasi o'tkir-yumaloq, tepada tugma.
Belgilar matn va rasm bo'yicha:
- safdor: bo'm-bo'sh;
- serjantlar: ko'ndalang chiziqlar (kichik serjant — 2 ta ingichka; serjant — 3 ta ingichka; katta serjant — 1 ta keng);
- kichik ofitserlar: 1 ta bo'ylama chiziq + yulduzlar (2 / 3 / 4);
- katta ofitserlar: 2 ta uzun bo'ylama chiziq + yulduzlar (1 / 2 / 3);
- generallar: tillarang, naqshli maydon + katta yulduzlar (1 / 2 / 3).
Ranglar (rasm oq-qora): askar/ofitser pagoni to'q zaytun, belgilar oltin — dizayn tanlovi.
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw

SS = 3
ZAYTUN = (52, 64, 40, 255)
ZAYTUN_CHET = (30, 38, 24, 255)
OLTIN = (228, 186, 92, 255)
OLTIN_TOQ = (176, 132, 52, 255)
TILLA = (214, 170, 72, 255)
KONTUR = (14, 16, 12, 255)

UNVONLAR = [
    ("safdor", "Safdor"), ("kichik_serjant", "Kichik serjant"), ("serjant", "Serjant"),
    ("katta_serjant", "Katta serjant"), ("leytenant", "Leytenant"), ("katta_leytenant", "Katta leytenant"),
    ("kapitan", "Kapitan"), ("mayor", "Mayor"), ("podpolkovnik", "Podpolkovnik"), ("polkovnik", "Polkovnik"),
    ("general_mayor", "General-mayor"), ("general_leytenant", "General-leytenant"),
    ("general_polkovnik", "General-polkovnik"),
]


def _yulduz(d, cx, cy, r, rang, uchlar=5):
    """Metall yulduz: har bir qirra ikki uchburchakdan — chap tomoni och, o'ng tomoni to'q (bo'rtiq ko'rinish)."""
    tash = []
    for i in range(uchlar * 2):
        a = math.pi / 2 + i * math.pi / uchlar
        rr = r if i % 2 == 0 else r * 0.42
        tash.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    och = tuple(min(255, int(c * 1.25 + 20)) for c in rang[:3]) + (255,)
    toq = tuple(int(c * 0.72) for c in rang[:3]) + (255,)
    for i in range(0, uchlar * 2, 2):
        uch = tash[i]
        chap, ong = tash[(i - 1) % (uchlar * 2)], tash[(i + 1) % (uchlar * 2)]
        d.polygon([(cx, cy), chap, uch], fill=och)
        d.polygon([(cx, cy), uch, ong], fill=toq)
    d.polygon(tash, outline=KONTUR, width=max(1, int(r * 0.08)))


def _shakl(w, h):
    """Pagon kontur nuqtalari: pastda to'g'ri, tepada trapetsiya + yumaloq uch."""
    t = h * 0.16
    return [(0, h), (0, t), (w * 0.18, h * 0.03), (w * 0.5, 0), (w * 0.82, h * 0.03), (w, t), (w, h)]


@lru_cache(maxsize=128)
def pagon(kalit, h, qism=1.0):
    """kalit — unvon; h — balandlik px; qism 0..1 — belgilar qancha chiqqan (animatsiya uchun)."""
    w = int(h * 0.36)
    n = SS
    W_, H_ = w * n, h * n
    pad = int(W_ * 0.06)
    im = Image.new("RGBA", (W_ + 2 * pad, H_ + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    general = kalit.startswith("general")
    maydon = TILLA if general else ZAYTUN
    pts = [(x + pad, y + pad) for x, y in _shakl(W_, H_)]
    d.polygon(pts, fill=maydon, outline=KONTUR)
    d.line(pts + [pts[0]], fill=KONTUR, width=int(W_ * 0.035), joint="curve")
    if general:
        # naqsh: ichki hoshiya va mayda rombsimon to'r
        ich = [(x * 0.84 + (W_ + 2 * pad) * 0.08, y * 0.92 + H_ * 0.06) for x, y in pts]
        d.line(ich + [ich[0]], fill=OLTIN_TOQ, width=int(W_ * 0.02))
        q = W_ * 0.12
        for k in range(-12, 20):
            x0 = pad + k * q
            d.line((x0, pad + H_ * 0.2, x0 + H_, pad + H_ * 1.2), fill=(196, 152, 60, 255), width=max(1, int(W_ * 0.006)))
            d.line((x0 + H_ * 0.0, pad + H_ * 0.2, x0 - H_, pad + H_ * 1.2), fill=(196, 152, 60, 255),
                   width=max(1, int(W_ * 0.006)))
        # naqshni pagon ichiga kesish
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        ch = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ch.paste(im, (0, 0), m)
        im = Image.new("RGBA", im.size, (0, 0, 0, 0))
        im.alpha_composite(ch)
        d = ImageDraw.Draw(im)
        d.line(pts + [pts[0]], fill=KONTUR, width=int(W_ * 0.035), joint="curve")
    cx = pad + W_ / 2
    # tugma
    tr = W_ * 0.085
    d.ellipse((cx - tr, pad + H_ * 0.07 - tr, cx + tr, pad + H_ * 0.07 + tr), fill=OLTIN if not general else OLTIN_TOQ,
              outline=KONTUR, width=max(1, int(W_ * 0.012)))
    belgi = []        # (tur, parametrlar) — tartib bo'yicha chiqadi

    def chiziq_k(y, qalin):      # ko'ndalang (serjant)
        belgi.append(("rect", (pad + W_ * 0.04, pad + H_ * y, pad + W_ * 0.96, pad + H_ * y + H_ * qalin)))

    def chiziq_b(x, y0=0.2, y1=0.98, qalin=0.05):   # bo'ylama (ofitser)
        belgi.append(("rect", (pad + W_ * (x - qalin / 2), pad + H_ * y0, pad + W_ * (x + qalin / 2), pad + H_ * y1)))

    def yulduz(x, y, r):
        belgi.append(("star", (pad + W_ * x, pad + H_ * y, W_ * r)))

    if kalit == "kichik_serjant":
        chiziq_k(0.62, 0.035); chiziq_k(0.70, 0.035)
    elif kalit == "serjant":
        chiziq_k(0.56, 0.035); chiziq_k(0.64, 0.035); chiziq_k(0.72, 0.035)
    elif kalit == "katta_serjant":
        chiziq_k(0.56, 0.16)
    elif kalit in ("leytenant", "katta_leytenant", "kapitan"):
        chiziq_b(0.5, qalin=0.045)
        yulduz(0.25, 0.80, 0.13); yulduz(0.75, 0.80, 0.13)
        if kalit in ("katta_leytenant", "kapitan"):
            yulduz(0.5, 0.64, 0.13)
        if kalit == "kapitan":
            yulduz(0.5, 0.48, 0.13)
    elif kalit in ("mayor", "podpolkovnik", "polkovnik"):
        chiziq_b(0.32, qalin=0.05); chiziq_b(0.68, qalin=0.05)
        if kalit == "mayor":
            yulduz(0.5, 0.66, 0.17)
        else:
            yulduz(0.17, 0.80, 0.15); yulduz(0.83, 0.80, 0.15)
            if kalit == "polkovnik":
                yulduz(0.5, 0.60, 0.15)
    elif general:
        k = {"general_mayor": 1, "general_leytenant": 2, "general_polkovnik": 3}[kalit]
        ys = {1: [0.62], 2: [0.52, 0.76], 3: [0.42, 0.62, 0.82]}[k]
        for y in ys:
            yulduz(0.5, y, 0.22)
    soni = len(belgi)
    for i, (tur, p) in enumerate(belgi):
        if soni and qism < (i + 1) / soni - 1e-6:
            # qisman chiqayotgan belgi: kichrayib paydo bo'ladi
            v = max(0.0, (qism - i / soni) * soni)
            if v <= 0:
                continue
        else:
            v = 1.0
        rang = (24, 28, 40, 255) if general else OLTIN      # rasmdagidek: generallarda to'q, 8 qirrali
        if tur == "rect":
            x0, y0, x1, y1 = p
            cxr, cyr = (x0 + x1) / 2, (y0 + y1) / 2
            d.rectangle((cxr - (cxr - x0) * v, cyr - (cyr - y0) * v, cxr + (x1 - cxr) * v, cyr + (y1 - cyr) * v),
                        fill=OLTIN, outline=KONTUR, width=max(1, int(W_ * 0.01)))
        else:
            x, y, r = p
            _yulduz(d, x, y, r * (0.5 + 0.5 * v) * (1.0 + 0.12 * math.sin(math.pi * v)), rang, 8 if general else 5)
    im = _hajm(im, pts, W_, H_, pad, general)
    out = im.resize((im.width // n, im.height // n), Image.LANCZOS)
    return out


def _hajm(im, pts, W_, H_, pad, general):
    """Hajm: chapdan-tepadan yorug'lik, pastga qarab qorayish (gradient, soya/blur emas);
    ichki tikuv chizig'i (punktir); belgilar ustidan yengil yaltiroq."""
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - pad) / max(1, W_)
    ny = (yy - pad) / max(1, H_)
    # yorug'lik: chap-yuqori +, o'ng-past -
    k = 1.0 + 0.22 * (0.5 - nx) * 0.8 + 0.18 * (0.45 - ny)
    # chetlarda yumaloqlik (bo'rtiq): markazdan uzoqlashganda biroz qorayadi
    k *= 1.0 - 0.18 * np.clip(np.abs(nx - 0.5) * 2 - 0.55, 0, 1)
    a[..., :3] = np.clip(a[..., :3] * k[..., None], 0, 255)
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(out)
    # tikuv: ichki punktir kontur
    ich = []
    cx0 = pad + W_ / 2
    for x, y in pts:
        ich.append((cx0 + (x - cx0) * 0.90, pad + H_ * 0.035 + (y - pad) * 0.955))
    ich.append(ich[0])
    rang = (120, 92, 38, 255) if general else (96, 112, 76, 255)
    q = W_ * 0.035
    for (x0, y0), (x1, y1) in zip(ich, ich[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        for t in range(0, int(L), int(q * 2)):
            u0, u1 = t / L, min(1.0, (t + q) / L)
            d.line((x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0, x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1),
                   fill=rang, width=max(1, int(W_ * 0.012)))
    return out
