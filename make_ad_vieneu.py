#!/usr/bin/env python3
"""Tạo audio quảng cáo Der Kaiser bằng VieNeu-TTS v3 Turbo (Apache-2.0), MỘT giọng cho cả bài.
Cài: pip install vieneu   (cần ffmpeg)
Chạy: python make_ad_vieneu.py              -> output/ad_derkaiser_quoctuan.mp3
      python make_ad_vieneu.py --dry-run    -> thử ghép bằng tiếng bíp, không cần mô hình
Nhạc nền (tuỳ chọn): đặt bg_music.mp3 cùng thư mục.
"""
import re, subprocess, sys, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pronunciation import PRONUNCIATION
from scriptparse import segments

VOICE = "Quốc Tuấn"   # giọng nam miền Bắc (nhãn của danh sách giọng trong mô hình)
SPEED = 1.0           # tăng tốc cả bài bằng ffmpeg; 1.0 = tốc độ gốc của giọng
HOTLINE_KEYS = ("từng nhóm số", "đọc chậm", "rõ số")   # đoạn đọc số
HOTLINE_SLOWER = 0.9  # hotline chậm hơn 10%
GAP_S = 0.45          # nghỉ giữa các đoạn (giây, trước khi tăng tốc)
HERE = pathlib.Path(__file__).parent
DRY = "--dry-run" in sys.argv

def say(text):
    for pat, rep in PRONUNCIATION: text = re.sub(pat, rep, text)
    return text

def run(*cmd): subprocess.run(cmd, check=True)

def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    tts = None
    if not DRY:
        from vieneu import Vieneu
        tts = Vieneu(mode="v3turbo")
        names = [n for _, n in tts.list_preset_voices()]
        assert VOICE in names, f"Không có giọng {VOICE}. Có: {names}"
    lines = [l.strip() for l in (HERE/"script.txt").read_text(encoding="utf-8").splitlines()]
    parts, n = [], 0
    gap = tmp/"gap.wav"
    run("ffmpeg","-y","-loglevel","error","-f","lavfi","-i","anullsrc=r=44100:cl=mono","-t",f"{GAP_S/SPEED:.3f}",str(gap))
    for l in lines:
        if not l or l.startswith("##"): continue
        for text, hint in segments(l):
            raw = tmp/f"{n:03d}_raw.wav"
            if DRY:
                run("ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"sine=frequency=220:duration={max(1,len(text)/14):.1f}",str(raw))
            else:
                tts.save(tts.infer(say(text), voice=VOICE), str(raw))
            tempo = SPEED * (HOTLINE_SLOWER if any(k in hint for k in HOTLINE_KEYS) else 1.0)
            seg = tmp/f"{n:03d}.wav"
            run("ffmpeg","-y","-loglevel","error","-i",str(raw),"-af",f"atempo={tempo:.4f}","-ar","44100","-ac","1",str(seg))
            parts += [seg, gap]; n += 1
    lst = tmp/"list.txt"; lst.write_text("".join(f"file '{x}'\n" for x in parts))
    voice = tmp/"voice.wav"
    run("ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-ar","44100","-ac","1",str(voice))
    out = HERE/"output"; out.mkdir(exist_ok=True); mp3 = out/"ad_derkaiser_quoctuan.mp3"
    bg = HERE/"bg_music.mp3"
    if bg.exists():
        run("ffmpeg","-y","-loglevel","error","-i",str(voice),"-stream_loop","-1","-i",str(bg),"-filter_complex",
            "[1:a]volume=0.16[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5",
            "-ar","44100","-ac","1","-b:a","192k",str(mp3))
    else:
        run("ffmpeg","-y","-loglevel","error","-i",str(voice),"-af","loudnorm=I=-16:TP=-1.5","-ar","44100","-ac","1","-b:a","192k",str(mp3))
    d = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(mp3)],capture_output=True,text=True).stdout.strip()
    print(f"Xong: {mp3} ({float(d):.0f} giây, {n} đoạn)")

main()
