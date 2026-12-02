"""Yuz almashtirish (foydalanuvchi va rasmdagi odamning roziligi bilan, fantastik trend videosi uchun).

Model: InsightFace buffalo_l (aniqlash + tanib olish) va inswapper_128 (notijorat litsenziya).
Manba yuz: bir nechta rasmdagi yuz embeddinglarining o'rtachasi (barqarorroq o'xshashlik).
Faqat yuz aniq ko'ringan kadrlar o'zgaradi (aniqlash ishonchi va yuz o'lchami bo'yicha);
orqasi bilan turgan va kichik yuzli kadrlarga tegilmaydi. Ovoz o'zgarmaydi.

  python yuz_almashtir.py kadr 4.0 5.5 6.8        # sinov kadrlari
  python yuz_almashtir.py video --tasdiq           # to'liq video
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis

MANBA = ["asl/yuz1.jpg", "asl/yuz2.jpg", "asl/yuz3.jpg", "asl/yuz4.jpg"]
VIDEO = "asl/video.mp4"
MIN_ISHONCH, MIN_YUZ_PX = 0.55, 40

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
app.prepare(ctx_id=-1, det_size=(640, 640))
swapper = insightface.model_zoo.get_model(str(Path.home() / ".insightface/models/inswapper_128.onnx"),
                                          providers=["CPUExecutionProvider"])


def manba_yuz():
    yuzlar = []
    for f in MANBA:
        im = cv2.imread(f)
        fs = sorted(app.get(im), key=lambda x: -(x.bbox[2] - x.bbox[0]))
        if fs:
            yuzlar.append(fs[0])
    asos = max(yuzlar, key=lambda x: x.det_score)
    emb = np.mean([y.normed_embedding for y in yuzlar], axis=0)
    asos.embedding = emb / np.linalg.norm(emb) * np.linalg.norm(asos.embedding)
    return asos


MANBA_YUZ = None


def almashtir(kadr):
    global MANBA_YUZ
    if MANBA_YUZ is None:
        MANBA_YUZ = manba_yuz()
    natija = kadr
    soni = 0
    for f in app.get(kadr):
        w = f.bbox[2] - f.bbox[0]
        if f.det_score < MIN_ISHONCH or w < MIN_YUZ_PX:
            continue
        natija = swapper.get(natija, f, MANBA_YUZ, paste_back=True)
        soni += 1
    return natija, soni


def kadr_ol(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", VIDEO, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(1280, 720, 3).copy()


if __name__ == "__main__":
    if sys.argv[1] == "kadr":
        out = Path("korik"); out.mkdir(exist_ok=True)
        qator = []
        for t in map(float, sys.argv[2:]):
            asl = kadr_ol(t)
            yangi, n = almashtir(asl)
            print(t, "yuz:", n)
            qator.append(np.hstack([asl, yangi]))
        cv2.imwrite(str(out / "sinov_asl_yangi.jpg"), np.vstack(qator), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif sys.argv[1] == "video":
        if "--tasdiq" not in sys.argv:
            sys.exit("TO'XTATILDI: to'liq video faqat foydalanuvchi tasdig'idan keyin (--tasdiq).")
        Path("natija").mkdir(exist_ok=True)
        dek = subprocess.Popen(["ffmpeg", "-v", "error", "-i", VIDEO, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                               stdout=subprocess.PIPE)
        enk = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "720x1280",
                                "-r", "24", "-i", "-", "-i", VIDEO, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                                "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy",
                                "-movflags", "+faststart", "natija/qahramon_yuz.mp4"], stdin=subprocess.PIPE)
        n = 720 * 1280 * 3
        i = jami = 0
        while True:
            b = dek.stdout.read(n)
            if len(b) < n:
                break
            k, s = almashtir(np.frombuffer(b, np.uint8).reshape(1280, 720, 3).copy())
            jami += s
            enk.stdin.write(k.tobytes())
            i += 1
            if i % 48 == 0:
                print(i, "kadr", flush=True)
        enk.stdin.close()
        enk.wait()
        print("kadrlar:", i, "almashtirilgan yuzlar:", jami)
