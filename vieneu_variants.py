#!/usr/bin/env python3
"""So sánh độ biểu cảm: cùng một đoạn vui, nhiều giọng và nhiều mức temperature (VieNeu-TTS v3 Turbo)."""
import re, subprocess, sys, pathlib, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pronunciation import PRONUNCIATION
from vieneu import Vieneu

VARIANTS = [("Quốc Tuấn", 1.0), ("Quốc Tuấn", 1.2),
            ("Thanh Bình", 0.8), ("Thanh Bình", 1.0),
            ("Thiện Minh", 0.8), ("Thiện Minh", 1.0),
            ("Thiền Tâm Đức", 0.8)]
TEXT = ("Der Kaiser tưng bừng tổ chức chương trình tặng quà tri ân, ai mua cũng có quà, ai may mắn trúng lớn! "
        "Ai trúng giải, nhận quà ngay! "
        "Ghé Bell Đức, đắm mình trong mưa quà tặng! Ghé Bell Đức, trúng thưởng liên tay! Ghé Bell Đức, rinh ngay quà về nhà!")
for pat, rep in PRONUNCIATION: TEXT = re.sub(pat, rep, TEXT)
def slug(n): return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFD", n.replace("Đ","D").replace("đ","d")).encode("ascii","ignore").decode().lower()).strip("_")
out = pathlib.Path("output/variants"); out.mkdir(parents=True, exist_ok=True)
tts = Vieneu(mode="v3turbo")
names = [n for _, n in tts.list_preset_voices()]
for v, t in VARIANTS:
    try:
        assert v in names, f"khong co giong {v}"
        audio = tts.infer(TEXT, voice=v, temperature=t)
        wav = out / f"{slug(v)}_t{str(t).replace('.','')}.wav"; tts.save(audio, str(wav))
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(wav),"-ar","44100","-ac","1","-af","loudnorm=I=-16:TP=-1.5","-b:a","192k",str(wav.with_suffix(".mp3"))],check=True)
        wav.unlink(); print("OK", v, t)
    except Exception as e:
        print("LOI", v, t, repr(e))
