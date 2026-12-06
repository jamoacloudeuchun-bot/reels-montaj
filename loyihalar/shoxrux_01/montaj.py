"""Shohrux aka — talking-head montaj (3 bo'lak), zakadr rasmlar, motion o'tishlar, subtitr, musiqa; 4K 60 fps.

CLAUDE.md:
- kesish: gap boshi -0.05 s, oxiri +0.08 s; ichki pauza >=0.25 s -> 0.12 s; kesimlar kadr raqami bo'yicha (30 fps);
- kamera rangi o'zgarmaydi; matn oq; safe zona x 150–930, y 230–1595; subtitr ~y 1260;
- musiqa nutq ostida (ducking), yakuniy -14 LUFS; SFX faqat grafika/o'tishga, 3–4 ta (foydalanuvchi so'rovi).
Motion: har jump-cut da "punch-in" (100% <-> 110%, yuz atrofida), bo'laklar orasida zoom-o'tish (whoosh),
zakadr rasmlar: zoom bilan kirish (115->100%), Ken Burns, 0.25 s chiqish.
4K: 1080x1920 manba LANCZOS bilan kattalashtiriladi (yangi detal qo'shilmaydi); 60 fps: har manba kadr 2 marta,
lekin zoom/harakat 60 fps da hisoblanadi (silliq).

  python montaj.py kadr 3.0 7.0 ...      # sinov kadrlari (yakuniy vaqt bo'yicha)
  python montaj.py render --tasdiq
"""
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "quyosh_panel"))
import ovoz_qisqart as oq  # noqa: E402

SRC_FPS, FPS = 30, 60
OUT_W, OUT_H = 2160, 3840
SW, SH = 1080, 1920
KLIPLAR = ["v1", "v2", "v3"]
YUZ = (540, 600)            # yuz markazi (manba kadrda) — punch-in shu atrofida
PUNCH = 1.10
SFX_DIR = Path("../real_alaves/kesh/sfx")
CFG = json.load(open("sozlama.json"))


# ---------------- kesish rejasi ----------------

def oraliqlar(klip):
    """Saqlanadigan [a, b) oraliqlar (soniya), kadr chegarasiga yaxlitlangan."""
    x, sr = oq.oqi(f"kesh/{klip}.wav")
    seg = oq.bolaklar(x, sr)
    seg = [s for s in seg if s[1] - s[0] >= 0.12]          # qisqa shovqinlar tashlanadi
    for a, b in CFG.get("olib_tashla", {}).get(klip, []):     # qo'lda olib tashlanadigan (qayta gapirilgan) joylar
        seg = [s for s in seg if not (s[0] >= a - 0.05 and s[1] <= b + 0.05)]
    guruh = [list(seg[0])]
    for a, b in seg[1:]:
        if a - guruh[-1][1] < 0.25:
            guruh[-1][1] = b
        else:
            guruh.append([a, b])
    out = []
    L = len(x) / sr
    for i, (a, b) in enumerate(guruh):
        a0 = max(0.0, a - 0.05)
        b0 = min(L, b + 0.08)
        if i < len(guruh) - 1:                              # ichki pauza -> 0.12 s
            b0 = min(b0 + 0.0, (b + guruh[i + 1][0]) / 2)
        out.append((round(a0 * SRC_FPS) / SRC_FPS, round(b0 * SRC_FPS) / SRC_FPS))
    return out


@lru_cache(maxsize=1)
def reja():
    """Yakuniy vaqt jadvali: [(klip, manba_boshi, manba_oxiri, yakuniy_boshi, punch)]"""
    jad, t, n = [], 0.0, 0
    for klip in KLIPLAR:
        for j, (a, b) in enumerate(oraliqlar(klip)):
            jad.append((klip, a, b, t, (n % 2 == 1) and j > 0, j == 0))
            t += b - a
            n += 1
    return jad, t


def manba_vaqt(t):
    """Yakuniy vaqt -> (klip, manba_vaqti, bo'lak_ichidagi_u, bo'lak)."""
    jad, L = reja()
    for i, (k, a, b, t0, p, bosh) in enumerate(jad):
        if t < t0 + (b - a) or i == len(jad) - 1:
            return k, a + min(t - t0, b - a - 1e-3), i
    return jad[-1][0], jad[-1][2] - 1e-3, len(jad) - 1


def yakuniy_vaqt(klip, ts):
    """Manba vaqti -> yakuniy vaqt (zakadr va subtitrni joylash uchun)."""
    jad, _ = reja()
    for k, a, b, t0, p, bosh in jad:
        if k == klip and a <= ts < b:
            return t0 + ts - a
    best = min((abs(ts - a), t0) for k, a, b, t0, p, bosh in jad if k == klip)
    return best[1]


# ---------------- ovoz ----------------

def ovoz_tayyorla():
    jad, L = reja()
    sr = 48000
    bolaklar = []
    for k, a, b, t0, p, bosh in jad:
        x, _ = oq.oqi(f"kesh/{k}.wav")
        s = x[int(round(a * sr)):int(round(b * sr))].copy()
        f = int(0.006 * sr)
        if len(s) > 2 * f:
            s[:f] *= np.linspace(0, 1, f)
            s[-f:] *= np.linspace(1, 0, f)
        bolaklar.append(s)
    nutq = np.concatenate(bolaklar)
    oq.yoz("kesh/nutq_kesilgan.wav", nutq, sr)
    # nutqni sifatli qilish: past chastota shovqini, yumshoq kompressor, sibilyant (s/sh) yumshatish
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "kesh/nutq_kesilgan.wav", "-af",
                    "highpass=f=80,lowpass=f=15000,deesser=i=0.3,"
                    "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2",
                    "-ar", "48000", "kesh/nutq_toza.wav"], check=True)
    return L


def miks(L):
    """Musiqa 3-soniyadan (foydalanuvchi), nutq ostida 'eshitar-eshitmas': ~-31 LUFS, gapda yana -6 dB."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from montaj.ovoz_miks import SR, _oqi, lufs, normallashtir
    v = _oqi("kesh/nutq_toza.wav", SR)
    n = len(v) + int(0.8 * SR)
    v = np.pad(v, (0, n - len(v)))
    m = _oqi("asl/musiqa.m4a", SR)[int(CFG["musiqa_boshi_s"] * SR):][:n]
    m = np.pad(m, (0, n - len(m)))
    m *= 10 ** ((CFG["musiqa_lufs"] - lufs(m, SR)) / 20)
    h = int(SR * 0.025)
    k = len(v) // h
    db = 20 * np.log10(np.sqrt((v[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9)
    mk = np.convolve((db > -42).astype(float), np.ones(8) / 8, mode="same")
    mk = np.pad(np.repeat(mk, h), (0, n - k * h), mode="edge")[:n]
    m *= 10 ** (-6 * mk / 20)
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    m[:fi] *= np.linspace(0, 1, fi)
    m[-fo:] *= np.linspace(1, 0, fo)
    x = v + m
    for t, nom, db_ in CFG["sfx"]:
        s = _oqi(str(SFX_DIR / f"{nom}.wav"), SR)
        i = int(t * SR)
        s = s[:max(0, n - i)] * 10 ** (db_ / 20)
        x[i:i + len(s)] += s
    info = normallashtir(x, SR, "kesh/yakuniy_ovoz.wav")
    return info, n / SR


# ---------------- video kadr ----------------

class Oqiydi:
    """Klip kadrlarini ketma-ket o'qiydi (ffmpeg pipe, avtorotatsiya bilan)."""

    def __init__(self):
        self.p, self.klip, self.i, self.kadr = None, None, -1, None

    def ol(self, klip, idx):
        if klip != self.klip or idx < self.i:
            if self.p:
                self.p.kill()
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"asl/{klip}.mov", "-f", "rawvideo",
                                       "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            self.klip, self.i, self.kadr = klip, -1, None
        while self.i < idx:
            b = self.p.stdout.read(SW * SH * 3)
            if len(b) < SW * SH * 3:
                break
            self.kadr = b
            self.i += 1
        return Image.frombytes("RGB", (SW, SH), self.kadr)


OQ = Oqiydi()


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def kamera_kadr(t):
    """Manba kadr + punch-in/zoom-o'tish (60 fps da hisoblanadi), 4K ga kattalashtirilgan."""
    jad, L = reja()
    klip, ts, i = manba_vaqt(t)
    idx = int(ts * SRC_FPS + 1e-6)
    im = OQ.ol(klip, idx)
    k, a, b, t0, punch, bosh = jad[i]
    z = PUNCH if punch else 1.0
    # bo'laklar orasida zoom-o'tish: oxirgi 0.2 s da +12% ga tortiladi, keyingi klip 112% dan qaytadi
    dur = b - a
    if i + 1 < len(jad) and jad[i + 1][5] and (t - t0) > dur - 0.2:
        z *= 1 + 0.12 * _ease(((t - t0) - (dur - 0.2)) / 0.2)
    if bosh and i > 0 and (t - t0) < 0.25:
        z *= 1 + 0.12 * (1 - _ease((t - t0) / 0.25))
    cw, ch = SW / z, SH / z
    cx = min(max(YUZ[0], cw / 2), SW - cw / 2)
    cy = min(max(YUZ[1] + (SH / 2 - YUZ[1]) * (1 / z), ch / 2), SH - ch / 2) if z > 1 else SH / 2
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return im.resize((OUT_W, OUT_H), Image.LANCZOS, box=box).convert("RGBA")


# ---------------- zakadr ----------------

KARTA = (150, 470, 930, 990)        # zakadr kartasi (safe zona ichida), 1080 tizimida; 3:2 ga yaqin


@lru_cache(maxsize=8)
def _rasm(yol, kesish=None):
    im = ImageOps.exif_transpose(Image.open(yol)).convert("RGB")
    if kesish:
        x0, y0, x1, y1 = kesish
        im = im.crop((int(im.width * x0), int(im.height * y0), int(im.width * x1), int(im.height * y1)))
    return im


@lru_cache(maxsize=4)
def _karta_maska(w, h, r):
    m = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=r * 3, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def zakadr(im, t):
    """Zakadr — to'liq ekran (9:16, cover): kirish 0.2 s (112% -> 100% zoom + fade), ichida Ken Burns 100 -> 106%,
    chiqish 0.2 s. Kichik manba rasmlar uchun yengil keskinlashtirish (UnsharpMask)."""
    from PIL import ImageFilter
    for z in CFG["zakadr"]:
        t0, t1 = z["t"], z["t"] + z["dur"]
        if not (t0 <= t < t1):
            continue
        r = _rasm(z["rasm"], tuple(z["kesish"]) if z.get("kesish") else None)
        u = (t - t0) / z["dur"]
        kir = _ease((t - t0) / 0.2)
        m = (1.12 - 0.12 * kir) * (1 + 0.06 * u) * z.get("zoom", 1.0)
        asp = OUT_W / OUT_H
        if r.width / r.height > asp:
            ch = r.height / m
            cw = ch * asp
        else:
            cw = r.width / m
            ch = cw / asp
        fx, fy = z.get("fokus", (0.5, 0.5))
        cx = min(max(r.width * fx, cw / 2), r.width - cw / 2)
        cy = min(max(r.height * fy, ch / 2), r.height - ch / 2)
        k = r.resize((OUT_W, OUT_H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        k = k.filter(ImageFilter.UnsharpMask(radius=3, percent=70, threshold=2)).convert("RGBA")
        a = kir * min(1.0, (t1 - t) / 0.2)
        if a < 0.999:
            k.putalpha(int(255 * a))
        im.alpha_composite(k)
        return True
    return False


def chizma_sahna(im, t):
    """'Chidamlilik' qismidagi to'liq ekranli chizma sahnalar (chizma.py)."""
    import chizma
    for c in CFG.get("chizma", []):
        t0, t1 = c["t0"], c["t1"]
        if not (t0 <= t < t1):
            continue
        s = chizma.sahna(c["tur"], t, t0, tuple(c["vaqtlar"]))
        kir = _ease((t - t0) / 0.22)
        a = kir * min(1.0, (t1 - t) / 0.22)
        m = 1.06 - 0.06 * kir
        if abs(m - 1) > 1e-3:
            w2, h2 = round(OUT_W * m), round(OUT_H * m)
            s = s.resize((w2, h2), Image.BICUBIC).crop(((w2 - OUT_W) // 2, (h2 - OUT_H) // 2,
                                                        (w2 - OUT_W) // 2 + OUT_W, (h2 - OUT_H) // 2 + OUT_H))
        if a < 0.999:
            s.putalpha(int(255 * a))
        im.alpha_composite(s)
        return True
    return False


# ---------------- subtitr ----------------

SHRIFT = "/home/user/reels-montaj/shriftlar/Oswald/Oswald-VariableFont_wght.ttf"
SUB_Y = 1300


@lru_cache(maxsize=1)
def subtitrlar():
    p = Path("subtitr.json")
    return json.load(open(p)) if p.exists() else []


@lru_cache(maxsize=8)
def _sf(o):
    f = ImageFont.truetype(SHRIFT, o)
    try:
        f.set_variation_by_axes([600])
    except Exception:
        pass
    return f


@lru_cache(maxsize=256)
def sub_rasm(matn, faol):
    S = 2
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    o = 66 * S
    while True:
        f = _sf(o)
        l, tt, r, b = d0.textbbox((0, 0), matn, font=f)
        if r - l <= 680 * S:
            break
        o -= 2 * S
    pw, ph = 34 * S, 20 * S
    im = Image.new("RGBA", (r - l + 2 * pw, b - tt + 2 * ph + 8 * S), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=24 * S, fill=(0, 0, 0, 150))
    x0 = pw - l
    dd.text((x0, ph - tt), matn, font=f, fill=(255, 255, 255, 255))
    if faol >= 0:
        s = matn.split(" ")
        xa = x0 + (dd.textbbox((0, 0), " ".join(s[:faol]) + " ", font=f)[2] if faol else l)
        xb = x0 + dd.textbbox((0, 0), " ".join(s[:faol + 1]), font=f)[2]
        y = ph - tt + b + 4 * S
        dd.rounded_rectangle((xa, y, xb, y + 6 * S), radius=3 * S, fill=(250, 205, 40, 255))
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
            for kk, ts in enumerate(c.get("sozlar", [])):
                if t >= ts + (0.12 if kk else 0):
                    faol = kk
            faol = min(faol, len(c["matn"].split(" ")) - 1)
            s = sub_rasm(c["matn"], faol)
            if a < 0.999:
                s = s.copy()
                s.putalpha(s.getchannel("A").point(lambda v: int(v * a)))
            cy = SUB_Y * 2 + (1 - k) * (12 if ulangan else 36) * 2
            im.alpha_composite(s, (round(OUT_W / 2 - s.width / 2), round(cy - s.height / 2)))
            return


def kadr(t):
    im = kamera_kadr(t)
    zakadr(im, t)
    chizma_sahna(im, t)
    subtitr(im, t)
    jad, L = reja()
    if t < 0.2:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, t / 0.2)
    if t > L + 0.55:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, max(0.0, (L + 0.8 - t) / 0.25))
    return im.convert("RGB")


if __name__ == "__main__":
    b = sys.argv[1]
    if b == "reja":
        jad, L = reja()
        for r in jad:
            print(r[0], f"{r[1]:.2f}-{r[2]:.2f} -> {r[3]:.2f}", "punch" if r[4] else "", "BOSH" if r[5] else "")
        print("jami", round(L, 2))
    elif b == "kadr":
        out = Path("kesh/kadr"); out.mkdir(parents=True, exist_ok=True)
        for v in map(float, sys.argv[2:]):
            kadr(v).save(out / f"t{v:05.2f}.png")
            print(out / f"t{v:05.2f}.png")
    elif b == "ovoz":
        L = ovoz_tayyorla()
        print(miks(L))
    elif b == "render":
        if "--tasdiq" not in sys.argv:
            sys.exit("TO'XTATILDI: render faqat foydalanuvchi tasdig'idan keyin (--tasdiq).")
        jad, L = reja()
        dur = L + 0.8
        n = round(dur * FPS)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-i", "kesh/yakuniy_ovoz.wav",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                              "-profile:v", "high", "-level", "5.2", "-color_primaries", "bt709",
                              "-color_trc", "bt709", "-colorspace", "bt709",
                              "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart",
                              "natija/shoxrux_01_4k60_v2.mp4"], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(kadr(i / FPS).tobytes())
            if i % 300 == 0:
                print(f"{i}/{n}", flush=True)
        p.stdin.close()
        sys.exit(p.wait())
