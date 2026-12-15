"""ProHome posti, 2-konsepsiya: 3D render sovrinlar + samolyot illyuminatori orqali Umra.
Ierarxiya: 1) iPhone 17 Pro (yagona katta fokus)  2) Umra  3) 50+ maishiy texnika.
Kerak: kesh/r_tel.png, kesh/r_tex.png (render3d.py), asl/kaba_kun.png, asl/post_asl.jpg
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import post as B
from post import P, font, gradient, radial, maska_shakl, quy, grad_rrect, matn, SARIQ, OQ, W, H

random.seed(11)


def bokeh(img, n=26):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = random.uniform(0, W), random.uniform(300, 1150)
        r = random.uniform(6, 22)
        d.ellipse((P(x - r), P(y - r), P(x + r), P(y + r)), fill=(255, 215, 120, random.randint(25, 70)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(P(3))))


def nur_konus(img, x, y_top, w_bot, y_bot, a=34):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(P(x - 40), P(y_top)), (P(x + 40), P(y_top)), (P(x + w_bot / 2), P(y_bot)),
                                 (P(x - w_bot / 2), P(y_bot))], fill=(255, 240, 200, a))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(P(26))))


def joyla(img, yol, cx, bottom, h, kesish=True):
    r = Image.open(yol).convert('RGBA')
    if kesish:
        al = r.split()[3].point(lambda v: 255 if v > 60 else 0)
        r = r.crop(al.getbbox())
    k = P(h) / r.size[1]
    r = r.resize((int(r.size[0] * k), P(h)), Image.LANCZOS)
    img.alpha_composite(r, (P(cx) - r.size[0] // 2, P(bottom) - r.size[1]))
    return r.size[0] / S


S = B.S


def illyuminator(img, cx, cy, w, h):
    """Samolyot oynasi: oq plastik ramka, ichida Makka ko'rinishi."""
    # tashqi ramka
    fw, fh = w + 44, h + 44
    rad = min(fw, fh) * 0.46
    g = gradient(P(fw), P(fh), (250, 250, 252), (196, 200, 208))
    m = maska_shakl(g.size, lambda d: d.rounded_rectangle((0, 0, g.size[0] - 1, g.size[1] - 1), P(rad), fill=255))
    img.alpha_composite(radial(img.size[0], img.size[1], P(cx), P(cy), P(fw * 0.9), (255, 220, 140), 0.45))
    quy(img, g, m, (P(cx - fw / 2), P(cy - fh / 2)))
    # ichki chuqurlik (ramka ichki qirrasi)
    iw, ih = w + 14, h + 14
    g2 = gradient(P(iw), P(ih), (150, 156, 166), (232, 234, 238))
    m2 = maska_shakl(g2.size, lambda d: d.rounded_rectangle((0, 0, g2.size[0] - 1, g2.size[1] - 1), P(rad * 0.82), fill=255))
    quy(img, g2, m2, (P(cx - iw / 2), P(cy - ih / 2)))
    # oyna ichidagi manzara: Ka'ba surati + kichik samolyot
    src_w = 860
    src_h = int(src_w * h / w)
    foto = B.umra_foto(w, h, 'asl/kaba_kun.png', (155, 1688 - src_h, 155 + src_w, 1688), samolyot=False)
    m3 = maska_shakl(foto.size, lambda d: d.rounded_rectangle((0, 0, foto.size[0] - 1, foto.size[1] - 1), P(rad * 0.74), fill=255))
    quy(img, foto, m3, (P(cx - w / 2), P(cy - h / 2)))
    # shisha yaltirog'i
    hl = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).polygon([(P(cx - w * 0.5), P(cy - h * 0.05)), (P(cx - w * 0.05), P(cy - h * 0.5)),
                                (P(cx + w * 0.12), P(cy - h * 0.5)), (P(cx - w * 0.5), P(cy + h * 0.14))],
                               fill=(255, 255, 255, 34))
    quy(img, hl, maska_shakl(img.size, lambda d: d.rounded_rectangle(
        (P(cx - w / 2), P(cy - h / 2), P(cx + w / 2), P(cy + h / 2)), P(rad * 0.74), fill=255)))


def yorliq(img, x, y, kicker, nom, anchor='l', nom_px=44):
    d = ImageDraw.Draw(img)
    a = 'ls' if anchor == 'l' else ('ms' if anchor == 'm' else 'rs')
    matn(d, (x, y), kicker, font(22, 800), SARIQ, anchor=a)
    matn(d, (x, y + nom_px + 8), nom, font(nom_px, 900), OQ, anchor=a)


def main():
    img = B.fon()
    bokeh(img)
    B.konfetti(img, 60, zona=[(120, 120, 960, 300), (30, 300, 1050, 1230)])
    nur_konus(img, 330, 0, 520, 760, 40)

    # logo + sarlavha
    asl = Image.open('asl/post_asl.jpg').convert('RGB')
    logo = asl.crop((330, 46, 694, 134)).resize((P(330), P(80)), Image.LANCZOS)
    lm = maska_shakl(logo.size, lambda d: d.rounded_rectangle((0, 0, logo.size[0] - 1, logo.size[1] - 1), P(20), fill=255))
    img.paste(logo, (P(540) - logo.size[0] // 2, P(26)), lm)
    d = ImageDraw.Draw(img)
    matn(d, (540, 144), "DO'STINGIZNI TAKLIF QILING", font(32, 800), SARIQ)
    matn(d, (540, 202), "SOVG'ALARNI", font(72, 900), OQ)
    matn(d, (540, 278), "YUTIB OLING!", font(72, 900), SARIQ)

    # ===== 1. BOSH SOVRIN — iPhone 17 Pro
    # orqa fonda katta "17" (qatlamli chuqurlik)
    gh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(gh).text((P(330), P(555)), "17", font=font(420, 900), fill=(255, 255, 255, 18), anchor='mm')
    img.alpha_composite(gh)
    img.alpha_composite(radial(P(W), P(H), P(330), P(540), P(300), (255, 205, 110), 0.65))
    # pol yorug'ligi
    pol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pol).ellipse((P(130), P(700), P(530), P(750)), fill=(255, 220, 140, 120))
    img.alpha_composite(pol.filter(ImageFilter.GaussianBlur(P(14))))
    joyla(img, 'kesh/r_tel.png', 330, 728, 400)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((P(612), P(402), P(842), P(446)), P(22), fill=(225, 30, 45))
    matn(d, (727, 424), "BOSH SOVRIN", font(24, 900), OQ)
    matn(d, (606, 540), "iPhone", font(96, 900), OQ, anchor='ls')
    matn(d, (606, 640), "17 Pro", font(96, 900), SARIQ, anchor='ls')
    for x, y, r in ((560, 360, 14), (140, 430, 16), (520, 700, 12)):
        B.yulduzcha(img, x, y, r)

    # ===== 2. UMRA — illyuminator
    illyuminator(img, 205, 905, 210, 270)
    # kichik samolyot va punktir yo'l
    yol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    yd = ImageDraw.Draw(yol)
    pts = [(205 + 190 * math.cos(t), 905 - 180 * math.sin(t)) for t in np.linspace(math.radians(-10), math.radians(70), 40)]
    for i in range(0, len(pts) - 1, 2):
        yd.line([(P(pts[i][0]), P(pts[i][1])), (P(pts[i + 1][0]), P(pts[i + 1][1]))], fill=(255, 255, 255, 170), width=P(3))
    img.alpha_composite(yol)
    sm = B.samolyot_real(P(70)).rotate(52, resample=Image.BICUBIC, expand=True)
    px, py = 205 + 190 * math.cos(math.radians(74)), 905 - 180 * math.sin(math.radians(74))
    img.alpha_composite(sm, (P(px) - sm.size[0] // 2, P(py) - sm.size[1] // 2))
    yorliq(img, 205, 1092, "2-SOVRIN", "UMRA safari", anchor='m', nom_px=40)

    # ===== 3. 50+ MAISHIY TEXNIKA — 3D render
    img.alpha_composite(radial(P(W), P(H), P(720), P(930), P(330), (255, 215, 130), 0.45))
    pol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pol).ellipse((P(420), P(1030), P(1030), P(1080)), fill=(255, 220, 140, 90))
    img.alpha_composite(pol.filter(ImageFilter.GaussianBlur(P(14))))
    joyla(img, 'kesh/r_tex.png', 728, 1056, 235)
    yorliq(img, 722, 1092, "3-SOVRIN", "50+ MAISHIY TEXNIKA", anchor='m', nom_px=40)

    d = ImageDraw.Draw(img)
    matn(d, (722, 1170), "muzlatgich, televizor, kir yuvish mashinasi...", font(21, 700), OQ)

    # CTA + qadamlar
    for cx, s in ((205, "1. Yuklab oling"), (540, "2. Do'st taklif qiling"), (875, "3. Yutib oling")):
        pass
    grad_rrect(img, (150, 1206, 930, 1326), 60, (255, 255, 255), (255, 255, 255))
    grad_rrect(img, (157, 1213, 923, 1319), 54, (60, 220, 120), (20, 165, 78))
    d = ImageDraw.Draw(img)
    matn(d, (540, 1252), "BEPUL YUKLAB OLING", font(44, 900), OQ)
    matn(d, (540, 1296), "1. Yuklab oling  •  2. Do'st taklif qiling  •  3. Yutib oling", font(20, 700), (230, 255, 236))

    out = img.convert('RGB').resize((W, H), Image.LANCZOS)
    out.save('natija/prohome_post_v2.png')
    print('ok')


if __name__ == '__main__':
    main()
