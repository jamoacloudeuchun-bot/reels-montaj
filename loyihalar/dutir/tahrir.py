"""DUTIR tahriri: ekrandagi "Do'tir" -> "Dutir", oxirgi kartada avatar + "RAKHMONALIYEV023".

Har kadrda element rang bo'yicha topiladi (animatsiya: kattalashish/fade avtomatik hisobga olinadi):
- plashkalar (tag0, tag7, pill53): plashka maskasi -> eski matn piksellari plashka rangi bilan bo'yaladi ->
  yangi matn shu balandlik/kenglik (tracking) bilan qayta chiziladi;
- stiker (qiya): burchak topiladi, tekislanib 1-qator qayta yoziladi, orqaga buriladi;
- subtitr so'zlari: so'z inpaint qilinadi, yangi so'z o'ng chetiga tekislab chiziladi;
- oxirgi karta: teal doira ichiga profil rasmi, "RISHTONCHASIGA" -> "RAKHMONALIYEV023" (soya bilan).
  python tahrir.py kadr 15 240 ...   |   python tahrir.py render
"""
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
N = 1710
INTER_EB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
INTER_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
OSWALD = "/home/user/reels-montaj/shriftlar/Oswald/Oswald-VariableFont_wght.ttf"
TEAL = np.array([6, 128, 160])
YEL = np.array([225, 165, 30])
SS = 4


def font(yol, o, wght=None):
    f = ImageFont.truetype(yol, max(4, int(o)))
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def yaqin(reg, rang, tol):
    return (np.abs(reg.astype(int) - rang).max(2) < tol)


def eng_katta(mask):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if n < 2:
        return None, None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return lab == i, st[i]


def teshik_toldir(m):
    m = m.astype(np.uint8)
    h, w = m.shape
    ff = m.copy()
    msk = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, msk, (0, 0), 1)
    return (m | (1 - ff)).astype(bool)


def matn_rasm(t, f, track, rang, alfa=1.0, soya=None):
    """Matnni tracking bilan RGBA ga chizish (SS marta katta, keyin kichraytiriladi)."""
    w = sum(f.getlength(c) for c in t) + track * (len(t) - 1)
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(w + 40), int(asc + desc + 40)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 20
    for c in t:
        if soya is not None:
            d.text((x + soya[0], 20 + soya[1]), c, font=f, fill=soya[2])
        d.text((x, 20), c, font=f, fill=tuple(int(v) for v in rang) + (int(255 * alfa),))
        x += f.getlength(c) + track
    return im


def olchov(t, f, track):
    im = matn_rasm(t, f, track, (255, 255, 255))
    a = np.asarray(im)[..., 3] > 100
    ys, xs = np.nonzero(a)
    return xs.min(), ys.min(), xs.max(), ys.max(), im


def mos_matn(eski, yangi, yol, h_px, w_px, wght=None):
    """Eski matnning o'lchangan balandligi (h_px) va kengligiga (w_px) mos shrift o'lchami va tracking."""
    lo, hi = 4 * SS, 200 * SS
    for _ in range(18):
        mid = (lo + hi) / 2
        x0, y0, x1, y1, _ = olchov(eski, font(yol, mid, wght), 0)
        if (y1 - y0) < h_px * SS:
            lo = mid
        else:
            hi = mid
    f = font(yol, lo, wght)
    x0, y0, x1, y1, _ = olchov(eski, f, 0)
    track = (w_px * SS - (x1 - x0)) / max(1, len(eski) - 1)
    return f, track


def qoy_matn(img, t, f, track, rang, cx=None, cy=None, right=None, bottom=None, alfa=1.0, soya=None):
    x0, y0, x1, y1, im = olchov(t, f, track)
    im = matn_rasm(t, f, track, rang, alfa, soya).crop((x0 - 8, y0 - 8, x1 + 8 + (soya[0] if soya else 0) + 8,
                                                         y1 + 8 + (soya[1] if soya else 0) + 8))
    im = im.resize((max(1, round(im.width / SS)), max(1, round(im.height / SS))), Image.LANCZOS)
    bw, bh = (x1 - x0) / SS, (y1 - y0) / SS
    if right is not None:
        px, py = right - bw - 2, bottom - bh - 2
    else:
        px, py = cx - bw / 2 - 2, cy - bh / 2 - 2
    base = Image.fromarray(img).convert("RGBA")
    base.alpha_composite(im, (int(round(px)), int(round(py))))
    return np.asarray(base.convert("RGB")).copy()


# ---------------- plashkalar ----------------

REF = {}


def plashka_olch(img, band, rang, tol):
    x0, y0, x1, y1 = band
    reg = img[y0:y1, x0:x1]
    comp, st = eng_katta(yaqin(reg, rang, tol))
    if comp is None:
        return None
    shape = teshik_toldir(cv2.morphologyEx(comp.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    ys, xs = np.nonzero(shape)
    return comp, shape, (xs.min(), ys.min(), xs.max(), ys.max()), st[cv2.CC_STAT_AREA]


def plashka(img, band, rang, tol, eski, yangi, yol, wght=None, min_area=1500, ref_kadr=None):
    """Matn geometriyasi barqaror kadrdan (ref_kadr) olinadi; har kadrda faqat plashka o'lchami bo'yicha masshtab."""
    x0, y0, x1, y1 = band
    key = (band, eski)
    if key not in REF:
        r = np.array(kadrlar()[ref_kadr])
        comp, shape, (px0, py0, px1, py1), _ = plashka_olch(r, band, rang, tol)
        reg = r[y0:y1, x0:x1]
        ichki = cv2.erode(shape.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        matn = ichki & ~comp
        ys, xs = np.nonzero(matn)
        core = cv2.erode(matn.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        REF[key] = dict(ph=py1 - py0, pcx=(px0 + px1) / 2, pcy=(py0 + py1) / 2,
                        th=ys.max() - ys.min() + 1, tw=xs.max() - xs.min() + 1,
                        dx=(xs.min() + xs.max()) / 2 - (px0 + px1) / 2, dy=(ys.min() + ys.max()) / 2 - (py0 + py1) / 2,
                        t_rang=np.median(reg[core], axis=0))
    R = REF[key]
    o = plashka_olch(img, band, rang, tol)
    if o is None or o[3] < min_area:
        return img
    comp, shape, (px0, py0, px1, py1), _ = o
    k = (py1 - py0) / R["ph"]
    if k < 0.3:
        return img
    reg = img[y0:y1, x0:x1]
    ichki = cv2.erode(shape.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    matn = ichki & ~comp
    p_rang = np.median(reg[comp], axis=0)
    out = img.copy()
    r2 = out[y0:y1, x0:x1]
    bo = cv2.dilate(matn.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & shape
    r2[bo] = p_rang
    f, track = mos_matn(eski, yangi, yol, R["th"] * k, R["tw"] * k, wght)
    cx = x0 + (px0 + px1) / 2 + R["dx"] * k
    cy = y0 + (py0 + py1) / 2 + R["dy"] * k
    return qoy_matn(out, yangi, f, track, R["t_rang"], cx=cx, cy=cy)


# ---------------- stiker (qiya) ----------------

def stiker(img, band, eski1, yangi1, yol, wght):
    x0, y0, x1, y1 = band
    reg = img[y0:y1, x0:x1]
    pm = yaqin(reg, TEAL, 40)
    comp, st = eng_katta(pm)
    if comp is None or st[cv2.CC_STAT_AREA] < 5000:
        return img
    shape = teshik_toldir(cv2.morphologyEx(comp.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)))
    cnt, _ = cv2.findContours(shape.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    (rcx, rcy), (rw, rh), ang = cv2.minAreaRect(max(cnt, key=cv2.contourArea))
    if rw < rh:
        ang += 90
    if ang > 45:
        ang -= 90
    M = cv2.getRotationMatrix2D((rcx, rcy), ang, 1.0)
    Mi = cv2.invertAffineTransform(M)
    hh, ww = reg.shape[:2]
    rot = cv2.warpAffine(reg, M, (ww, hh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    rshape = cv2.warpAffine(shape.astype(np.uint8), M, (ww, hh), flags=cv2.INTER_NEAREST).astype(bool)
    rteal = yaqin(rot, TEAL, 40)
    ichki = cv2.erode(rshape.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    matn = ichki & ~rteal
    rows = matn.sum(1)
    on = rows > 2
    # 1-qator: yuqoridagi birinchi uzluksiz qator bloki
    ys = np.nonzero(on)[0]
    if len(ys) == 0:
        return img
    a = ys[0]
    b = a
    while b + 1 < len(on) and (on[b + 1] or (b + 2 < len(on) and on[b + 2])):
        b += 1
    l1 = matn.copy()
    l1[:a] = False
    l1[b + 1:] = False
    yy, xx = np.nonzero(l1)
    th, tw = yy.max() - yy.min() + 1, xx.max() - xx.min() + 1
    cx, cy = (xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2
    t_rang = np.median(rot[cv2.erode(l1.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)], axis=0)
    p_rang = np.median(rot[rteal & rshape], axis=0)
    new = rot.copy()
    bo = cv2.dilate(l1.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & rshape
    new[bo] = p_rang
    f, track = mos_matn(eski1, yangi1, yol, th, tw, wght)
    new = qoy_matn(new, yangi1, f, track, t_rang, cx=cx, cy=cy)
    # o'zgargan hududni orqaga burish va faqat shu joyni almashtirish
    zona = np.zeros((hh, ww), np.uint8)
    zona[max(0, a - 6):b + 7, :] = 255
    zona = (zona.astype(bool) & rshape).astype(np.uint8) * 255
    back = cv2.warpAffine(new, Mi, (ww, hh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    zb = cv2.warpAffine(zona, Mi, (ww, hh), flags=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    zb = zb * cv2.erode(shape.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)[..., None]
    out = img.copy()
    out[y0:y1, x0:x1] = (reg * (1 - zb) + back * zb).astype(np.uint8)
    return out


# ---------------- subtitr so'zi ----------------

def subtitr_soz(img, box, eski, yangi, static_mask):
    x0, y0, x1, y1 = box
    reg = img[y0:y1, x0:x1]
    m = static_mask
    md = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(np.ascontiguousarray(reg), md, 5, cv2.INPAINT_TELEA)
    core = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    obs = reg[core].astype(float).mean(0)
    bgc = bg[core].astype(float).mean(0)
    alfa = float(np.clip(np.dot(obs - bgc, YEL - bgc) / (np.dot(YEL - bgc, YEL - bgc) + 1e-6), 0, 1))
    out = img.copy()
    out[y0:y1, x0:x1] = bg
    if alfa < 0.05:
        return out
    ys, xs = np.nonzero(m)
    th, tw = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    f, track = mos_matn(eski, yangi, INTER_B, th, tw)
    return qoy_matn(out, yangi, f, track, YEL, right=x0 + xs.max() + 1, bottom=y0 + ys.max() + 1, alfa=alfa)


def soz_maska(fr, box, f):
    x0, y0, x1, y1 = box
    reg = f[fr, y0:y1, x0:x1]
    m = yaqin(reg, YEL, 45)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    return m


# ---------------- oxirgi karta ----------------

AVATAR = None


def avatar():
    global AVATAR
    if AVATAR is None:
        im = Image.open("asl/profil.jpg").convert("RGB")
        a = np.asarray(im).astype(int)
        # skrinshotdagi yumaloq avatar: oq bo'lmagan eng katta hudud chap tomonda
        nonw = (a.min(2) < 235)
        nonw[:, im.width // 4:] = False
        comp, st = eng_katta(nonw)
        x, y, w, h = st[0], st[1], st[2], st[3]
        s = min(w, h)
        AVATAR = im.crop((x + (w - s) // 2, y + (h - s) // 2, x + (w - s) // 2 + s, y + (h - s) // 2 + s))
    return AVATAR


def oxirgi(img, fr):
    out = img.copy()
    # doira
    x0, y0, x1, y1 = 200, 620, 520, 860
    reg = out[y0:y1, x0:x1]
    comp, st = eng_katta(yaqin(reg, TEAL, 45))
    if comp is not None and st[cv2.CC_STAT_AREA] > 3000:
        shape = teshik_toldir(comp)
        ys, xs = np.nonzero(shape)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        r = (xs.max() - xs.min() + ys.max() - ys.min()) / 4
        d = int(2 * r) + 2
        av = avatar().resize((d * SS, d * SS), Image.LANCZOS)
        mk = Image.new("L", (d * SS, d * SS), 0)
        ImageDraw.Draw(mk).ellipse((0, 0, d * SS - 1, d * SS - 1), fill=255)
        av = av.resize((d, d), Image.LANCZOS)
        mk = mk.resize((d, d), Image.LANCZOS)
        # doira ichidagi asl shaffoflik (fade-in) — teal rangning yorqinligi bo'yicha
        p_rang = np.median(reg[comp], axis=0)
        alfa = float(np.clip(np.dot(p_rang - 60, TEAL - 60) / np.dot(TEAL - 60, TEAL - 60), 0, 1))
        mk = mk.point(lambda v: int(v * min(1.0, alfa * 1.05)))
        base = Image.fromarray(out).convert("RGBA")
        base.paste(av, (int(x0 + cx - d / 2), int(y0 + cy - d / 2)), mk)
        out = np.asarray(base.convert("RGB")).copy()
    # matn (geometriya 1690-kadrdan; fade-in — krem piksellar ulushi bo'yicha)
    x0, y0, x1, y1 = 40, 820, 680, 920
    if "end" not in REF:
        r = np.array(kadrlar()[1690])[y0:y1, x0:x1]
        cm = krem(r)
        ys, xs = np.nonzero(cm)
        core = cv2.erode(cm.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        f, track = mos_matn("RISHTONCHASIGA", "RAKHMONALIYEV023", OSWALD, ys.max() - ys.min() + 1,
                            xs.max() - xs.min() + 1, 700)
        bx0, _, bx1, _, _ = olchov("RAKHMONALIYEV023", f, track)
        yw = (bx1 - bx0) / SS
        if yw > 640:
            sc = 640 / yw
            f, track = mos_matn("RISHTONCHASIGA", "RAKHMONALIYEV023", OSWALD, (ys.max() - ys.min() + 1) * sc,
                                (xs.max() - xs.min() + 1) * sc, 700)
        yop = np.zeros(cm.shape, np.uint8)
        yop[max(0, ys.min() - 6):ys.max() + 12, max(0, xs.min() - 8):xs.max() + 14] = 1
        REF["end"] = dict(n=cm.sum(), cx=x0 + (xs.min() + xs.max()) / 2, cy=y0 + (ys.min() + ys.max()) / 2,
                          rang=np.median(r[core], axis=0), f=f, track=track, yop=yop)
    R = REF["end"]
    reg = out[y0:y1, x0:x1]
    alfa = float(np.clip(krem(reg).sum() / R["n"], 0, 1))
    if alfa < 0.05:
        return out
    out[y0:y1, x0:x1] = cv2.inpaint(np.ascontiguousarray(reg), R["yop"], 7, cv2.INPAINT_TELEA)
    return qoy_matn(out, "RAKHMONALIYEV023", R["f"], R["track"], R["rang"], cx=R["cx"], cy=R["cy"], alfa=alfa,
                    soya=(4 * SS, 4 * SS, (0, 0, 0, int(110 * alfa))))


def krem(reg):
    cm = (reg[..., 0] > 200) & (reg[..., 1] > 190) & (reg[..., 2] > 165) & (reg[..., 2] < 240) & \
         (reg[..., 0].astype(int) - reg[..., 2] > 15)
    return cv2.morphologyEx(cm.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)


# ---------------- kadr ----------------

F = None
MASKA = {}


def kadrlar():
    global F
    if F is None:
        F = np.memmap("kesh/frames.raw", np.uint8, "r", shape=(N, H, W, 3))
    return F


SUB7 = (150, 885, 300, 945)
SUB50 = (90, 885, 270, 945)


def e_tag0(img):
    return plashka(img, (100, 180, 620, 260), TEAL, 40, "RISHTON · DO‘TIR", "RISHTON · DUTIR", INTER_EB, ref_kadr=30)


def e_tag7(img):
    return plashka(img, (40, 175, 680, 265), YEL, 45, "DO‘TIR QISHLOG‘I", "DUTIR QISHLOG‘I", INTER_EB, ref_kadr=240)


def e_sub7(img):
    if "sub7" not in MASKA:
        MASKA["sub7"] = soz_maska(240, SUB7, kadrlar())
    return subtitr_soz(img, SUB7, "Do‘tir", "Dutir", MASKA["sub7"])


def e_st(img):
    return stiker(img, (30, 180, 690, 380), "DO‘TIRDA UNI", "DUTIRDA UNI", OSWALD, 700)


def e_sub50(img):
    if "sub50" not in MASKA:
        MASKA["sub50"] = soz_maska(1530, SUB50, kadrlar())
    return subtitr_soz(img, SUB50, "Do‘tirda", "Dutirda", MASKA["sub50"])


def e_pill(img):
    return plashka(img, (30, 1115, 690, 1180), TEAL, 40, "DO‘TIRLIK TANISHINGIZGA YUBORING",
                   "DUTIRLIK TANISHINGIZGA YUBORING", INTER_EB, ref_kadr=1640)


def e_end(img):
    return oxirgi(img, 0)


teal_c = lambda r: (np.abs(r.astype(int) - TEAL).max(2) < 40)
yel_c = lambda r: (np.abs(r.astype(int) - YEL).max(2) < 45)
# (oyna, tahrir, quyidagi "yarim" kadrlar uchun: {kadr: yaxshi_kadr}, band, rang funksiyasi)
ELEM = [
    ((0, 70), e_tag0, {}, (100, 180, 620, 260), teal_c),
    ((216, 263), e_tag7, {216: 217, 263: 262}, (40, 175, 680, 265), yel_c),
    ((212, 266), e_sub7, {}, None, None),
    ((1518, 1569), e_st, {1518: 1517, 1519: 1517}, (30, 180, 690, 380), teal_c),
    ((1518, 1555), e_sub50, {}, None, None),
    ((1601, 1658), e_pill, {1601: 1602}, (30, 1115, 690, 1180), teal_c),
    ((1662, 1709), e_end, {1662: 1664, 1663: 1664}, (200, 620, 520, 860), teal_c),
]
GCACHE = {}


def tag0_sonish(i, img):
    """tag0 o'chishi (71–78): joyi o'zgarmaydi -> delta * alfa (alfa — eng kichik kvadratlar, fon = 80-kadr)."""
    f = kadrlar()
    x0, y0, x1, y1 = 100, 180, 620, 260
    if "tag0g" not in GCACHE:
        og = np.array(f[70])
        GCACHE["tag0g"] = (og, e_tag0(og.copy()), np.array(f[80]))
    og, eg, bb = GCACHE["tag0g"]
    O = og[y0:y1, x0:x1].astype(np.float32)
    B = bb[y0:y1, x0:x1].astype(np.float32)
    X = img[y0:y1, x0:x1].astype(np.float32)
    d = O - B
    a = float(np.clip(((X - B) * d).sum() / ((d * d).sum() + 1e-6), 0, 1))
    out = img.copy()
    out[y0:y1, x0:x1] = np.clip(X + a * (eg[y0:y1, x0:x1].astype(np.float32) - O), 0, 255).astype(np.uint8)
    return out


def ishla(i, img):
    if 71 <= i <= 74:
        return tag0_sonish(i, img)
    """Yarim (fade/pop) kadrlar 1–2 ta: ular qo'shni to'liq kadrning tahrirlangan nusxasi bilan almashtiriladi
    (eski matn ko'rinib qolmasligi uchun; 30 fps da 1 kadr sezilmaydi)."""
    f = kadrlar()
    for (a, b), fn, yarim, band, rf in ELEM:
        if a <= i <= b and i in yarim:
            g = yarim[i]
            return ishla(g, np.array(f[g])) if g != i else img
    for (a, b), fn, yarim, band, rf in ELEM:
        if a <= i <= b:
            img = fn(img)
    return img


if __name__ == "__main__":
    b = sys.argv[1]
    if b == "kadr":
        f = kadrlar()
        for s in sys.argv[2:]:
            i = int(s)
            Image.fromarray(ishla(i, np.array(f[i]))).save(f"kesh/t{i}.png")
            print(f"kesh/t{i}.png")
    elif b == "render":
        f = kadrlar()
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", "30", "-i", "-", "-i", "kesh/ovoz_dutir.wav", "-map", "0:v", "-map", "1:a",
                              "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
                              "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                              "natija/dutir_tahrir.mp4"], stdin=subprocess.PIPE)
        for i in range(N):
            p.stdin.write(ishla(i, np.array(f[i])).tobytes())
        p.stdin.close()
        sys.exit(p.wait())
