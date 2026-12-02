#!/usr/bin/env python3
"""Tạo đoạn thử ngắn cho các giọng nam miền Bắc của VieNeu-TTS v3 Turbo (Apache-2.0)."""
import re, subprocess, sys, pathlib, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pronunciation import PRONUNCIATION
from vieneu import Vieneu

TEXT = ("Der Kaiser tưng bừng tổ chức chương trình tặng quà tri ân, ai mua cũng có quà, ai may mắn trúng lớn! "
        "Đây là gian hàng Der Kaiser của Công ty Cổ phần Bell Mega. "
        "Hotline của chúng tôi là không ba chín tám, tám tám tám, một chín bảy chín.")
for pat, rep in PRONUNCIATION: TEXT = re.sub(pat, rep, TEXT)

out = pathlib.Path("output/samples"); out.mkdir(parents=True, exist_ok=True)
tts = Vieneu(mode="v3turbo")
roster = tts.list_preset_voices()
print("VOICES:", roster)
# chỉ lấy giọng NAM miền BẮC có thật trong danh sách của bản đã cài
VOICES = [name for label, name in roster if "— Nam · Bắc" in label]
print("NAM BAC:", VOICES)
def slug(n): return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFD", n.replace("Đ","D").replace("đ","d")).encode("ascii","ignore").decode().lower()).strip("_")
for v in VOICES:
    try:
        audio = tts.infer(TEXT, voice=v)
        wav = out / f"{slug(v)}.wav"; tts.save(audio, str(wav))
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(wav),"-ar","44100","-ac","1","-af","loudnorm=I=-16:TP=-1.5","-b:a","192k",str(wav.with_suffix(".mp3"))],check=True)
        wav.unlink(); print("OK", v)
    except Exception as e:
        print("LOI", v, repr(e))
