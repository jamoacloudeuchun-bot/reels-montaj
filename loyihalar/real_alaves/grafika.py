"""Real Madrid 1:2 Alaves: dasturda chiziladigan grafika (vektor uslub, 4K da tiniq).

- stadion_fon(): kechki stadion — osmon, projektorlar (radial nur, Screen), tribunalar va tomoshabinlar,
  yashil maydon (chiziqli o'tlar), markazda darvoza (to'ri bilan). Klub logotiplari yo'q.
- top(d): futbol to'pi spraiti. darvoza_maskasi(): to'p to'rga kirganda tirgak/to'r oldinda qolishi uchun.
- topchi(poza, vizem, yumuq, h): personaj To'pchi — jonli futbol to'pi, quloqchin-mikrofon, hushtak.
Barcha shakllar 3x kattalikda chizilib, kichraytiriladi (silliq chetlar). Soya/blur yo'q.
Koordinatalar 1080x1920 tizimida; S — masshtab (2 = 4K).
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 3  # supersampling

QORA = (18, 20, 28, 255)
OQ = (255, 255, 255, 255)
KONTUR = (12, 14, 24, 255)

# darvoza (1080 koordinatalarida): chap, tepa, o'ng, past
DARVOZA = (330, 560, 750, 800)


def _ss(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def _kichray(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=2)
def stadion_fon(S=2):
    W, H = 1080 * S, 1920 * S
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    im = np.zeros((H, W, 3))
    # osmon: tepada to'q, ufqda binafsharang-ko'k
    osmon_top, osmon_past = np.array([6, 8, 24]), np.array([30, 34, 78])
    k = np.clip(y / 0.30, 0, 1)
    im[:] = (osmon_top * (1 - k) + osmon_past * k)[:, :, :] if False else 0
    im += (osmon_top * (1 - k[..., None]) + osmon_past * k[..., None])
    # projektor nuri (Screen): ikki yondan
    for cx, cy in ((0.08, 0.10), (0.92, 0.10)):
        r = np.sqrt(((x - cx) / 0.55) ** 2 + ((y - cy) / 0.35) ** 2)
        nur = np.clip(1 - r, 0, 1) ** 2.2 * 0.55
        im = 255 - (255 - im) * (1 - nur[..., None] * np.array([0.95, 0.95, 1.0]))
    img = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # tribunalar: y 300..560 (1080 tizim), 4 qavat
    rnd = random.Random(11)
    qavatlar = [(300, 365, (40, 42, 58)), (365, 430, (48, 50, 68)), (430, 495, (56, 58, 78)), (495, 560, (64, 66, 88))]
    for y0, y1, rang in qavatlar:
        d.rectangle((0, y0 * S, W, y1 * S), fill=rang + (255,))
        d.line((0, y1 * S, W, y1 * S), fill=(90, 92, 120, 255), width=max(1, S))
        # tomoshabinlar: mayda nuqtalar (asosan oq, biroz ko'k va boshqa ranglar)
        for _ in range(int(W / S * 1.4)):
            px = rnd.uniform(0, W)
            py = rnd.uniform(y0 * S + 6 * S, y1 * S - 6 * S)
            r = rnd.uniform(2.2, 3.4) * S
            c = rnd.choices([(235, 235, 240), (40, 90, 200), (200, 60, 60), (240, 200, 60), (150, 150, 165)],
                            weights=[55, 15, 6, 6, 18])[0]
            d.ellipse((px - r, py - r, px + r, py + r), fill=c + (255,))
    # reklama polosasi
    d.rectangle((0, 560 * S, W, 590 * S), fill=(20, 24, 48, 255))
    # maydon: 590..1920, kesma chiziqli o'tlar
    for i, y0 in enumerate(range(590, 1920, 70)):
        rang = (38, 128, 58) if i % 2 == 0 else (46, 146, 66)
        d.rectangle((0, y0 * S, W, min(1920, y0 + 70) * S), fill=rang + (255,))
    # chiziqlar (perspektivada): darvoza chizig'i, jarima maydoni, 11 m nuqta
    lw = 4 * S
    oq = (240, 245, 240, 255)
    d.line((0, 800 * S, W, 800 * S), fill=oq, width=lw)                       # darvoza chizig'i
    d.polygon([(250 * S, 800 * S), (830 * S, 800 * S), (900 * S, 880 * S), (180 * S, 880 * S)], outline=oq, width=lw)
    d.polygon([(80 * S, 800 * S), (1000 * S, 800 * S), (1080 * S, 1060 * S), (0, 1060 * S)], outline=oq, width=lw)
    d.ellipse((530 * S, 985 * S, 550 * S, 997 * S), fill=oq)                  # 11 metr nuqtasi
    d.arc((380 * S, 960 * S, 700 * S, 1160 * S), 20, 160, fill=oq, width=lw)  # jarima yoyi
    # darvoza: to'r (orqa) + tirgaklar
    img.alpha_composite(darvoza_qatlam(S))
    return img


@lru_cache(maxsize=2)
def darvoza_qatlam(S=2, faqat_tirgak=False):
    W, H = 1080 * S, 1920 * S
    l, t, r, b = [v * S for v in DARVOZA]
    im = Image.new("RGBA", (W * SS // S * S, H), (0, 0, 0, 0)) if False else Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if not faqat_tirgak:
        # to'r: orqa devor biroz kichikroq (chuqurlik), katak chiziqlar
        ch = 40 * S
        d.rectangle((l + ch, t + ch * 0.6, r - ch, b - 10 * S), fill=(255, 255, 255, 28))
        for xx in range(int(l), int(r), 14 * S):
            d.line((xx, t, xx + (ch if xx < (l + r) / 2 else -ch) * 0.3, b), fill=(235, 240, 245, 120), width=max(1, S))
        for yy in range(int(t), int(b), 14 * S):
            d.line((l, yy, r, yy), fill=(235, 240, 245, 110), width=max(1, S))
    tw = 12 * S
    d.rectangle((l - tw / 2, t - tw / 2, r + tw / 2, t + tw / 2), fill=OQ)           # to'sin
    d.rectangle((l - tw / 2, t - tw / 2, l + tw / 2, b), fill=OQ)                   # chap tirgak
    d.rectangle((r - tw / 2, t - tw / 2, r + tw / 2, b), fill=OQ)                   # o'ng tirgak
    return im


@lru_cache(maxsize=128)
def top(diam, markaz=True):
    """Futbol to'pi spraiti (oq, qora beshburchaklar), diam px."""
    n = diam * SS
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = n / 2
    R = n / 2 - n * 0.04
    d.ellipse((c - R, c - R, c + R, c + R), fill=OQ, outline=KONTUR, width=max(2, int(n * 0.05)))

    def beshburchak(cx, cy, r, burchak=0):
        pts = [(cx + r * math.cos(math.radians(burchak + 90 + 72 * i)),
                cy - r * math.sin(math.radians(burchak + 90 + 72 * i))) for i in range(5)]
        d.polygon(pts, fill=QORA)

    if markaz:
        beshburchak(c, c, R * 0.30)
    for i in range(5):
        a = math.radians(90 + 72 * i + 36)
        beshburchak(c + R * 0.78 * math.cos(a), c - R * 0.78 * math.sin(a), R * 0.22, 36)
    # chet beshburchaklarni doira bilan kesish
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).ellipse((c - R, c - R, c + R, c + R), fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(m))))
    d = ImageDraw.Draw(im)
    d.ellipse((c - R, c - R, c + R, c + R), outline=KONTUR, width=max(2, int(n * 0.05)))
    if markaz:   # yaltiroq nuqta (faqat oddiy to'pda)
        d.ellipse((c - R * 0.55, c - R * 0.62, c - R * 0.25, c - R * 0.40), fill=(255, 255, 255, 200))
    return _kichray(im, diam, diam)


# ---------------- personaj: To'pchi ----------------

POZALAR = ("salom", "korsat", "boshini_ushla", "hayron", "oyla", "pastga")


@lru_cache(maxsize=256)
def topchi(poza, vizem="X", yumuq=False, h=520):
    """To'pchi spraiti. h — umumiy balandlik (px). Oyoqlari pastki chetda."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "smartuzbek_01"))
    from lab_sinov import ogiz

    n = h * SS
    w = int(n * 0.95)
    im = Image.new("RGBA", (w, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(3, int(n * 0.012))
    R = n * 0.30                      # to'p-tana radiusi
    cx, cy = w / 2, n * 0.40
    # oyoqlar va butsilar
    for s in (-1, 1):
        x0 = cx + s * R * 0.35
        d.line((x0, cy + R * 0.85, x0, n * 0.92), fill=KONTUR, width=int(lw * 2.4))
        d.rounded_rectangle((x0 - R * 0.30 + (s * R * 0.1), n * 0.90, x0 + R * 0.30 + (s * R * 0.1), n * 0.985),
                            radius=R * 0.12, fill=(30, 32, 40, 255), outline=KONTUR, width=lw)
        d.line((x0 - R * 0.22 + s * R * 0.1, n * 0.975, x0 + R * 0.22 + s * R * 0.1, n * 0.975),
               fill=(60, 170, 80, 255), width=lw)
    # qo'llar (pozaga qarab)
    def qol(x0, y0, x1, y1):
        d.line((x0, y0, x1, y1), fill=KONTUR, width=int(lw * 2.4))
        r = R * 0.21
        d.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), fill=OQ, outline=KONTUR, width=lw)

    yelka_y = cy + R * 0.15
    chap, ong = (cx - R * 0.92, yelka_y), (cx + R * 0.92, yelka_y)
    qollar = {
        "salom": [(chap, (cx - R * 1.35, cy + R * 0.55)), (ong, (cx + R * 1.45, cy - R * 0.75))],
        "korsat": [(chap, (cx - R * 1.35, cy + R * 0.55)), (ong, (cx + R * 1.65, cy + R * 0.05))],
        "boshini_ushla": [(chap, (cx - R * 1.12, cy - R * 0.78)), (ong, (cx + R * 1.12, cy - R * 0.78))],
        "hayron": [(chap, (cx - R * 1.55, cy - R * 0.25)), (ong, (cx + R * 1.55, cy - R * 0.25))],
        "oyla": [(chap, (cx - R * 1.35, cy + R * 0.55)), (ong, (cx + R * 0.55, cy + R * 0.92))],
        "pastga": [(chap, (cx - R * 1.35, cy + R * 0.55)), (ong, (cx + R * 1.35, cy + R * 1.25))],
    }[poza]
    # tana: futbol to'pi (markaziy beshburchaksiz — yuz uchun toza joy)
    tsz = int(2 * R)
    tana = top(max(8, tsz // SS), False).resize((tsz, tsz), Image.LANCZOS)
    im.alpha_composite(tana, (int(cx - R), int(cy - R)))
    for (a, b) in qollar:
        qol(a[0], a[1], b[0], b[1])
    # ko'zlar
    for s in (-1, 1):
        ex, ey = cx + s * R * 0.28, cy - R * 0.08
        rx, ry = R * 0.17, R * 0.22
        if yumuq:
            d.arc((ex - rx, ey - ry * 0.4, ex + rx, ey + ry * 0.9), 200, 340, fill=KONTUR, width=int(lw * 1.4))
        else:
            d.ellipse((ex - rx, ey - ry, ex + rx, ey + ry), fill=OQ, outline=KONTUR, width=lw)
            pr = rx * 0.62
            py = ey + (-ry * 0.25 if poza == "oyla" else ry * 0.1)
            d.ellipse((ex - pr, py - pr, ex + pr, py + pr), fill=QORA)
            d.ellipse((ex - pr * 0.45, py - pr * 0.6, ex - pr * 0.05, py - pr * 0.2), fill=OQ)
        # qoshlar
        qy = ey - ry * (1.55 if poza == "hayron" else 1.25)
        qiy = -0.18 if poza == "boshini_ushla" else (0.12 if poza == "hayron" else 0)
        d.line((ex - rx * 1.1, qy + s * qiy * R * 0.3 * -1, ex + rx * 1.1, qy - s * qiy * R * 0.3 * -1),
               fill=KONTUR, width=int(lw * 2.2))
    # quloqchin + mikrofon (chap tomonda)
    d.arc((cx - R * 1.02, cy - R * 1.02, cx + R * 1.02, cy + R * 0.2), 190, 350, fill=KONTUR, width=int(lw * 2))
    for s in (-1, 1):
        hx = cx + s * R * 0.98
        d.rounded_rectangle((hx - R * 0.13, cy - R * 0.38, hx + R * 0.13, cy + R * 0.02), radius=R * 0.06,
                            fill=(60, 170, 80, 255), outline=KONTUR, width=lw)
    d.line((cx - R * 0.95, cy - R * 0.05, cx - R * 0.45, cy + R * 0.42), fill=KONTUR, width=int(lw * 1.4))
    d.ellipse((cx - R * 0.52, cy + R * 0.36, cx - R * 0.36, cy + R * 0.52), fill=QORA)
    # hushtak (bo'yinda)
    d.line((cx - R * 0.2, cy + R * 0.62, cx, cy + R * 0.85, cx + R * 0.2, cy + R * 0.62), fill=KONTUR, width=lw)
    d.rounded_rectangle((cx - R * 0.10, cy + R * 0.80, cx + R * 0.14, cy + R * 0.95), radius=R * 0.04,
                        fill=(250, 200, 40, 255), outline=KONTUR, width=lw)
    out = _kichray(im, w // SS, h)
    # og'iz (vektor vizem)
    m = ogiz(vizem, k=(R / SS) / 60)
    out.alpha_composite(m, (int(cx / SS - m.width / 2), int((cy + R * 0.34) / SS - m.height / 2)))
    return out



# ---------------- ekran grafikalari (karta, tablo, VAR, kartochkalar, seriya) ----------------
from PIL import ImageFont  # noqa: E402

SHRIFT_QORA = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
SHRIFT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
PANEL = (8, 14, 40, 242)
CHIZIQ = (255, 255, 255, 60)
YASHIL = (60, 200, 90, 255)
QIZIL = (230, 50, 60, 255)
SARIQ = (250, 205, 40, 255)


def _f(yol, o):
    return ImageFont.truetype(yol, o)


def _matn(d, xy, matn, f, fill=OQ, anchor="mm"):
    d.text(xy, matn, font=f, fill=fill, anchor=anchor)


@lru_cache(maxsize=32)
def tablo(w, chap="REAL MADRID", ong="ALAVÉS", hisob="1 : 2"):
    """Hisob tablosi: to'q panel, oq matn (CLAUDE.md: matn oq)."""
    h = int(w * 0.36)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    d.rounded_rectangle((0, 0, w * n - 1, h * n - 1), radius=int(h * n * 0.18), fill=PANEL,
                        outline=(255, 255, 255, 90), width=3 * n)
    fi = _f(SHRIFT_BOLD, int(h * n * 0.15))
    fh = _f(SHRIFT_QORA, int(h * n * 0.42))
    _matn(d, (w * n * 0.22, h * n * 0.30), chap, fi)
    _matn(d, (w * n * 0.78, h * n * 0.30), ong, fi)
    _matn(d, (w * n * 0.5, h * n * 0.62), hisob, fh)
    d.line((w * n * 0.08, h * n * 0.88, w * n * 0.92, h * n * 0.88), fill=CHIZIQ, width=2 * n)
    return _kichray(im, w, h)


@lru_cache(maxsize=64)
def raqam_karta(w, raqam, izoh):
    """Katta raqam + izoh (masalan: 24 / zarba)."""
    h = int(w * 0.62)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    d.rounded_rectangle((0, 0, w * n - 1, h * n - 1), radius=int(h * n * 0.16), fill=PANEL,
                        outline=(255, 255, 255, 90), width=3 * n)
    _matn(d, (w * n / 2, h * n * 0.42), str(raqam), _f(SHRIFT_QORA, int(h * n * 0.52)))
    _matn(d, (w * n / 2, h * n * 0.82), izoh, _f(SHRIFT_BOLD, int(h * n * 0.15)))
    return _kichray(im, w, h)


@lru_cache(maxsize=64)
def zarba_belgisi(d_px, holat):
    """24 zarba to'ri uchun belgi: 'kutish' (to'p), 'xato' (xira to'p + qizil x), 'gol' (yashil halqali to'p)."""
    b = top(d_px).copy()
    if holat == "kutish":
        return b
    im = Image.new("RGBA", (d_px, d_px), (0, 0, 0, 0))
    if holat == "xato":
        b.putalpha(b.getchannel("A").point(lambda v: int(v * 0.35)))
        im.alpha_composite(b)
        s = _ss(d_px, d_px)
        dd = ImageDraw.Draw(s)
        n = d_px * SS
        lw = max(2, int(n * 0.12))
        dd.line((n * 0.2, n * 0.2, n * 0.8, n * 0.8), fill=QIZIL, width=lw)
        dd.line((n * 0.8, n * 0.2, n * 0.2, n * 0.8), fill=QIZIL, width=lw)
        im.alpha_composite(_kichray(s, d_px, d_px))
        return im
    s = _ss(d_px, d_px)
    dd = ImageDraw.Draw(s)
    n = d_px * SS
    dd.ellipse((0, 0, n - 1, n - 1), outline=YASHIL, width=max(2, int(n * 0.10)))
    im.alpha_composite(b)
    im.alpha_composite(_kichray(s, d_px, d_px))
    return im


@lru_cache(maxsize=16)
def var_monitor(w, holat="bo'sh"):
    """VAR monitori: ekranda 'VAR' yoki 'PENALTI' ustidan chiziq."""
    h = int(w * 0.78)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    W_, H_ = w * n, h * n
    d.rounded_rectangle((W_ * 0.02, H_ * 0.02, W_ * 0.98, H_ * 0.74), radius=int(H_ * 0.05), fill=(25, 28, 38, 255),
                        outline=KONTUR, width=5 * n)
    d.rectangle((W_ * 0.07, H_ * 0.08, W_ * 0.93, H_ * 0.66), fill=(16, 40, 90, 255))
    d.rectangle((W_ * 0.45, H_ * 0.74, W_ * 0.55, H_ * 0.88), fill=(40, 42, 52, 255))
    d.rounded_rectangle((W_ * 0.25, H_ * 0.88, W_ * 0.75, H_ * 0.97), radius=int(H_ * 0.03), fill=(40, 42, 52, 255))
    _matn(d, (W_ * 0.5, H_ * 0.28), "VAR", _f(SHRIFT_QORA, int(H_ * 0.20)))
    _matn(d, (W_ * 0.5, H_ * 0.52), "PENALTI", _f(SHRIFT_BOLD, int(H_ * 0.11)))
    if holat == "bekor":
        d.line((W_ * 0.22, H_ * 0.58, W_ * 0.78, H_ * 0.44), fill=QIZIL, width=int(H_ * 0.035))
    return _kichray(im, w, h)


@lru_cache(maxsize=16)
def kartochka(w, rang):
    h = int(w * 1.4)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    d.rounded_rectangle((0, 0, w * n - 1, h * n - 1), radius=int(w * n * 0.12),
                        fill=SARIQ if rang == "sariq" else QIZIL, outline=KONTUR, width=4 * n)
    return _kichray(im, w, h)


@lru_cache(maxsize=64)
def seriya_halqa(d_px, holat):
    """G'alaba seriyasi halqasi: 'g' — yashil (G'), 'm' — qizil (M, mag'lubiyat)."""
    im = _ss(d_px, d_px)
    d = ImageDraw.Draw(im)
    n = d_px * SS
    d.ellipse((0, 0, n - 1, n - 1), fill=YASHIL if holat == "g" else QIZIL, outline=KONTUR, width=max(2, int(n * 0.06)))
    _matn(d, (n / 2, n / 2), "G‘" if holat == "g" else "M", _f(SHRIFT_QORA, int(n * 0.46)))
    return _kichray(im, d_px, d_px)


@lru_cache(maxsize=16)
def jadval_qator(w, orin, nom):
    h = int(w * 0.17)
    im = _ss(w, h)
    d = ImageDraw.Draw(im)
    n = SS
    d.rounded_rectangle((0, 0, w * n - 1, h * n - 1), radius=int(h * n * 0.25), fill=PANEL,
                        outline=(255, 255, 255, 90), width=3 * n)
    d.rounded_rectangle((h * n * 0.15, h * n * 0.15, h * n * 0.95, h * n * 0.85), radius=int(h * n * 0.2),
                        fill=(40, 52, 90, 255))
    _matn(d, (h * n * 0.55, h * n * 0.5), str(orin), _f(SHRIFT_QORA, int(h * n * 0.5)))
    _matn(d, (h * n * 1.25, h * n * 0.5), nom, _f(SHRIFT_BOLD, int(h * n * 0.42)), anchor="lm")
    return _kichray(im, w, h)
