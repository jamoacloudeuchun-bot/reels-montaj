"""Zarba animatsiyasi: to'p kameraga yaqin joydan (katta) darvoza tomon (kichik) uchadi.

natija: "gol" (to'rga kiradi, to'r silkinadi, tirgaklar to'p oldida qoladi),
        "tepa" (to'sin ustidan), "chap"/"o'ng" (tirgak yonidan), "tirgak" (tirgakka tegib qaytadi).
Iz: orqada xiralashib boruvchi kichik nuqtalar (sprayt), shuning uchun chetlari silliq.
Koordinatalar 1080x1920 tizimida; chizishda S ga ko'paytiriladi.
"""
import math

from PIL import Image

import grafika as g

L, T, R_, B = g.DARVOZA
NISHON = {
    "gol": ((L + R_) / 2 + 60, T + 70),
    "tepa": ((L + R_) / 2 + 30, T - 90),
    "chap": (L - 70, T + 110),
    "o'ng": (R_ + 70, T + 90),
    "tirgak": (R_ - 4, T + 60),
}


def _ease(u):
    return 1 - (1 - u) ** 2


def holat(t, t0, natija, boshi=(540, 1480), dur=0.55):
    """(x, y, diam) yoki None. dur — darvozagacha uchish vaqti."""
    u = (t - t0) / dur
    if u < 0:
        return None
    nx, ny = NISHON[natija]
    if u <= 1:
        k = _ease(u)
        x = boshi[0] + (nx - boshi[0]) * k
        y = boshi[1] + (ny - boshi[1]) * k - 160 * math.sin(math.pi * k) * (1.3 if natija == "tepa" else 1)
        diam = 110 - 82 * k
        return x, y, diam
    # darvozadan keyin
    v = (t - t0 - dur)
    if natija == "gol":
        if v > 0.6:
            return None
        return nx + 20 * v, ny + 120 * v * v, 28        # to'rda pastga sirg'aladi
    if natija == "tirgak":
        if v > 0.45:
            return None
        return nx - 260 * v, ny + 300 * v, 28 + 30 * v   # qaytib chiqadi
    if v > 0.25:
        return None
    dx = {"tepa": 0, "chap": -1, "o'ng": 1}[natija]
    return nx + dx * 160 * v, ny - (200 * v if natija == "tepa" else 40 * v), 28 - 10 * v


def chiz(im, t, t0, natija, S=2, boshi=(540, 1480), dur=0.55, iz=True):
    h = holat(t, t0, natija, boshi, dur)
    if h is None:
        return
    if iz and t - t0 < dur:
        for j in range(1, 6):
            hp = holat(t - j * 0.035, t0, natija, boshi, dur)
            if hp is None:
                break
            dd = max(4, int(hp[2] * S * 0.35))
            nq = Image.new("RGBA", (dd, dd), (0, 0, 0, 0))
            from PIL import ImageDraw
            ImageDraw.Draw(nq).ellipse((0, 0, dd - 1, dd - 1), fill=(255, 255, 255, int(150 * (1 - j / 6))))
            im.alpha_composite(nq, (int(hp[0] * S - dd / 2), int(hp[1] * S - dd / 2)))
    x, y, diam = h
    b = g.top(max(6, int(diam * S)))
    im.alpha_composite(b, (int(x * S - b.width / 2), int(y * S - b.height / 2)))
    if natija == "gol" and t - t0 >= dur * 0.85:
        im.alpha_composite(g.darvoza_qatlam(S, True))        # tirgaklar to'p oldida


def tor_silkinishi(t, t0, dur=0.55):
    """Gol paytida to'r "nafas oladi": 0..1 (keyin pasayadi)."""
    v = t - t0 - dur
    if v < 0 or v > 0.5:
        return 0.0
    return math.sin(math.pi * v / 0.5)
