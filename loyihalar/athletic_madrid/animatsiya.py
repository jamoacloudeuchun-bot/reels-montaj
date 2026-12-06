"""Athletic 1:1 Real Madrid — "Kim xato qildi?" (Futbol AI tahlil, grafika v3, 4K 60 fps).

Yangi (oldingi videolarga nisbatan): VAR xonasi (kartochka sariqdan qizilga ag'dariladi + kadr titrashi),
"o'n kishi" sxemasi (11 nuqtadan biri X bilan o'chadi), zarbalar xaritasi (18 va 9 — kaskad),
gol sxemasida xato qilingan joy qizil halqa bilan, "qutqarganlar" sahnasi (Xeysen goli + Kurtua qo'lqopi).
Qayta ishlatiladi: grafika v2 (kamera, chaqnash, TV hisob, statistika, taktika, o'tish), To'pchi, karaoke subtitr.
Taktika/xarita joylashuvlari sxematik; sonlar va voqealar manbalardan (FAKTLAR.md).
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(BASE / "real_sociedad"))
sys.path.insert(0, str(BASE / "real_alaves"))
sys.path.insert(0, str(BASE / "smartuzbek_01"))
import grafika3 as X  # noqa: E402
import grafika2 as G  # noqa: E402
import animatsiya_asos as A  # noqa: E402
import zarba as z  # noqa: E402

g = G.g
S = A.S
W, H, FPS = A.W, A.H, A.FPS
V = json.load(open("vaqt.json"))
DAVOMIYLIK = V["oxir"]
A.DAVOMIYLIK = DAVOMIYLIK
SAFE = (150, 230, 930, 1595)
ATH, RMA = X.ATH, X.RMA

A.POZALAR[:] = [(0.05, "hayron"), (V["sabab1"], "boshini_ushla"), (V["sabab2"], "korsat"),
                (V["sabab3"], "oyla"), (V["qutqargan"], "salom"), (V["natija"], "korsat"), (V["cta"], "pastga")]

SAHNALAR = [(0.0, V["sabab1"], "hook"), (V["sabab1"], V["sabab2"], "var"), (V["sabab2"], V["sabab3"], "laporte"),
            (V["sabab3"], V["qutqargan"], "zarbalar"), (V["qutqargan"], V["kurtua"], "xeysen"),
            (V["kurtua"], V["natija"], "kurtua"), (V["natija"], V["cta"], "natija"), (V["cta"], DAVOMIYLIK, "cta")]
OTISH = {"var", "laporte", "zarbalar", "xeysen", "natija"}
TAXTA_W, TAXTA_CY = 560, 712


def qoy(im, s, cx, cy, m=1.0, a=1.0):
    if abs(m - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * m)), max(1, round(s.height * m))), Image.BICUBIC)
    s = A._alfa(s, a)
    im.alpha_composite(s, (round(cx * S - s.width / 2), round(cy * S - s.height / 2)))


def kirish(t, t0, s1):
    if t < t0:
        return None
    a = min(1.0, (t - t0) / 0.10)
    if t > s1 - 0.25:
        a *= max(0.0, (s1 - t) / 0.25)
    return A.pop_masshtab((t - t0) / 0.30), a


def sahna(t):
    for a, b, tur in SAHNALAR:
        if a <= t < b:
            return a, b, tur
    return SAHNALAR[-1]


def fon(t, tur):
    if tur in ("hook", "natija", "cta"):
        im, of = G.kamera(t, S)
        im = im.convert("RGBA")
        G.chaqnashlar(im, t, S, of)
        return im
    return g.stadion_fon(S).copy()


def taxta_nuqta(x, y):
    """taktika() ichidagi 0..1 koordinata -> 1080 kadr koordinatasi (TAXTA_W, TAXTA_CY bo'yicha)."""
    w, h = TAXTA_W, TAXTA_W * 1.25
    m = w * 0.06
    return (540 - w / 2 + m + x * (w - 2 * m), TAXTA_CY - h / 2 + m * 1.25 + y * (h - 2 * m * 1.25))


def halqa(im, cx, cy, r, t, rang=(226, 38, 48, 255)):
    d = ImageDraw.Draw(im)
    rr = r * (1 + 0.12 * math.sin(t * 8))
    d.ellipse(((cx - rr) * S, (cy - rr) * S, (cx + rr) * S, (cy + rr) * S), outline=rang, width=5 * S)


def kadr(t):
    a, b, tur = sahna(t)
    im = fon(t, tur)
    dx, dy = 0.0, 0.0
    if tur == "hook":
        k = kirish(t, 0.1, b)
        if k:
            u = (t - V["on_kishi"]) / 0.5
            qoy(im, X.jamoa_sxema(480 * S, max(0.0, u)), 540, 640, k[0], k[1])
        k = kirish(t, V["bir_bir"], b)
        if k:
            qoy(im, G.tv_hisob(640 * S, "ATHLETIC", "REAL MADRID", "1 : 1", "", ATH, RMA), 540, 1000, k[0], k[1])
        dx, dy = X.silkinish(t, V["on_kishi"])
    elif tur == "var":
        u = min(1.0, max(0.0, (t - V["qizil"]) / 0.35))
        k = kirish(t, a + 0.05, b)
        if k:
            m = k[0] * A.urg_masshtab(t, [V["qizil"]])
            qoy(im, X.var_xona(640 * S, u), 540, 640, m, k[1])
        dx, dy = X.silkinish(t, V["qizil"] + 0.35, 18)
    elif tur == "laporte":
        nq = [(1.0, 0.0, ATH, ""), (0.85, 0.24, ATH, ""), (0.48, 0.10, ATH, ""),
              (0.55, 0.14, RMA, ""), (0.38, 0.13, RMA, ""), (0.62, 0.08, RMA, "")]
        yl = [(1.0, 0.0, 0.85, 0.24, "pas", 0.0, 0.25), (0.85, 0.24, 0.48, 0.10, "pas", 0.30, 0.60),
              (0.48, 0.10, 0.52, 0.0, "zarba", 0.65, 0.85)]
        u = (t - V["laporte"] + 0.4) / 2.0
        k = kirish(t, a + 0.05, b)
        if k:
            qoy(im, G.taktika(TAXTA_W * S, max(0.0, u), nq, yl), 540, TAXTA_CY, k[0], k[1])
            if u > 0.6:
                cx, cy = taxta_nuqta(0.48, 0.10)
                halqa(im, cx, cy, 34, t)
            if u > 0.9:
                kk = kirish(t, V["laporte"] - 0.4 + 2.0 * 0.9, b)
                qoy(im, G.tv_hisob(500 * S, "ATH", "RMA", "1 : 0", "", ATH, RMA), 540, 310, kk[0], kk[1])
    elif tur == "zarbalar":
        k = kirish(t, V["toqqiz"] - 0.1, b)
        if k:
            qoy(im, X.zarba_xarita(360 * S, (t - V["toqqiz"]) / 0.8, "rma"), 345, 460, k[0], k[1])
        k = kirish(t, V["on_sakkiz"] - 0.1, b)
        if k:
            qoy(im, X.zarba_xarita(360 * S, (t - V["on_sakkiz"]) / 1.0, "ath"), 735, 460, k[0], k[1])
        k = kirish(t, V["toqqiz"] + 0.3, b)
        if k:
            u = (t - V["toqqiz"] - 0.3) / 1.6
            st = [("Zarbalar", 18, 9, "18", "9"), ("Darvozaga", 5, 3, "5", "3")]
            qoy(im, G.stat_karta(620 * S, st, u, "ZARBALAR", "ATH", "RMA", ATH, RMA), 540, 860, k[0], k[1])
        k = kirish(t, a + 0.05, V["toqqiz"] - 0.1)
        if k:   # "Mbappe zaxirada" — zaxira skameykasi belgisi: to'p skameykada
            qoy(im, _skameyka(), 540, 640, k[0], k[1])
    elif tur == "xeysen":
        nq = [(1.0, 0.0, RMA, ""), (0.5, 0.09, RMA, ""), (0.42, 0.12, ATH, ""), (0.6, 0.12, ATH, "")]
        yl = [(1.0, 0.0, 0.5, 0.09, "pas", 0.0, 0.40), (0.5, 0.09, 0.45, 0.0, "zarba", 0.5, 0.75)]
        u = (t - V["xeysen"] + 0.2) / 1.8
        k = kirish(t, a + 0.05, b)
        if k:
            qoy(im, G.taktika(TAXTA_W * S, max(0.0, u), nq, yl), 540, TAXTA_CY, k[0], k[1])
            if u > 0.55:
                cx, cy = taxta_nuqta(0.5, 0.09)
                halqa(im, cx, cy, 34, t, X.OLTIN)
            if u > 0.8:
                kk = kirish(t, V["xeysen"] - 0.2 + 1.8 * 0.8, b)
                qoy(im, G.tv_hisob(500 * S, "ATH", "RMA", "1 : 1", "", ATH, RMA), 540, 310, kk[0], kk[1])
    elif tur == "kurtua":
        # zarba darvozaga uchadi, oltin qo'lqop qaytaradi
        t0 = V["kurtua"] + 0.15
        if t0 <= t < t0 + 0.9:
            z.chiz(im, t, t0, "gol" if t < t0 + 0.4 else "tirgak", S, (700, 1250), dur=0.45)
        k = kirish(t, t0 + 0.35, b)
        if k:
            m = k[0] * A.urg_masshtab(t, [t0 + 0.45])
            cx, cy = g.DARVOZA[0] / 2 + g.DARVOZA[2] / 2 + 60, g.DARVOZA[1] + 90
            qoy(im, X.qolqop(200 * S), cx, cy, m, k[1])
    elif tur == "natija":
        qoy(im, G.tv_hisob(700 * S, "ATHLETIC", "REAL MADRID", "1 : 1", "FINAL", ATH, RMA), 540, 345)
        k = kirish(t, V["sakkiz"], b)
        if k:
            qoy(im, g.raqam_karta(300 * S, "−8", "OCHKO"), 540, 700, k[0] * A.urg_masshtab(t, [V["sakkiz"]]), k[1])
    elif tur == "cta":
        k = kirish(t, a + 0.3, b + 1)
        if k:
            qoy(im, A._savol(), 540, 600, k[0], k[1])
    if tur in OTISH and t - a < 0.6:
        G.otish(im, (t - a + 0.3) / 0.6 if t - a < 0.3 else 0.5 + (t - a - 0.3) / 0.6, S)
    A.personaj(im, t)
    A.subtitr(im, t)
    if abs(dx) > 0.01 or abs(dy) > 0.01:
        im = Image.fromarray(np.roll(np.asarray(im), (int(dy * S), int(dx * S)), axis=(0, 1)))
    if t > DAVOMIYLIK - 0.25:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (DAVOMIYLIK - t) / 0.25))
    return im.convert("RGB")


_SK = {}


def _skameyka():
    if "s" not in _SK:
        n = 3
        w, h = 520 * S, 260 * S
        im = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        W_, H_ = w * n, h * n
        d.rounded_rectangle((0, H_ * 0.05, W_, H_ * 0.55), radius=int(H_ * 0.12), fill=(30, 36, 60, 235),
                            outline=(255, 255, 255, 120), width=3 * n)
        d.rectangle((W_ * 0.06, H_ * 0.55, W_ * 0.94, H_ * 0.68), fill=(70, 74, 90, 255))
        for x in (0.1, 0.88):
            d.rectangle((W_ * x, H_ * 0.68, W_ * (x + 0.03), H_ * 0.98), fill=(70, 74, 90, 255))
        im = im.resize((w, h), Image.LANCZOS)
        b = g.top(110 * S)
        im.alpha_composite(b, (w // 2 - b.width // 2, int(h * 0.55) - b.height))
        _SK["s"] = im
    return _SK["s"]


def tekshir(qadam=0.1):
    x0, y0, x1, y1 = [v * S for v in SAFE]
    yomon = []
    saqla = G.chaqnashlar
    G.chaqnashlar = lambda *a, **k: None
    try:
        for j in range(int(DAVOMIYLIK / qadam)):
            t = j * qadam
            a, b, tur = sahna(t)
            if (tur in OTISH and t - a < 0.6) or t > DAVOMIYLIK - 0.25 or tur == "kurtua":
                continue
            if X.silkinish(t, V["on_kishi"]) != (0.0, 0.0) or X.silkinish(t, V["qizil"] + 0.35, 18) != (0.0, 0.0):
                continue
            asos = np.asarray(fon(t, tur).convert("RGB")).astype(np.int16)
            k = np.asarray(kadr(t)).astype(np.int16)
            ys, xs = np.nonzero(np.abs(k - asos).max(2) > 14)
            if len(xs) and (xs.min() < x0 or ys.min() < y0 or xs.max() > x1 or ys.max() > y1):
                yomon.append((round(t, 1), tur, [int(xs.min() / S), int(ys.min() / S), int(xs.max() / S), int(ys.max() / S)]))
    finally:
        G.chaqnashlar = saqla
    return yomon


if __name__ == "__main__":
    buyruq = sys.argv[1]
    if buyruq == "kadr":
        out = Path("kesh/anim_kadr"); out.mkdir(parents=True, exist_ok=True)
        for v in map(float, sys.argv[2:]):
            kadr(v).save(out / f"t{v:05.2f}.png")
            print(out / f"t{v:05.2f}.png")
    elif buyruq == "tekshir":
        y = tekshir()
        print("chiqib ketgan:", len(y), y[:12])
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
