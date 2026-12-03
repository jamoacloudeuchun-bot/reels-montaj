"""Real Sociedad 0:4 Real Madrid — 3 sabab (Futbol AI tahlil, grafika v2, 4K 60 fps).

Oldingi videodan (real_alaves) yangi: harakatlanuvchi stadion kamerasi + chaqnashlar, TV hisob paneli,
taktika taxtasida gollar qanday kelgani (pas/zarba strelkalari, to'p harakati), diagonal o'tishlar.
Qayta ishlatiladi: To'pchi (gapiradi, ko'z qirpiydi), zarba animatsiyasi, karaoke subtitr — real_alaves.
Taktika sxemalari — tushuntirish uchun taxminiy joylashuv (pas kimdan/qanday — manbalardan).
Vaqtlar: vaqt.json (Whisper so'z vaqtlari asosida).

  python animatsiya.py kadr 2.0 ...  |  python animatsiya.py tekshir  |  python animatsiya.py render --tasdiq --audio A --chiqish V
"""
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

AQ = Path(__file__).resolve().parent.parent / "real_alaves"
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(AQ))
sys.path.insert(0, str(AQ.parent / "smartuzbek_01"))
import grafika2 as G  # noqa: E402
import animatsiya_asos as A  # noqa: E402  (real_alaves/animatsiya.py nusxasi emas — import nomi uchun symlink)
import zarba as z  # noqa: E402

g = G.g
S = A.S
W, H, FPS = A.W, A.H, A.FPS
V = json.load(open("vaqt.json"))
DAVOMIYLIK = V["oxir"]
SAFE = (150, 230, 930, 1595)
OQ_KIT, KOK_KIT = (245, 245, 245), (30, 90, 200)     # Madrid oq, Sociedad ko'k-oq

A.DAVOMIYLIK = DAVOMIYLIK
A.POZALAR[:] = [(V["salom"], "salom"), (V["sabab1"], "korsat"), (V["kamavinga"], "hayron"),
                (V["sabab2"], "korsat"), (V["sabab3"], "oyla"), (V["vinisius"], "salom"),
                (V["natija"], "korsat"), (V["cta"], "pastga")]

SAHNALAR = [(0.0, V["salom"], "hook"), (V["salom"], V["sabab1"], "salom"), (V["sabab1"], V["kamavinga"], "bosim"),
            (V["kamavinga"], V["sabab2"], "t_kamavinga"), (V["sabab2"], V["burchak"], "t_jarima"),
            (V["burchak"], V["sabab3"], "t_burchak"), (V["sabab3"], V["natija"], "t_kontra"),
            (V["natija"], V["cta"], "natija"), (V["cta"], DAVOMIYLIK, "cta")]
OTISH = {"t_kamavinga", "t_jarima", "t_kontra", "natija"}     # shu sahnalar boshida diagonal o'tish

TAXTA_W, TAXTA_CY = 560, 712

# taktika sxemalari: (nuqtalar, yollar)  — 0..1 maydon koordinatasi, hujum yuqoriga
SXEMA = {
    "t_kamavinga": ([(0.85, 0.22, OQ_KIT, ""), (0.45, 0.16, OQ_KIT, ""), (0.55, 0.10, KOK_KIT, ""),
                     (0.35, 0.12, KOK_KIT, "")],
                    [(0.85, 0.22, 0.45, 0.16, "pas", 0.05, 0.40), (0.45, 0.16, 0.5, 0.0, "zarba", 0.45, 0.70)]),
    "t_jarima": ([(0.40, 0.30, OQ_KIT, ""), (0.45, 0.18, KOK_KIT, ""), (0.52, 0.18, KOK_KIT, ""),
                  (0.59, 0.18, KOK_KIT, "")],
                 [(0.40, 0.30, 0.56, 0.0, "zarba", 0.10, 0.55)]),
    "t_burchak": ([(1.0, 0.0, OQ_KIT, ""), (0.48, 0.09, OQ_KIT, ""), (0.55, 0.12, KOK_KIT, ""),
                   (0.40, 0.10, KOK_KIT, "")],
                  [(1.0, 0.0, 0.48, 0.09, "pas", 0.05, 0.45), (0.48, 0.09, 0.5, 0.0, "zarba", 0.5, 0.7)]),
    "t_kontra": ([(0.55, 0.80, OQ_KIT, ""), (0.22, 0.30, OQ_KIT, ""), (0.60, 0.55, KOK_KIT, ""),
                  (0.70, 0.45, KOK_KIT, "")],
                 [(0.55, 0.80, 0.22, 0.30, "pas", 0.05, 0.45), (0.22, 0.30, 0.45, 0.0, "zarba", 0.55, 0.80)]),
}
# 1-sabab: birinchi taymdagi bosim — darvozaga tegmagan zarbalar
BOSIM_ZARBALAR = [(V["sabab1"] + 0.8 + i * 0.55, n, (260 + (i % 3) * 270, 1250))
                  for i, n in enumerate(["tepa", "chap", "o'ng", "tirgak", "tepa"])]
HOOK_GOLLAR = [V["tortta"] + i * 0.35 for i in range(4)]


def _ease(u):
    return 1 - (1 - max(0.0, min(1.0, u))) ** 3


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


def hisob_hozir(t):
    """Hook: 0:0 -> 0:4 tez sanaladi; keyin sahnaga mos hisob."""
    if t < V["salom"]:
        return sum(t >= x + 0.3 for x in HOOK_GOLLAR)
    if t < V["kamavinga"] + 0.5:
        return 0
    if t < V["sabab2"]:
        return 1
    if t < V["burchak"]:
        return 2          # jarima (Gyuler) — sxema tartibi ovozga mos, hisob ko'rsatilmaydi
    return 4


def fon(t, tur):
    if tur in ("salom", "natija", "cta"):          # hook: zarbalar darvozaga aniq tushishi uchun statik fon
        im, of = G.kamera(t, S)
        im = im.convert("RGBA")
        G.chaqnashlar(im, t, S, of)
        return im
    return g.stadion_fon(S).copy()


def kadr(t):
    a, b, tur = sahna(t)
    im = fon(t, tur)
    if tur == "hook":
        G.chaqnashlar(im, t, S)
        for x in HOOK_GOLLAR:
            z.chiz(im, t, x - 0.25, "gol", S, (540 + (HOOK_GOLLAR.index(x) - 1.5) * 160, 1250), dur=0.4)
        k = kirish(t, 0.05, b)
        if k:
            n = hisob_hozir(t)
            m = k[0] * A.urg_masshtab(t, [x + 0.3 for x in HOOK_GOLLAR])
            qoy(im, G.tv_hisob(700 * S, "REAL SOCIEDAD", "REAL MADRID", f"0 : {n}", "", KOK_KIT, OQ_KIT), 540, 345, m, k[1])
    elif tur == "salom":
        qoy(im, G.tv_hisob(700 * S, "REAL SOCIEDAD", "REAL MADRID", "0 : 4", "", KOK_KIT, OQ_KIT), 540, 330)
        for i in range(3):
            k = kirish(t, V["uchta"] + i * 0.22, b)
            if k:
                qoy(im, g.top(120 * S), 330 + i * 210, 640, k[0], k[1])
    elif tur == "bosim":
        for t0, n, bosh in BOSIM_ZARBALAR:
            if t0 - 0.01 <= t < t0 + 1.4:
                z.chiz(im, t, t0, n, S, bosh)
        k = kirish(t, a + 0.1, b)
        if k:
            qoy(im, G.tv_hisob(640 * S, "REAL SOCIEDAD", "REAL MADRID", "0 : 0", "1-TAYM", KOK_KIT, OQ_KIT),
                540, 340, k[0], k[1])
    elif tur.startswith("t_"):
        nq, yl = SXEMA[tur]
        dur = {"t_kamavinga": 2.2, "t_jarima": 1.8, "t_burchak": 2.2, "t_kontra": 2.4}[tur]
        start = {"t_kamavinga": V["kamavinga"], "t_jarima": V["jarima"], "t_burchak": V["burchak"],
                 "t_kontra": V["kontra"]}[tur]
        u = (t - start) / dur
        k = kirish(t, a + 0.05, b)
        if k:
            qoy(im, G.taktika(TAXTA_W * S, max(0.0, u), nq, yl), 540, TAXTA_CY, k[0], k[1])
            hisob = {"t_kamavinga": "0 : 1", "t_jarima": None, "t_burchak": None, "t_kontra": "0 : 4"}[tur]
            if hisob and u > 0.75:
                kk = kirish(t, start + dur * 0.75, b)
                qoy(im, G.tv_hisob(500 * S, "RSO", "RMA", hisob, "", KOK_KIT, OQ_KIT), 540, 310, kk[0], kk[1])
    elif tur == "natija":
        qoy(im, G.tv_hisob(700 * S, "REAL SOCIEDAD", "REAL MADRID", "0 : 4", "FINAL", KOK_KIT, OQ_KIT), 540, 330)
        k = kirish(t, V["uch_ochko"], b)
        if k:
            qoy(im, g.raqam_karta(300 * S, "−3", "OCHKO"), 540, 680, k[0] * A.urg_masshtab(t, [V["uch_ochko"]]), k[1])
    elif tur == "cta":
        k = kirish(t, a + 0.3, b + 1)
        if k:
            qoy(im, A._savol(), 540, 600, k[0], k[1])
    if tur in OTISH and t - a < 0.6:
        G.otish(im, (t - a + 0.3) / 0.6 if t - a < 0.3 else 0.5 + (t - a - 0.3) / 0.6, S)
    A.personaj(im, t)
    A.subtitr(im, t)
    if t > DAVOMIYLIK - 0.25:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (DAVOMIYLIK - t) / 0.25))
    return im.convert("RGB")


def tekshir(qadam=0.1):
    """Grafika + personaj + subtitr safe zona ichidami (zarba to'plari va o'tish paneli hisobga olinmaydi)."""
    x0, y0, x1, y1 = [v * S for v in SAFE]
    yomon, umumiy = [], [10 ** 9, 10 ** 9, 0, 0]
    saqla_h, saqla_b = list(HOOK_GOLLAR), list(BOSIM_ZARBALAR)
    HOOK_GOLLAR.clear(); BOSIM_ZARBALAR.clear()
    try:
        for j in range(int(DAVOMIYLIK / qadam)):
            t = j * qadam
            a, b, tur = sahna(t)
            if (tur in OTISH and t - a < 0.6) or t > DAVOMIYLIK - 0.25:
                continue
            asos = np.asarray(fon(t, tur).convert("RGB")).astype(np.int16)
            k = np.asarray(kadr(t)).astype(np.int16)
            ys, xs = np.nonzero(np.abs(k - asos).max(2) > 14)
            if len(xs) == 0:
                continue
            bb = (xs.min(), ys.min(), xs.max(), ys.max())
            umumiy = [min(umumiy[0], bb[0]), min(umumiy[1], bb[1]), max(umumiy[2], bb[2]), max(umumiy[3], bb[3])]
            if bb[0] < x0 or bb[1] < y0 or bb[2] > x1 or bb[3] > y1:
                yomon.append((round(t, 1), tur, [int(v / S) for v in bb]))
    finally:
        HOOK_GOLLAR.extend(saqla_h); BOSIM_ZARBALAR.extend(saqla_b)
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
