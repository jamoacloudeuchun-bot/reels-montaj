"""Videodagi 3 odamning yuzini 3 ta yangi yuzga almashtirish (hamma rozi, foydalanuvchi aytgan).
Bepul, lokal: InsightFace buffalo_l (aniqlash + tanib olish) + inswapper_128 (notijorat litsenziya).
Raqamlash (REJA.md): 1 = kepkali, 2 = yosh yigit, 3 = to'q ko'k futbolkali.
Har kadrdagi yuz videodagi qaysi odam ekanini embedding o'xshashligi bilan aniqlaymiz (1:1 moslash).

  python yuz3.py kadr 2 4 6 30          # sinov kadrlari (asl | yangi)
  python yuz3.py video 0 10 --tasdiq    # [boshi, oxiri] soniya oralig'ini render
"""
import subprocess, sys
from pathlib import Path
import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis

VIDEO = "asl/video.mp4"
VW, VH, FPS = 720, 900, 30
MANBA = {1: ["1c.jpg", "1a.png", "1b.jpg"], 2: ["2b.jpg", "2a.jpg"], 3: ["3b.jpg", "3a.jpg"]}
# videodagi odamlarni tanish uchun: 2-soniyadagi kadrda chapdan o'ngga 1, 2, 3
TANISH_T = 2.0
MIN_ISHONCH, MIN_YUZ, MIN_OXSH = 0.5, 22, 0.20

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
app.prepare(ctx_id=-1, det_size=(640, 640))
swapper = insightface.model_zoo.get_model(str(Path.home() / ".insightface/models/inswapper_128.onnx"),
                                          providers=["CPUExecutionProvider"])


def kadr_ol(t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", VIDEO, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(VH, VW, 3).copy()


def manba_yuzlar():
    natija = {}
    for k, fayllar in MANBA.items():
        yuzlar = []
        for f in fayllar:
            fs = sorted(app.get(cv2.imread("asl/odamlar/" + f)), key=lambda x: -(x.bbox[2] - x.bbox[0]))
            if fs:
                yuzlar.append(fs[0])
        asos = max(yuzlar, key=lambda x: (x.bbox[2] - x.bbox[0]) * x.det_score)
        emb = np.mean([y.normed_embedding for y in yuzlar], axis=0)
        asos.embedding = emb / np.linalg.norm(emb) * np.linalg.norm(asos.embedding)
        natija[k] = asos
    return natija


def nishon_embedlar():
    fs = sorted([f for f in app.get(kadr_ol(TANISH_T)) if f.det_score > 0.6], key=lambda f: f.bbox[0])
    assert len(fs) == 3, f"{TANISH_T}s da 3 yuz topilmadi: {len(fs)}"
    return {i + 1: f.normed_embedding for i, f in enumerate(fs)}


MANBA_Y = manba_yuzlar()
NISHON = nishon_embedlar()


def almashtir(kadr):
    fs = [f for f in app.get(kadr) if f.det_score >= MIN_ISHONCH and f.bbox[2] - f.bbox[0] >= MIN_YUZ]
    juftlar = sorted(((float(f.normed_embedding @ e), i, k) for i, f in enumerate(fs) for k, e in NISHON.items()),
                     reverse=True)
    band_f, band_k, tanlov = set(), set(), []
    for s, i, k in juftlar:
        if s < MIN_OXSH or i in band_f or k in band_k:
            continue
        band_f.add(i); band_k.add(k); tanlov.append((i, k, s))
    natija = kadr
    for i, k, s in tanlov:
        natija = swapper.get(natija, fs[i], MANBA_Y[k], paste_back=True)
    return natija, tanlov, fs


if __name__ == "__main__":
    if sys.argv[1] == "kadr":
        out = Path("kesh/korik"); out.mkdir(parents=True, exist_ok=True)
        qator = []
        for t in map(float, sys.argv[2:]):
            asl = kadr_ol(t)
            yangi, tanlov, fs = almashtir(asl)
            print(t, "yuzlar:", len(fs), "almashdi:", [(k, round(s, 2)) for _, k, s in tanlov])
            belgi = yangi.copy()
            for i, k, s in tanlov:
                x0, y0 = map(int, fs[i].bbox[:2])
                cv2.putText(belgi, str(k), (x0, max(20, y0 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
            qator.append(np.hstack([asl, belgi]))
        cv2.imwrite(str(out / "sinov.jpg"), np.vstack(qator), [cv2.IMWRITE_JPEG_QUALITY, 90])
    elif sys.argv[1] == "video":
        if "--tasdiq" not in sys.argv:
            sys.exit("TO'XTATILDI: render faqat tasdiqdan keyin (--tasdiq).")
        t0, t1 = float(sys.argv[2]), float(sys.argv[3])
        Path("natija").mkdir(exist_ok=True)
        chiq = f"natija/almashtirish_{int(t0)}-{int(t1)}s.mp4"
        dek = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", VIDEO,
                                "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        enk = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{VW}x{VH}",
                                "-r", str(FPS), "-i", "-", "-ss", str(t0), "-t", str(t1 - t0), "-i", VIDEO,
                                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                                "-movflags", "+faststart", chiq], stdin=subprocess.PIPE)
        n = VW * VH * 3
        i = jami = 0
        while True:
            b = dek.stdout.read(n)
            if len(b) < n:
                break
            k, tanlov, _ = almashtir(np.frombuffer(b, np.uint8).reshape(VH, VW, 3).copy())
            jami += len(tanlov)
            enk.stdin.write(k.tobytes())
            i += 1
            if i % 60 == 0:
                print(i, "kadr", flush=True)
        enk.stdin.close(); enk.wait()
        print("kadrlar:", i, "almashtirilgan yuzlar:", jami, "->", chiq)
