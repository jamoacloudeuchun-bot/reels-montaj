"""ProHome posti, 3-konsepsiya: billbord qoidalari (3 soniyada o'qiladi).
Chapda katta sarlavha, o'ngda katta iPhone (yagona fokus), pastda 2 ta sovrin, bitta CTA.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import post as B
import post2 as B2
from post import P, font, gradient, radial, maska_shakl, quy, grad_rrect, matn, SARIQ, OQ, W, H

random.seed(5)
QIZIL = (228, 32, 48)


def yulduz_belgi(img, cx, cy, r, qatorlar, burchak=-12):
    """Qizil 'starburst' belgi."""
    lay = Image.new('RGBA', (P(2 * r + 20), P(2 * r + 20)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = lay.size[0] / 2
    n = 20
    pts = []
    for i in range(2 * n):
        rr = P(r) if i % 2 == 0 else P(r * 0.86)
        a = math.pi * i / n
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=QIZIL)
    d.ellipse((c - P(r * 0.76), c - P(r * 0.76), c + P(r * 0.76), c + P(r * 0.76)), outline=OQ, width=P(3))
    y0 = c - P(16) * (len(qatorlar) - 1)
    for i, (s, px) in enumerate(qatorlar):
        d.text((c, y0 + i * P(32)), s, font=font(px, 900), fill=OQ, anchor='mm')
    lay = lay.rotate(burchak, resample=Image.BICUBIC)
    img.alpha_composite(lay, (P(cx) - lay.size[0] // 2, P(cy) - lay.size[1] // 2))


def main():
    img = B.fon()
    B2.bokeh(img, 22)
    B.konfetti(img, 45, zona=[(30, 30, 1050, 1340)])
    # o'ng tomonda telefonga projektor
    B2.nur_konus(img, 820, 0, 560, 720, 46)
    img.alpha_composite(radial(P(W), P(H), P(800), P(430), P(340), (255, 205, 110), 0.7))

    # logo (chap tepada)
    asl = Image.open('asl/post_asl.jpg').convert('RGB')
    logo = asl.crop((330, 46, 694, 134)).resize((P(300), P(73)), Image.LANCZOS)
    lm = maska_shakl(logo.size, lambda d: d.rounded_rectangle((0, 0, logo.size[0] - 1, logo.size[1] - 1), P(18), fill=255))
    img.paste(logo, (P(56), P(48)), lm)

    # sarlavha (chap ustun, chapga tekislangan)
    d = ImageDraw.Draw(img)
    matn(d, (60, 204), "DO'STINGIZNI", font(36, 800), SARIQ, anchor='ls')
    matn(d, (60, 246), "TAKLIF QILING", font(36, 800), SARIQ, anchor='ls')
    matn(d, (56, 342), "SOVG'ALARNI", font(70, 900), OQ, anchor='ls')
    matn(d, (52, 470), "YUTIB", font(140, 900), SARIQ, anchor='ls')
    matn(d, (52, 600), "OLING!", font(140, 900), SARIQ, anchor='ls')

    # iPhone (o'ngda, katta)
    pol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pol).ellipse((P(600), P(640), P(1040), P(700)), fill=(255, 220, 140, 130))
    img.alpha_composite(pol.filter(ImageFilter.GaussianBlur(P(16))))
    B2.joyla(img, 'kesh/r_tel.png', 815, 672, 520)
    yulduz_belgi(img, 655, 205, 80, [("BOSH", 25), ("SOVRIN", 24)])
    d = ImageDraw.Draw(img)
    matn(d, (815, 740), "iPhone 17 Pro", font(58, 900), OQ)

    # ajratuvchi ingichka oltin chiziq
    d.line([(P(60), P(800)), (P(1020), P(800))], fill=(230, 180, 60), width=P(2))

    # 2. Umra
    B2.illyuminator(img, 200, 965, 150, 190)
    yol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    yd = ImageDraw.Draw(yol)
    pts = [(200 + 150 * math.cos(t), 965 - 140 * math.sin(t)) for t in np.linspace(math.radians(70), math.radians(150), 30)]
    for i in range(0, len(pts) - 1, 2):
        yd.line([(P(pts[i][0]), P(pts[i][1])), (P(pts[i + 1][0]), P(pts[i + 1][1]))], fill=(255, 255, 255, 170), width=P(3))
    img.alpha_composite(yol)
    sm = B.samolyot_real(P(56)).rotate(-20, resample=Image.BICUBIC, expand=True)
    px, py = 200 + 150 * math.cos(math.radians(62)), 965 - 140 * math.sin(math.radians(62))
    img.alpha_composite(sm, (P(px) - sm.size[0] // 2, P(py) - sm.size[1] // 2))
    d = ImageDraw.Draw(img)
    matn(d, (330, 940), "UMRA", font(64, 900), OQ, anchor='ls')
    matn(d, (332, 990), "SAFARI", font(38, 900), SARIQ, anchor='ls')

    # 3. Maishiy texnika
    img.alpha_composite(radial(P(W), P(H), P(800), P(990), P(230), (255, 215, 130), 0.4))
    B2.joyla(img, 'kesh/r_tex.png', 812, 1052, 175)
    d = ImageDraw.Draw(img)
    matn(d, (812, 1100), "50+ MAISHIY TEXNIKA", font(36, 900), OQ)

    # CTA
    grad_rrect(img, (60, 1172, 1020, 1300), 64, (255, 255, 255), (255, 255, 255))
    grad_rrect(img, (67, 1179, 1013, 1293), 58, (60, 220, 120), (20, 165, 78))
    d = ImageDraw.Draw(img)
    matn(d, (540, 1226), "BEPUL YUKLAB OLING", font(54, 900), OQ)
    matn(d, (540, 1270), "Yuklab oling  →  Do'st taklif qiling  →  Yutib oling", font(22, 700), (230, 255, 236))

    out = img.convert('RGB').resize((W, H), Image.LANCZOS)
    out.save('natija/prohome_post_v3.png')
    print('ok')


if __name__ == '__main__':
    main()
