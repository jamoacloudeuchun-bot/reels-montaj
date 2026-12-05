"""Pagonlar: "Kimning unvoni katta?" — 13 ta pagon (faqat matnda aytilganlari), 4K 60 fps.

Yangi daraja (oldingi videolarga nisbatan):
- kinematografik fon: to'q zaytun gradient, tepadan nur konusi (Screen), suzuvchi zarrachalar (parallaks);
- pagonlar hajmli (gradient yorug'lik, tikuv, metall yulduz) — pagon.py;
- unvon almashganda 3D "ag'darilish" (karta aylanishi), belgilar ketma-ket paydo bo'ladi;
- o'ngda "o'sish zinapoyasi": 13 pog'ona, joriy unvon oltin nuqta bilan ko'tarilib boradi;
- "Kim katta?" — kapitan va mayor yonma-yon, yuqoriga strelka, zoom zarbasi;
- generallarda oltin yaltirash (pagon ichida diagonal nur yo'li);
- yakun: yelka silueti ustida general pagoni + qo'ng'iroqcha (obuna) ikonka.
Qoidalar: safe zona x 150–930, y 230–1595; pop 80→106→100%; matn oq; soya/blur yo'q; SFX faqat grafikaga.
Subtitr: B karaoke (real_alaves modulidan), pastda.

  python animatsiya.py kadr 1.0 ...  |  python animatsiya.py tekshir  |  python animatsiya.py render --tasdiq --audio A --chiqish V
"""
import json
import math
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AQ = Path(__file__).resolve().parent.parent / "real_alaves"
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(AQ))
sys.path.insert(0, str(AQ.parent / "smartuzbek_01"))
import pagon as P  # noqa: E402
import animatsiya_asos as A  # noqa: E402

S = 2
W, H, FPS = 1080 * S, 1920 * S, 60
V = json.load(open("vaqt.json"))
DAVOMIYLIK = V["oxir"]
A.DAVOMIYLIK = DAVOMIYLIK
A.SUB_Y = 1470
SAFE = (150, 230, 930, 1595)

KALITLAR = [k for k, _ in P.UNVONLAR]
UNVON_T = [V["u"][k] for k in KALITLAR]          # har unvon aytiladigan vaqt
PAGON_CX, PAGON_CY, PAGON_H = 470, 770, 720
ZINA_X, ZINA_Y0, ZINA_Y1 = 840, 1150, 400        # pastdan (safdor) tepaga (general-polkovnik)
FLIP = 0.32


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def _alfa(im, a):
    return A._alfa(im, a)


def qoy(im, s, cx, cy, m=1.0, a=1.0, sx=1.0):
    if abs(m - 1) > 1e-3 or abs(sx - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * m * sx)), max(1, round(s.height * m))), Image.BICUBIC)
    s = _alfa(s, a)
    im.alpha_composite(s, (round(cx * S - s.width / 2), round(cy * S - s.height / 2)))


# ---------------- fon ----------------

@lru_cache(maxsize=1)
def fon_asos():
    y, x = np.mgrid[0:H, 0:W]
    y = y / H
    x = x / W
    top, past = np.array([14, 18, 14]), np.array([30, 38, 26])
    k = np.clip(y, 0, 1)[..., None]
    a = top * (1 - k) + past * k
    # nur konusi (tepadan, pagon tomon)
    kon = np.clip(1 - np.abs(x - 0.44) / (0.10 + 0.42 * y), 0, 1) * np.clip(1 - y * 0.9, 0, 1)
    nur = (kon ** 1.6 * 0.30)[..., None]
    a = 255 - (255 - a) * (1 - nur * np.array([0.85, 0.80, 0.60]))
    # yumshoq vinyetka (gradient, blur emas)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.45) ** 2)
    a = a * (1 - 0.35 * np.clip(r - 0.35, 0, 1))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(-30, 60):                         # nozik diagonal to'r (kamuflyaj ishorasi)
        x0 = i * 70 * S
        d.line((x0, 0, x0 + H * 0.5, H), fill=(255, 255, 255, 5), width=S)
    im.alpha_composite(lay)
    return im


@lru_cache(maxsize=1)
def _zarralar():
    rnd = random.Random(3)
    return [(rnd.uniform(0, 1080), rnd.uniform(0, 1920), rnd.uniform(1.2, 3.2), rnd.uniform(8, 26),
             rnd.uniform(0, 6.28)) for _ in range(70)]


def zarrachalar(im, t):
    d = ImageDraw.Draw(im)
    for x, y, r, sp, f in _zarralar():
        yy = (y - sp * t) % 1920
        xx = x + 14 * math.sin(t * 0.6 + f)
        al = int(60 + 50 * math.sin(t * 1.3 + f))
        d.ellipse(((xx - r) * S, (yy - r) * S, (xx + r) * S, (yy + r) * S), fill=(240, 220, 160, al))


def fon(t):
    im = fon_asos().copy()
    zarrachalar(im, t)
    return im


# ---------------- zinapoya ----------------

def zina(im, t, faol):
    """13 pog'ona: bo'lim ranglari (askar/serjant, ofitser, general), joriy pog'ona — oltin nuqta."""
    d = ImageDraw.Draw(im)
    n = len(KALITLAR)
    ys = [ZINA_Y0 + (ZINA_Y1 - ZINA_Y0) * i / (n - 1) for i in range(n)]
    x = ZINA_X
    d.rounded_rectangle(((x - 5) * S, (ZINA_Y1 - 10) * S, (x + 5) * S, (ZINA_Y0 + 10) * S), radius=5 * S,
                        fill=(255, 255, 255, 38))
    if faol is not None:
        k, u = faol
        yf = ys[k - 1] + (ys[k] - ys[k - 1]) * _ease(u) if k > 0 else ys[0]
        d.rounded_rectangle(((x - 5) * S, yf * S, (x + 5) * S, (ZINA_Y0 + 10) * S), radius=5 * S,
                            fill=(228, 186, 92, 255))
    for i, y in enumerate(ys):
        rang = (150, 165, 120, 255) if i < 4 else ((200, 210, 190, 255) if i < 10 else (228, 186, 92, 255))
        on = faol is not None and i <= faol[0]
        r = 9 if on else 6
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=rang if on else (60, 66, 54, 255),
                  outline=(14, 16, 12, 255), width=2 * S)
    if faol is not None:
        k, u = faol
        yf = ys[k - 1] + (ys[k] - ys[k - 1]) * _ease(u) if k > 0 else ys[0]
        puls = 1 + 0.15 * math.sin(t * 6)
        R = 17 * puls
        d.ellipse(((x - R) * S, (yf - R) * S, (x + R) * S, (yf + R) * S), outline=(228, 186, 92, 255), width=3 * S)


# ---------------- pagon sahnasi ----------------

def joriy_unvon(t):
    idx = -1
    for i, tu in enumerate(UNVON_T):
        if t >= tu - FLIP / 2:
            idx = i
    return idx


def oltin_yaltirash(s, t, t0):
    """Generallar: pagon ichida diagonal oq-oltin nur yo'li (2.2 s davr)."""
    u = ((t - t0) % 2.2) / 1.1
    if u > 1:
        return s
    s = s.copy()
    lay = Image.new("RGBA", s.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    w, h = s.size
    x = -w + (w * 3) * u
    d.polygon([(x, 0), (x + w * 0.35, 0), (x + w * 0.35 - h * 0.5, h), (x - h * 0.5, h)], fill=(255, 245, 210, 110))
    m = s.getchannel("A")
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
    s.alpha_composite(lay)
    return s


def pagon_sahna(im, t):
    i = joriy_unvon(t)
    if i < 0:
        return None
    tu = UNVON_T[i]
    kalit = KALITLAR[i]
    # ag'darilish: oldingi pagon kichrayadi (tu-FLIP/2..tu), yangisi ochiladi (tu..tu+FLIP/2)
    if i > 0 and t < tu:
        v = (tu - t) / (FLIP / 2)
        s = P.pagon(KALITLAR[i - 1], PAGON_H * S, 1.0)
        qoy(im, s, PAGON_CX, PAGON_CY, 1.0, 1.0, max(0.02, v))
        return (i - 1, 1.0)
    v = min(1.0, (t - tu) / (FLIP / 2)) if i > 0 else _ease((t - tu) / 0.3)
    qism = min(1.0, max(0.0, (t - tu - 0.05) / 0.55))
    s = P.pagon(kalit, PAGON_H * S, round(qism * 20) / 20)
    if kalit.startswith("general"):
        s = oltin_yaltirash(s, t, tu + 0.5)
    m = 1.0 + 0.04 * math.sin(math.pi * min(1.0, (t - tu) / 0.6))
    qoy(im, s, PAGON_CX, PAGON_CY, m, 1.0, max(0.02, v))
    return (i, min(1.0, (t - tu) / 0.5))


# ---------------- maxsus sahnalar ----------------

@lru_cache(maxsize=1)
def _strelka():
    n = 3
    w, h = 120 * S, 200 * S
    im = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W_, H_ = w * n, h * n
    d.polygon([(W_ / 2, 0), (W_, H_ * 0.45), (W_ * 0.68, H_ * 0.45), (W_ * 0.68, H_), (W_ * 0.32, H_),
               (W_ * 0.32, H_ * 0.45), (0, H_ * 0.45)], fill=(228, 186, 92, 255), outline=(14, 16, 12, 255))
    return im.resize((w, h), Image.LANCZOS)


def hook(im, t):
    """Boshlanish: 13 pagon kichik setkada kaskad bilan paydo bo'ladi ("o'n uchta pagon")."""
    t0 = V["ontrecha"]
    for j, k in enumerate(KALITLAR):
        tj = t0 + j * 0.07
        if t < tj:
            continue
        r, c = divmod(j, 5)
        cx = 230 + c * 155 if r < 2 else 307 + c * 155
        cy = 520 + r * 300
        a = min(1.0, (t - tj) / 0.1)
        if t > V["safdor"] - 0.3:
            a *= max(0.0, (V["safdor"] - t) / 0.3)
        qoy(im, P.pagon(k, 250 * S), cx, cy, A.pop_masshtab((t - tj) / 0.3), a)


def teaser(im, t):
    """0..'13': uch pagon zinapoya bo'lib ko'tariladi (leytenant -> mayor -> general-mayor) — 'kim katta?'."""
    for j, (k, tj) in enumerate((("leytenant", 0.05), ("mayor", 0.88), ("general_mayor", 1.64))):
        if t < tj:
            continue
        a = min(1.0, (t - tj) / 0.1)
        if t > V["ontrecha"] - 0.35:
            a *= max(0.0, (V["ontrecha"] - 0.05 - t) / 0.3)
        qoy(im, P.pagon(k, (420 + j * 90) * S), 300 + j * 240, 900 - j * 110, A.pop_masshtab((t - tj) / 0.3), a)


def mayor_taqqos(im, t):
    """'Kim katta?': kapitan (chapda) va mayor (o'ngda), strelka; 'Mayor!' da mayor zoom."""
    a0 = V["kim_katta"]
    k = min(1.0, (t - a0) / 0.25)
    if t > V["kim_katta_oxir"] - 0.25:
        k *= max(0.0, (V["kim_katta_oxir"] - t) / 0.25)
    m_mayor = A.urg_masshtab(t, [V["mayor2"]]) * (1.08 if t >= V["mayor2"] else 0.92)
    qoy(im, P.pagon("kapitan", 560 * S), 330, 790, 0.92, k)
    qoy(im, P.pagon("mayor", 560 * S, 1.0), 700, 760, m_mayor, k)
    if t >= V["mayor2"]:
        qoy(im, _strelka(), 515, 760, A.pop_masshtab((t - V["mayor2"]) / 0.3), k)


@lru_cache(maxsize=1)
def _nur_maska():
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt((x / S - 540) ** 2 + (y / S - 760) ** 2)
    return np.clip(1 - r / 370, 0, 1) ** 0.8


@lru_cache(maxsize=1)
def _yelka():
    """Yakun: kitel yelkasi silueti (to'q zaytun) + general-polkovnik pagoni ustida."""
    w, h = 760, 520
    n = 3
    im = Image.new("RGBA", (w * S * n, h * S * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W_, H_ = w * S * n, h * S * n
    d.polygon([(0, H_), (0, H_ * 0.55), (W_ * 0.25, H_ * 0.30), (W_ * 0.62, H_ * 0.22), (W_ * 0.70, 0),
               (W_ * 0.82, 0), (W_ * 0.86, H_ * 0.25), (W_, H_ * 0.40), (W_, H_)], fill=(40, 50, 32, 255),
              outline=(14, 16, 12, 255))
    im = im.resize((w * S, h * S), Image.LANCZOS)
    p = P.pagon("general_polkovnik", 430 * S).rotate(-72, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(p, (int(w * S * 0.10), int(h * S * 0.02)))
    return im


@lru_cache(maxsize=1)
def _qongiroq():
    n = 3
    s = 150 * S
    im = Image.new("RGBA", (s * n, s * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    N = s * n
    d.ellipse((0, 0, N - 1, N - 1), fill=(228, 186, 92, 255), outline=(14, 16, 12, 255), width=int(N * 0.03))
    d.pieslice((N * 0.25, N * 0.2, N * 0.75, N * 0.75), 180, 360, fill=(14, 16, 12, 255))
    d.rectangle((N * 0.25, N * 0.47, N * 0.75, N * 0.66), fill=(14, 16, 12, 255))
    d.rectangle((N * 0.2, N * 0.64, N * 0.8, N * 0.70), fill=(14, 16, 12, 255))
    d.ellipse((N * 0.44, N * 0.70, N * 0.56, N * 0.80), fill=(14, 16, 12, 255))
    return im.resize((s, s), Image.LANCZOS)


# ---------------- kadr ----------------

def kadr(t):
    im = fon(t)
    faol = None
    if t < V["ontrecha"] - 0.05:
        teaser(im, t)
    elif t < V["safdor"] - 0.05:
        hook(im, t)
    elif V["kim_katta"] <= t < V["kim_katta_oxir"]:
        mayor_taqqos(im, t)
        faol = (KALITLAR.index("mayor"), 1.0)
    elif t >= V["yelka"]:
        k = min(1.0, (t - V["yelka"]) / 0.3)
        # yakun: eng yuqori pagon katta, oltin yaltirash bilan + orqada oltin nurlar
        nur = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dn = ImageDraw.Draw(nur)
        for j in range(16):
            a0 = j * math.pi / 8 + t * 0.25
            dn.polygon([(540 * S, 760 * S),
                        ((540 + 900 * math.cos(a0)) * S, (760 + 900 * math.sin(a0)) * S),
                        ((540 + 900 * math.cos(a0 + 0.12)) * S, (760 + 900 * math.sin(a0 + 0.12)) * S)],
                       fill=(228, 186, 92, int(26 * k)))
        m = _nur_maska()          # radial so'nish: chetlari yumshoq, safe zona ichida
        nur.putalpha(Image.fromarray((np.asarray(nur.getchannel("A")).astype(np.float32) * m).astype(np.uint8)))
        im.alpha_composite(nur)
        s = oltin_yaltirash(P.pagon("general_polkovnik", 700 * S), t, V["yelka"])
        qoy(im, s, 540, 760, A.pop_masshtab((t - V["yelka"]) / 0.3), k)
        if t >= V["obuna"]:
            qoy(im, _qongiroq(), 540, 1250, A.pop_masshtab((t - V["obuna"]) / 0.3) * (1 + 0.06 * math.sin(t * 9)))
    else:
        faol = pagon_sahna(im, t)
    if V["safdor"] - 0.05 <= t < V["yelka"]:
        zina(im, t, faol)
    A.subtitr(im, t)
    if t > DAVOMIYLIK - 0.25:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (DAVOMIYLIK - t) / 0.25))
    return im.convert("RGB")


def tekshir(qadam=0.1):
    x0, y0, x1, y1 = [v * S for v in SAFE]
    yomon, umumiy = [], [10 ** 9, 10 ** 9, 0, 0]
    for j in range(int(DAVOMIYLIK / qadam)):
        t = j * qadam
        if t > DAVOMIYLIK - 0.25:
            continue
        asos = np.asarray(fon(t).convert("RGB")).astype(np.int16)
        k = np.asarray(kadr(t)).astype(np.int16)
        ys, xs = np.nonzero(np.abs(k - asos).max(2) > 14)
        if len(xs) == 0:
            continue
        bb = (xs.min(), ys.min(), xs.max(), ys.max())
        umumiy = [min(umumiy[0], bb[0]), min(umumiy[1], bb[1]), max(umumiy[2], bb[2]), max(umumiy[3], bb[3])]
        if bb[0] < x0 or bb[1] < y0 or bb[2] > x1 or bb[3] > y1:
            yomon.append((round(t, 1), [int(v / S) for v in bb]))
    return [int(v / S) for v in umumiy], yomon


if __name__ == "__main__":
    buyruq = sys.argv[1]
    if buyruq == "kadr":
        out = Path("kesh/anim_kadr"); out.mkdir(parents=True, exist_ok=True)
        for v in map(float, sys.argv[2:]):
            kadr(v).save(out / f"t{v:05.2f}.png")
            print(out / f"t{v:05.2f}.png")
    elif buyruq == "tekshir":
        umumiy, yomon = tekshir()
        print("umumiy chegaralar:", umumiy, "| chiqib ketgan:", len(yomon), yomon[:12])
    elif buyruq == "render":
        if "--tasdiq" not in sys.argv:
            sys.exit("TO'XTATILDI: render faqat foydalanuvchi tasdig'idan keyin (--tasdiq).")
        audio, chiq = sys.argv[sys.argv.index("--audio") + 1], sys.argv[sys.argv.index("--chiqish") + 1]
        n = round(DAVOMIYLIK * FPS)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
                              "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                              "-profile:v", "high", "-level", "5.2",
                              "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", chiq],
                             stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(kadr(i / FPS).tobytes())
            if i % 300 == 0:
                print(f"{i}/{n}", flush=True)
        p.stdin.close()
        sys.exit(p.wait())
