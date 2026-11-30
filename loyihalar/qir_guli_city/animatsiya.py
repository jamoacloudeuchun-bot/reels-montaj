"""Qir Guli City reklamasi (~55 s): fotolar (Ken Burns) + brend motion-grafika, 4K 60 fps.

Foydalanuvchi talablari:
- Logo butun video davomida chap yuqori burchakda (safe zona ichida).
- "Qir Guli City — Mig Build..." deganda 1- va 2-rasm (binolar).
- "Sotuv bo'limida batafsil aytib beramiz" deganda 3-rasm (sotuv ofisi).
- "Uyingiz ham, mashinangiz ham sizni kutmoqda" deganda 4-rasm (Onix) + signal ovozi.
Subtitr — B karaoke (oq matn, oltin chiziq), pastda. Fotolar o'z rangida (CLAUDE.md).
Vaqtlar Whisper so'z vaqtlaridan (sozlar_whisper.json) — VAQT dict.

  python animatsiya.py kadr 2.0 9.0 ...
  python animatsiya.py tekshir
  python animatsiya.py render --tasdiq --audio A.wav --chiqish V.mp4
"""
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import grafika as g  # noqa: E402

S = 2
W, H, FPS = 1080 * S, 1920 * S, 60
OVOZ = "kesh/ovoz/ovoz_final.wav"
SAFE = (150, 230, 930, 1595)
POP_S, CHIQISH_S = 0.30, 0.25

V = json.load(open("vaqt.json"))      # Whisper asosida tuzilgan kalit vaqtlar
DAVOMIYLIK = V["oxir"]

# sahnalar: (boshi, oxiri, tur)
SAHNALAR = [
    (0.0, V["tanishtir"], "hook"),
    (V["tanishtir"], V["rasm2"], "rasm1"),
    (V["rasm2"], V["sabab1"], "rasm2"),
    (V["sabab1"], V["sabab2"], "gisht"),
    (V["sabab2"], V["sabab3"], "gaz"),
    (V["sabab3"], V["ofis"], "tolov"),
    (V["ofis"], V["bonus"], "ofis"),
    (V["bonus"], V["kutmoqda"], "sovga"),
    (V["kutmoqda"], V["cta"], "onix"),
    (V["cta"], DAVOMIYLIK, "cta"),
]
FOTO = {"rasm1": ("asl/rasm1_bino_t.png", "zoom", (0.5, 0.42)),
        "rasm2": ("asl/rasm2_bino_old_t.png", "pan", (0.5, 0.45)),
        "ofis": ("asl/rasm3_ofis_t.png", "zoom", (0.5, 0.40)),
        "onix": ("asl/rasm4_onix_t.png", "zoom", (0.45, 0.55))}
OTISH_S = 0.35     # sahnalar orasida krossfeyd


def _ease(u):
    return 1 - (1 - u) ** 3


def pop(u):
    if u <= 0:
        return 0.80
    if u < 0.55:
        return 0.80 + 0.26 * _ease(u / 0.55)
    if u < 1:
        return 1.06 - 0.06 * _ease((u - 0.55) / 0.45)
    return 1.0


def urg(t, vaqtlar):
    m = 1.0
    for tu in vaqtlar:
        u = t - tu
        if 0 <= u < 0.3:
            m = max(m, 1 + 0.10 * _ease(u / 0.3))
        elif 0.3 <= u < 0.65:
            m = max(m, 1.10 - 0.10 * _ease((u - 0.3) / 0.35))
    return m


def _alfa(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def qoy(im, s, cx, cy, m=1.0, a=1.0):
    if abs(m - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * m)), max(1, round(s.height * m))), Image.BICUBIC)
    s = _alfa(s, a)
    im.alpha_composite(s, (round(cx * S - s.width / 2), round(cy * S - s.height / 2)))


def kirish(t, t0, s1):
    """(masshtab, alfa) — pop bilan kirish, sahna oxirida fade."""
    if t < t0:
        return None
    u = t - t0
    a = min(1.0, u / 0.10)
    if t > s1 - CHIQISH_S:
        a *= max(0.0, (s1 - t) / CHIQISH_S)
    return pop(u / POP_S), a


# ---------------- matnli kartalar (oq matn) ----------------

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


@lru_cache(maxsize=32)
def sarlavha(matn, o, shrift=SERIF):
    """Oq sarlavha, to'q yashil yarim shaffof plashkada (soyasiz)."""
    f = ImageFont.truetype(shrift, o * S)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    l, t, r, b = d.textbbox((0, 0), matn, font=f)
    pw, ph = 34 * S, 20 * S
    im = Image.new("RGBA", (r - l + 2 * pw, b - t + 2 * ph), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=18 * S, fill=(0, 30, 18, 200),
                         outline=(214, 176, 106, 200), width=2 * S)
    dd.text((pw - l, ph - t), matn, font=f, fill=(255, 255, 255, 255))
    return im


# ---------------- sahnalar ----------------

def sahna_fon(t):
    for i, (a, b, tur) in enumerate(SAHNALAR):
        if a <= t < b:
            return i, a, b, tur
    a, b, tur = SAHNALAR[-1]
    return len(SAHNALAR) - 1, a, b, tur


def tagi(tur, t, a, b):
    """Sahnaning fon qatlami (foto yoki brend fon)."""
    if tur in FOTO:
        yol, rejim, fokus = FOTO[tur]
        im = g.foto_kadr(yol, (t - a) / max(0.1, b - a), rejim, S, fokus)
        im.alpha_composite(g.past_qoraytirish(S))
        return im
    return g.fon(S).copy()


def ustki(im, tur, t, a, b):
    """Sahnaning grafik elementlari."""
    if tur == "hook":
        k = kirish(t, a + 0.15, b)
        if k:
            qoy(im, _kalit_uy(), 540, 700, k[0] * urg(t, [V["haqiqat"]]), k[1])
        k = kirish(t, V["avtomobil1"], b)
        if k:
            qoy(im, _mashina_ikonka(), 540, 1040, k[0], k[1])
    elif tur in ("rasm1", "rasm2"):
        pass
    elif tur == "gisht":
        k = kirish(t, a, b)
        if k:
            qoy(im, g.raqam_nishon(150 * S, 1), 540, 380, k[0], k[1])
        u = min(1.0, max(0.0, (t - a - 0.2) / max(0.5, (V["mustahkam"] - a))))
        g.gisht_devor(im, u, S, cx=540, cy=760)
        k = kirish(t, V["xotirjam"], b)
        if k:
            qoy(im, _uy_chiroq(), 540, 1170, k[0], k[1])
    elif tur == "gaz":
        k = kirish(t, a, b)
        if k:
            qoy(im, g.raqam_nishon(150 * S, 2), 540, 380, k[0], k[1])
        k = kirish(t, V["gaz"], b)
        if k:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            g.gaz_olov(lay, t, S, cx=540, cy=760, r=230)
            qoy(im, lay, 540, 960, 1.0, k[1])
        k = kirish(t, V["issiq"], b)
        if k:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            g.issiq_toʻlqin(lay, t, S, cx=540, cy=1050, w=520)
            qoy(im, lay, 540, 960, 1.0, k[1])
    elif tur == "tolov":
        k = kirish(t, a, b)
        if k:
            qoy(im, g.raqam_nishon(150 * S, 3), 540, 380, k[0], k[1])
        for i, (tu, x) in enumerate((("taqvim", 290), ("tanga", 540), ("hujjat", 790))):
            k = kirish(t, V["usullar"] + i * 0.18, b)
            if k:
                tanlangan = t >= V["tanlaysiz"] and i == 1
                qoy(im, g.ikonka_karta(200 * S, tu), x, 760 + (-24 if tanlangan else 0),
                    k[0] * urg(t, [V["tanlaysiz"]] if i == 1 else []), k[1])
    elif tur == "ofis":
        pass
    elif tur == "sovga":
        u = min(1.0, max(0.0, (t - a) / max(0.5, V["avtomobil2"] - a + 0.3)))
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        g.sovga(lay, u, S, cx=540, cy=820, w=380)
        k = kirish(t, a, b)
        if k:
            qoy(im, lay, 540, 960, 1.0, k[1])
        k = kirish(t, V["avtomobil2"], b)
        if k:
            qoy(im, _mashina_ikonka(), 540, 640, k[0] * urg(t, [V["onix"]]), k[1])
        g.konfetti(im, t, V["avtomobil2"], S, cx=540, cy=700)
    elif tur == "onix":
        pass
    elif tur == "cta":
        k = kirish(t, a + 0.1, b + 1)
        if k:
            qoy(im, g.logo_plitka(380 * S), 540, 640, k[0], k[1])
        k = kirish(t, V["qongiroq"], b + 1)
        if k:
            qoy(im, g.cta_ikonka(170 * S, "telefon"), 390, 1020, k[0], k[1])
        k = kirish(t, V["direkt"], b + 1)
        if k:
            qoy(im, g.cta_ikonka(170 * S, "direkt"), 690, 1020, k[0], k[1])


@lru_cache(maxsize=1)
def _kalit_uy():
    """Hook: oltin uy siluetini ushlagan kalit (vektor)."""
    n = 3
    w, h = 420 * S, 420 * S
    im = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W_, H_ = w * n, h * n
    o, k = g.OLTIN, g.KREM
    d.polygon([(W_ * 0.5, H_ * 0.08), (W_ * 0.9, H_ * 0.42), (W_ * 0.1, H_ * 0.42)], fill=o)
    d.rectangle((W_ * 0.2, H_ * 0.40, W_ * 0.8, H_ * 0.85), fill=o)
    d.rectangle((W_ * 0.42, H_ * 0.58, W_ * 0.58, H_ * 0.85), fill=(0, 40, 24, 255))
    for x in (0.27, 0.62):
        d.rectangle((W_ * x, H_ * 0.48, W_ * (x + 0.11), H_ * 0.58), fill=k)
    d.ellipse((W_ * 0.53, H_ * 0.69, W_ * 0.56, H_ * 0.72), fill=o)
    return im.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=1)
def _mashina_ikonka():
    """Umumiy sedan silueti (brendsiz), krem rangda, oltin hoshiya."""
    n = 3
    w, h = 520 * S, 220 * S
    im = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W_, H_ = w * n, h * n
    k, o, q = g.KREM, g.OLTIN, (0, 40, 24, 255)
    d.rounded_rectangle((W_ * 0.04, H_ * 0.42, W_ * 0.96, H_ * 0.80), radius=int(H_ * 0.12), fill=k, outline=o,
                        width=int(H_ * 0.03))
    d.polygon([(W_ * 0.24, H_ * 0.44), (W_ * 0.36, H_ * 0.14), (W_ * 0.66, H_ * 0.14), (W_ * 0.80, H_ * 0.44)], fill=k,
              outline=o)
    d.polygon([(W_ * 0.30, H_ * 0.42), (W_ * 0.39, H_ * 0.20), (W_ * 0.50, H_ * 0.20), (W_ * 0.50, H_ * 0.42)], fill=q)
    d.polygon([(W_ * 0.53, H_ * 0.42), (W_ * 0.53, H_ * 0.20), (W_ * 0.64, H_ * 0.20), (W_ * 0.74, H_ * 0.42)], fill=q)
    for x in (0.24, 0.76):
        d.ellipse((W_ * x - H_ * 0.17, H_ * 0.62, W_ * x + H_ * 0.17, H_ * 0.96), fill=q, outline=o,
                  width=int(H_ * 0.03))
        d.ellipse((W_ * x - H_ * 0.07, H_ * 0.72, W_ * x + H_ * 0.07, H_ * 0.86), fill=o)
    return im.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=1)
def _uy_chiroq():
    """'Xotirjam yashaysiz': iliq chiroqli deraza (uy)."""
    n = 3
    w, h = 300 * S, 230 * S
    im = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W_, H_ = w * n, h * n
    d.polygon([(W_ * 0.5, 0), (W_, H_ * 0.40), (0, H_ * 0.40)], fill=g.OLTIN)
    d.rectangle((W_ * 0.1, H_ * 0.38, W_ * 0.9, H_), fill=g.KREM)
    for x in (0.2, 0.6):
        d.rectangle((W_ * x, H_ * 0.52, W_ * (x + 0.2), H_ * 0.78), fill=(255, 200, 90, 255))
    return im.resize((w, h), Image.LANCZOS)


# ---------------- subtitr (B karaoke) ----------------

SHRIFT_SUB = "/home/user/reels-montaj/shriftlar/Oswald/Oswald-VariableFont_wght.ttf"
SUB_Y = 1440


@lru_cache(maxsize=1)
def subtitrlar():
    return json.load(open("subtitr.json"))


@lru_cache(maxsize=8)
def _sf(o):
    f = ImageFont.truetype(SHRIFT_SUB, o)
    try:
        f.set_variation_by_axes([600])
    except Exception:
        pass
    return f


@lru_cache(maxsize=256)
def subtitr_rasm(matn, faol):
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    o = 62 * S
    while True:
        f = _sf(o)
        l, tt, r, b = d0.textbbox((0, 0), matn, font=f)
        if r - l <= (720 - 90) * S:
            break
        o -= 2 * S
    pw, ph = 36 * S, 22 * S
    im = Image.new("RGBA", (r - l + 2 * pw, b - tt + 2 * ph + 8 * S), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=24 * S, fill=(0, 20, 12, 185))
    x0 = pw - l
    dd.text((x0, ph - tt), matn, font=f, fill=(255, 255, 255, 255))
    if faol >= 0:
        sozlar = matn.split(" ")
        oldi = " ".join(sozlar[:faol])
        xa = x0 + (dd.textbbox((0, 0), oldi + " ", font=f)[2] if faol else l)
        xb = x0 + dd.textbbox((0, 0), " ".join(sozlar[:faol + 1]), font=f)[2]
        y = ph - tt + b + 4 * S
        dd.rounded_rectangle((xa, y, xb, y + 6 * S), radius=3 * S, fill=g.OLTIN_OCH)
    return im


def subtitr(im, t):
    sl = subtitrlar()
    for i, c in enumerate(sl):
        if c["a"] <= t < c["b"]:
            u = t - c["a"]
            ulangan = i and abs(sl[i - 1]["b"] - c["a"]) < 0.01
            k = _ease(min(1.0, u / (0.08 if ulangan else 0.2)))
            a = k
            keyingi = sl[i + 1] if i + 1 < len(sl) else None
            if not (keyingi and abs(keyingi["a"] - c["b"]) < 0.01):
                a *= min(1.0, (c["b"] - t) / 0.2)
            faol = 0
            for kk, ts in enumerate(c["sozlar"]):
                if t >= ts + (0.12 if kk else 0):
                    faol = kk
            faol = min(faol, len(c["matn"].split(" ")) - 1)
            s = _alfa(subtitr_rasm(c["matn"], faol), a)
            cy = SUB_Y * S + (1 - k) * (12 if ulangan else 36) * S
            im.alpha_composite(s, (round(W / 2 - s.width / 2), round(cy - s.height / 2)))
            return


# ---------------- kadr ----------------

LOGO_PX = 170


def kadr(t):
    i, a, b, tur = sahna_fon(t)
    im = tagi(tur, t, a, b)
    ustki(im, tur, t, a, b)
    # sahnalar orasidagi krossfeyd (oldingi sahna oxirgi holati ustidan)
    if i > 0 and t - a < OTISH_S:
        pa, pb, ptur = SAHNALAR[i - 1]
        old = tagi(ptur, pb - 0.001, pa, pb)
        ustki(old, ptur, pb - CHIQISH_S - 0.001, pa, pb)
        im = Image.blend(old, im, _ease((t - a) / OTISH_S))
    # logo: doim chap yuqori burchakda (safe zona ichida: x 160..330, y 240..410)
    la = min(1.0, t / 0.4)
    if tur != "cta":
        qoy(im, g.logo_plitka(LOGO_PX * S), 160 + LOGO_PX / 2, 240 + LOGO_PX / 2, 1.0, la)
    subtitr(im, t)
    if t > DAVOMIYLIK - CHIQISH_S:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (DAVOMIYLIK - t) / CHIQISH_S))
    return im.convert("RGB")


def tekshir(qadam=0.1):
    """Grafik qatlamlar (fon/fotosiz) safe zona ichidami: har kadrda sahna foni bilan farq."""
    x0, y0, x1, y1 = [v * S for v in SAFE]
    yomon, umumiy = [], [10 ** 9, 10 ** 9, 0, 0]
    for j in range(int(DAVOMIYLIK / qadam)):
        t = j * qadam
        i, a, b, tur = sahna_fon(t)
        if t - a < OTISH_S or t > DAVOMIYLIK - CHIQISH_S:
            continue
        asos = np.asarray(tagi(tur, t, a, b).convert("RGB")).astype(np.int16)
        k = np.asarray(kadr(t)).astype(np.int16)
        ys, xs = np.nonzero(np.abs(k - asos).max(2) > 14)
        if len(xs) == 0:
            continue
        bb = (xs.min(), ys.min(), xs.max(), ys.max())
        umumiy = [min(umumiy[0], bb[0]), min(umumiy[1], bb[1]), max(umumiy[2], bb[2]), max(umumiy[3], bb[3])]
        if bb[0] < x0 or bb[1] < y0 or bb[2] > x1 or bb[3] > y1:
            yomon.append((round(t, 1), tur, [int(v / S) for v in bb]))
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
