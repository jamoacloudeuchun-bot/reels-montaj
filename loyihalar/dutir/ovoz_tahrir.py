"""'Do'tir' -> 'Dutir': har uch joyda o' unlisi o'rniga diktorning o'zi aytgan 'u' unlisi qo'yiladi
(manba: 'uni' so'zidagi u, ~49.36–49.47 s). Undosh (d, t) va qolgan qism asl. Uzunlik — resampling bilan
moslanadi (kichik farq, ±15%), balandlik RMS bo'yicha tenglanadi, ulanishlarda 8 ms krossfeyd.
  python ovoz_tahrir.py kirish.wav chiqish.wav"""
import sys, wave
import numpy as np

# (o' unlisi oralig'i, manba 'u' oralig'i) — Whisper bilan tekshirib tanlangan:
# 'Bugun' so'zidagi u (b_g orasida, burunsiz) 1–2-joyda, 'suvga'dagi u 3-joyda eng toza "Dutir" berdi.
JOYLAR = [((7.485, 7.545), (48.405, 48.47)), ((50.895, 50.965), (48.405, 48.47)), ((53.660, 53.725), (26.25, 26.31))]


def oqi(f):
    w = wave.open(f); sr = w.getframerate()
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768, sr


def yoz(f, x, sr):
    w = wave.open(f, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def chozish(m, n, sr):
    """Balandlikni (pitch) saqlab n namunaga cho'zish — ffmpeg atempo."""
    import subprocess
    yoz("kesh/_m.wav", m, sr)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "kesh/_m.wav", "-af", f"atempo={max(0.5, len(m) / n):.4f}",
                        "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True)
    s = np.frombuffer(r.stdout, np.float32)
    return np.interp(np.linspace(0, len(s) - 1, n), np.arange(len(s)), s)


def main(kir, chiq):
    x, sr = oqi(kir)
    y = x.copy()
    xf = int(0.008 * sr)
    for (a, b), (ma, mb) in JOYLAR:
        i0, i1 = int(a * sr), int(b * sr)
        n = i1 - i0 + 2 * xf
        s = chozish(x[int(ma * sr):int(mb * sr)], n, sr)
        asl = x[i0 - xf:i1 + xf]
        s *= np.sqrt((asl ** 2).mean()) / (np.sqrt((s ** 2).mean()) + 1e-9)
        w_ = np.ones(n)
        w_[:xf] = np.linspace(0, 1, xf); w_[-xf:] = np.linspace(1, 0, xf)
        y[i0 - xf:i1 + xf] = asl * (1 - w_) + s * w_
    yoz(chiq, y, sr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
