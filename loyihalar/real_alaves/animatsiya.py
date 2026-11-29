"""Real Madrid 1:2 Alaves — 3 sabab: to'liq dasturiy animatsiya (4K 60 fps).

Sahna: kechki stadion (grafika.stadion_fon), oldinda darvoza. Zarbalar darvozaga uchadi (zarba.py):
ko'pi xato (tepa/yon/tirgak), Mbappe va Alaves gollari to'rga kiradi. Ustida ma'lumot kartalari:
tablo, 24 zarba to'ri, VAR monitori, kartochkalar, g'alaba seriyasi. Pastda To'pchi gapiradi
(og'iz vizemlari + ko'z qirpish + ovozga qarab chayqalish). Subtitr — B karaoke, pastda.

Qoidalar (CLAUDE.md + uslublar/smartuzbek/USLUB.md tajribasi): safe zona x 150–930, y 230–1595;
pop 80→106→100%; chiqish 0.25 s; matn oq; SFX faqat grafikaga. Vaqtlar Whisper so'z vaqtlaridan.

  python animatsiya.py kadr 1.0 5.5 17.0 ...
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
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "smartuzbek_01"))
import grafika as g  # noqa: E402
import zarba as z  # noqa: E402
from lab_sinov import vizem_chizigi  # noqa: E402
from gapir import qirpish_vaqtlari  # noqa: E402

S = 2
W, H, FPS = 1080 * S, 1920 * S, 60
OVOZ = "kesh/ovoz/ovoz_final.wav"
DAVOMIYLIK = 45.10   # ovoz 44.42 s + 0.7 s
SAFE = (150, 230, 930, 1595)
POP_S, CHIQISH_S = 0.30, 0.25

SAHNALAR = [(0.0, 6.90), (6.90, 12.40), (12.40, 18.75), (18.75, 26.45), (26.45, 36.00), (36.00, 40.80),
            (40.80, DAVOMIYLIK)]

# To'pchi: pastda, oyoqlari y=1585; tanasi ~1110–1430; subtitr y=1505 (oyoqlari ustida)
TOPCHI_OYOQ, TOPCHI_H = (540, 1585), 520
POZALAR = [(6.95, "salom"), (10.30, "hayron"), (12.45, "korsat"), (16.90, "boshini_ushla"),
           (18.80, "oyla"), (26.50, "korsat"), (31.30, "boshini_ushla"), (36.05, "hayron"),
           (40.85, "pastga")]
SUB_Y = 1505

# zarbalar: (t0, natija, boshlanish nuqtasi) — so'z vaqtlariga bog'langan
ZARBALAR = [
    # hook: "24 ta zarba" — ketma-ket xato zarbalar
    (0.05, "tepa", (250, 1250)), (0.45, "chap", (820, 1250)), (0.85, "o'ng", (420, 1300)),
    (1.25, "tirgak", (700, 1300)), (1.65, "tepa", (300, 1300)), (2.05, "chap", (780, 1250)),
    # 1-sabab: "imkoniyatlar boy berildi" — yana xatolar, "gol urdi — Mbappe": gol
    (13.30, "o'ng", (300, 1250)), (13.85, "tepa", (780, 1250)), (14.40, "chap", (540, 1250)),
    (17.25, "gol", (760, 1250)),
    # 2-sabab: Alaves gollari ("Martines", "Peres")
    (21.95, "gol", (320, 1250)), (25.55, "gol", (780, 1250)),
]


def E(sahna, nom, t0, cx, cy, **kw):
    return dict(sahna=sahna, nom=nom, t0=t0, cx=cx, cy=cy, **kw)


# ekran grafikalari (sprayt nomi -> grafika funksiyasi orqali)
ELEMENTLAR = [
    # 1 — zarba hisoblagichi 0→24 (0.0–1.6 s), "mag'lubiyat" — urg'u; tablo "1:2" ("birga ikki")
    E(1, "hisob24", 0.05, 540, 350, sanoq=(0.05, 1.6)),
    E(1, "tablo:1 : 2", 4.95, 540, 360, almash=0.0),
    # 2 — "Uchta sabab": uchta to'p
    E(2, "top3", 11.65, 380, 680), E(2, "top3", 11.90, 540, 680), E(2, "top3", 12.15, 700, 680),
    # 3 — 24 zarba to'ri: "24 marta" da chiqadi, "ammo faqat" da 23 tasi xato, "gol" da bittasi yashil
    E(3, "tor24", 14.90, 540, 420, xato_t=16.90, gol_t=17.82),
    # 4 — tablo Alaves gollari bilan: 0:1 ("Martines" goli), 0:2 ("Peres" goli)
    E(4, "tablo_dinamik", 19.50, 540, 360),
    # 5 — VAR: "penalti" da monitor, "bekor qildi" da chiziq; kartochkalar
    E(5, "var", 29.45, 540, 425, bekor_t=31.35),
    E(5, "kart:sariq", 33.60, 410, 640), E(5, "kart:sariq", 34.00, 540, 640, urg=[34.0]),
    E(5, "kart:qizil", 34.40, 670, 640, urg=[35.6]),
    # 6 — seriya: 10 ta G' (36.8–37.7), "uzildi" da qizil M; "uchinchi" da 3-o'rin belgisi
    E(6, "seriya", 36.75, 540, 400, uzil_t=38.55),
    E(6, "orin3", 39.40, 540, 640),
    # 7 — CTA: katta savol belgisi
    E(7, "savol", 41.30, 540, 450),
]


def _ease_out(u):
    return 1 - (1 - u) ** 3


def pop_masshtab(u):
    if u <= 0:
        return 0.80
    if u < 0.55:
        return 0.80 + 0.26 * _ease_out(u / 0.55)
    if u < 1:
        return 1.06 - 0.06 * _ease_out((u - 0.55) / 0.45)
    return 1.0


def urg_masshtab(t, vaqtlar):
    m = 1.0
    for tu in vaqtlar or []:
        u = t - tu
        if 0 <= u < 0.3:
            m = max(m, 1 + 0.10 * _ease_out(u / 0.3))
        elif 0.3 <= u < 0.65:
            m = max(m, 1.10 - 0.10 * _ease_out((u - 0.3) / 0.35))
    return m


def _alfa(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def sahna_raqami(t):
    for i, (a, b) in enumerate(SAHNALAR, 1):
        if a <= t < b:
            return i
    return len(SAHNALAR)


# ---------------- spraytlar ----------------

@lru_cache(maxsize=None)
def _tor24(holat_xato, gol):
    """24 zarba: 6x4 to'p belgisi, panelda."""
    d = 62 * S
    pad = 16 * S
    w, h = 6 * d + 7 * pad, 4 * d + 5 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius=28 * S, fill=g.PANEL,
                                          outline=(255, 255, 255, 90), width=3 * S)
    for i in range(24):
        r, c = divmod(i, 6)
        holat = "kutish"
        if i == 23 and gol:
            holat = "gol"
        elif holat_xato and i != 23:
            holat = "xato"
        im.alpha_composite(g.zarba_belgisi(d, holat), (pad + c * (d + pad), pad + r * (d + pad)))
    return im


@lru_cache(maxsize=None)
def _seriya(n_g, uzilgan):
    d = 52 * S
    gap = 8 * S
    w = 11 * d + 10 * gap
    im = Image.new("RGBA", (w, d), (0, 0, 0, 0))
    for i in range(n_g):
        im.alpha_composite(g.seriya_halqa(d, "g"), (i * (d + gap), 0))
    if uzilgan:
        im.alpha_composite(g.seriya_halqa(d, "m"), (10 * (d + gap), 0))
    return im


@lru_cache(maxsize=None)
def _orin3():
    k = g.raqam_karta(260 * S, 3, "")
    im = Image.new("RGBA", (k.width + 120 * S, k.height), (0, 0, 0, 0))
    im.alpha_composite(k, (0, 0))
    d = ImageDraw.Draw(im)
    x0, y0 = k.width + 20 * S, k.height * 0.30
    d.polygon([(x0, y0), (x0 + 90 * S, y0), (x0 + 45 * S, y0 + 80 * S)], fill=g.QIZIL)   # pastga strelka
    return im


@lru_cache(maxsize=None)
def _savol():
    f = ImageFont.truetype(g.SHRIFT_QORA, 300 * S)
    im = Image.new("RGBA", (260 * S, 360 * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((130 * S, 180 * S), "?", font=f, fill=(255, 255, 255, 255), anchor="mm",
                            stroke_width=8 * S, stroke_fill=(8, 14, 40, 255))
    return im


def sprayt(e, t):
    n = e["nom"]
    if n == "hisob24":
        a, b = e["sanoq"]
        k = int(round(24 * min(1.0, max(0.0, (t - a) / (b - a)))))
        return g.raqam_karta(300 * S, k, "ZARBA")
    if n.startswith("tablo:"):
        return g.tablo(600 * S, hisob=n.split(":", 1)[1])
    if n == "tablo_dinamik":
        h = "0 : 0" if t < 22.50 else ("0 : 1" if t < 26.10 else "0 : 2")
        return g.tablo(600 * S, hisob=h)
    if n == "top3":
        return g.top(120 * S)
    if n == "tor24":
        return _tor24(t >= e["xato_t"], t >= e["gol_t"])
    if n == "var":
        return g.var_monitor(440 * S, "bekor" if t >= e["bekor_t"] else "bo'sh")
    if n.startswith("kart:"):
        return g.kartochka(110 * S, n.split(":")[1])
    if n == "seriya":
        k = min(10, max(0, int((t - e["t0"]) / 0.09) + 1))
        return _seriya(k, t >= e["uzil_t"])
    if n == "orin3":
        return _orin3()
    if n == "savol":
        return _savol()
    raise KeyError(n)


def element_holati(e, t):
    s0, s1 = SAHNALAR[e["sahna"] - 1]
    if t < e["t0"] or t >= s1:
        return None
    u = t - e["t0"]
    m = pop_masshtab(u / POP_S) * urg_masshtab(t, e.get("urg"))
    # holat almashganda (tablo hisob, VAR chiziq, gol) qisqa zarba
    for kalit in ("bekor_t", "gol_t", "uzil_t"):
        if kalit in e:
            m *= urg_masshtab(t, [e[kalit]])
    if e["nom"] == "tablo_dinamik":
        m *= urg_masshtab(t, [22.50, 26.10])
    a = min(1.0, u / 0.10)
    if t > s1 - CHIQISH_S:
        a *= max(0.0, (s1 - t) / CHIQISH_S)
    cy = e["cy"] + (3 * math.sin(2 * math.pi * (u - POP_S) / 2.2) if u > POP_S else 0)
    return e["cx"], cy, m, a


# ---------------- personaj ----------------

@lru_cache(maxsize=1)
def vizemlar():
    return vizem_chizigi(OVOZ, "sozlar_whisper.json", FPS)


@lru_cache(maxsize=1)
def qirpish():
    return qirpish_vaqtlari(DAVOMIYLIK)


@lru_cache(maxsize=1)
def energiya_qator():
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", OVOZ, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32)
    h = 480
    n = len(x) // h
    db = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
    e = np.clip((db + 42) / 24, 0, 1)
    out = np.zeros_like(e)
    for i in range(1, n):
        k = 0.28 if e[i] > out[i - 1] else 0.08
        out[i] = out[i - 1] + k * (e[i] - out[i - 1])
    return out


def energiya(t):
    e = energiya_qator()
    i = int(t * 100)
    return float(e[i]) if 0 <= i < len(e) else 0.0


def personaj(im, t):
    if t < POZALAR[0][0]:
        return
    joriy = max((p for p in POZALAR if p[0] <= t), key=lambda p: p[0])
    u = t - joriy[0]
    i = int(t * FPS)
    viz = vizemlar()[i] if i < len(vizemlar()) else "X"
    yumuq = any(a <= t < b for a, b in qirpish())
    st = g.topchi(joriy[1], viz, yumuq, TOPCHI_H * S)
    e = energiya(t)
    m = pop_masshtab(u / POP_S)
    a = min(1.0, (t - POZALAR[0][0]) / 0.10)
    sy, sx = m * (1 + 0.035 * e), m * (1 - 0.02 * e)
    burchak = 2.5 * math.sin(2 * math.pi * t / 1.2) * (0.35 + 0.65 * e)
    kotar = 12 * e
    if abs(sx - 1) > 1e-3 or abs(sy - 1) > 1e-3:
        st = st.resize((round(st.width * sx), round(st.height * sy)), Image.BICUBIC)
    st = _alfa(st, a)
    r = st.rotate(burchak, resample=Image.BICUBIC, expand=True)
    rad = math.radians(burchak)
    dy = st.height / 2
    rx, ry = dy * math.sin(rad), dy * math.cos(rad)
    fx, fy = TOPCHI_OYOQ[0] * S, (TOPCHI_OYOQ[1] - kotar) * S
    im.alpha_composite(r, (round(fx - rx - r.width / 2), round(fy - ry - r.height / 2)))


# ---------------- subtitr (B karaoke) ----------------

SHRIFT_SUB = "/home/user/reels-montaj/shriftlar/Oswald/Oswald-VariableFont_wght.ttf"


@lru_cache(maxsize=1)
def subtitrlar():
    return json.load(open("subtitr.json"))


@lru_cache(maxsize=8)
def shrift(o):
    f = ImageFont.truetype(SHRIFT_SUB, o)
    try:
        f.set_variation_by_axes([600])
    except Exception:
        pass
    return f


@lru_cache(maxsize=256)
def subtitr_rasm(matn, faol):
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    o = 64 * S
    while True:
        f = shrift(o)
        l, tt, r, b = d0.textbbox((0, 0), matn, font=f)
        if r - l <= (720 - 90) * S:
            break
        o -= 2 * S
    pw, ph = 36 * S, 22 * S
    im = Image.new("RGBA", (r - l + 2 * pw, b - tt + 2 * ph + 8 * S), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=26 * S, fill=(0, 6, 24, 175))
    x0 = pw - l
    dd.text((x0, ph - tt), matn, font=f, fill=(255, 255, 255, 255))
    if faol >= 0:
        sozlar = matn.split(" ")
        oldi = " ".join(sozlar[:faol])
        # so'z chegaralari matnning haqiqiy bbox'idan (textlength o'zgaruvchan shriftda noaniq)
        xa = x0 + (dd.textbbox((0, 0), oldi + " ", font=f)[2] if faol else l)
        xb = x0 + dd.textbbox((0, 0), " ".join(sozlar[:faol + 1]), font=f)[2]
        y = ph - tt + b + 4 * S
        dd.rounded_rectangle((xa, y, xb, y + 6 * S), radius=3 * S, fill=g.SARIQ)
    return im


def subtitr(im, t):
    sl = subtitrlar()
    for i, c in enumerate(sl):
        if c["a"] <= t < c["b"]:
            u = t - c["a"]
            ulangan = i and abs(sl[i - 1]["b"] - c["a"]) < 0.01
            k = _ease_out(min(1.0, u / (0.08 if ulangan else 0.2)))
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

def kadr(t):
    n = sahna_raqami(t)
    im = g.stadion_fon(S).copy()
    for t0, natija, boshi in ZARBALAR:
        if t0 - 0.01 <= t < t0 + 1.5:
            z.chiz(im, t, t0, natija, S, boshi)
    for e in ELEMENTLAR:
        if e["sahna"] != n:
            continue
        h = element_holati(e, t)
        if h is None:
            continue
        cx, cy, m, a = h
        s = sprayt(e, t)
        if abs(m - 1) > 1e-3:
            s = s.resize((max(1, round(s.width * m)), max(1, round(s.height * m))), Image.BICUBIC)
        s = _alfa(s, a)
        im.alpha_composite(s, (round(cx * S - s.width / 2), round(cy * S - s.height / 2)))
    personaj(im, t)
    subtitr(im, t)
    if t > DAVOMIYLIK - CHIQISH_S:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (DAVOMIYLIK - t) / CHIQISH_S))
    return im.convert("RGB")


def piksel_tekshir(qadam=0.1):
    """Fon bilan farq qilgan piksellar safe zona ichidami. Zarba to'plari (sahna ichidagi harakat,
    matn/karta emas) hisobga olinmaydi: ular kameradan darvozaga uchadi."""
    x0, y0, x1, y1 = [v * S for v in SAFE]
    b = np.asarray(g.stadion_fon(S).convert("RGB")).astype(np.int16)
    yomon, umumiy = [], [10 ** 9, 10 ** 9, 0, 0]
    saqla = list(ZARBALAR)
    ZARBALAR.clear()
    try:
        for i in range(int(DAVOMIYLIK / qadam)):
            t = i * qadam
            if t > DAVOMIYLIK - CHIQISH_S:
                continue
            k = np.asarray(kadr(t)).astype(np.int16)
            ys, xs = np.nonzero(np.abs(k - b).max(2) > 12)
            if len(xs) == 0:
                continue
            bb = (xs.min(), ys.min(), xs.max(), ys.max())
            umumiy = [min(umumiy[0], bb[0]), min(umumiy[1], bb[1]), max(umumiy[2], bb[2]), max(umumiy[3], bb[3])]
            if bb[0] < x0 or bb[1] < y0 or bb[2] > x1 or bb[3] > y1:
                yomon.append((round(t, 2), [int(v / S) for v in bb]))
    finally:
        ZARBALAR.extend(saqla)
    return [int(v / S) for v in umumiy], yomon


if __name__ == "__main__":
    buyruq = sys.argv[1]
    if buyruq == "kadr":
        out = Path("kesh/anim_kadr"); out.mkdir(parents=True, exist_ok=True)
        for v in map(float, sys.argv[2:]):
            kadr(v).save(out / f"t{v:05.2f}.png")
            print(out / f"t{v:05.2f}.png")
    elif buyruq == "tekshir":
        umumiy, yomon = piksel_tekshir()
        print("umumiy chegaralar:", umumiy, "| chiqib ketgan kadrlar:", len(yomon), yomon[:10])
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
