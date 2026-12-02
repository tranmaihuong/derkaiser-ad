#!/usr/bin/env python3
"""Tạo audio quảng cáo phát loa Der Kaiser từ script.txt.
Cài: pip install edge-tts   (cần ffmpeg trong PATH, và có mạng)
Chạy: python make_ad.py            -> ad_derkaiser.mp3
      python make_ad.py --dry-run  -> thử ghép âm thanh bằng tiếng bíp, không cần mạng
Nhạc nền (tuỳ chọn): đặt file bg_music.mp3 cùng thư mục, tự trộn nhỏ tiếng.
"""
import asyncio, re, subprocess, sys, tempfile, pathlib

VOICE = "vi-VN-NamMinhNeural"   # giọng nam; đổi thành vi-VN-HoaiMyNeural nếu muốn giọng nữ
BASE_RATE = 0     # % tốc độ nền; số âm = chậm hơn
BASE_PITCH = 6    # Hz cao độ nền; càng cao càng tươi
GAP_MS = 450      # nghỉ giữa các đoạn
SPEED = 1.25      # tăng tốc cả bài (giữ nguyên cao độ giọng)
# Cách đọc riêng (chữ trong script -> chữ để máy đọc)
PRONUNCIATION = [
    (r"Der\s?Kaiser|DerKaiser", "đờ cai xơ"),
    (r"BT13-21", "bê tê mười ba, hai mươi mốt"),
    (r"Bell Mega", "Beo Mê ga"),
    (r"Bell", "Beo"),
]
# Gợi ý trong ngoặc của script -> chỉnh tốc độ (%) và cao độ (Hz)
STYLE = [
    ("chậm", -12, 0), ("từng nhóm số", -18, 0), ("kể chuyện", -10, 0),
    ("cao giọng", 0, +8), ("tươi", +6, +8), ("vui", +6, +8), ("hào hứng", +10, +10), ("thúc giục", +10, +8),
    ("dồn dập", +10, +8), ("tự hào", +2, +6), ("nhấn", -4, +3), ("chân thành", -4, 0),
    ("chân tình", -4, 0), ("chắc chắn", -2, 0), ("thân thiện", 0, 0), ("gần gũi", 0, 0),
]
HERE = pathlib.Path(__file__).parent
DRY = "--dry-run" in sys.argv

MAX_RATE = 8       # chênh tốc độ tối đa giữa các đoạn (±%), trừ hotline
MAX_PITCH = 8      # chênh cao độ tối đa (Hz)
HOTLINE_KEYS = ("từng nhóm số", "đọc chậm")   # đoạn đọc số: chậm hơn cho rõ
HOTLINE_RATE = -10
CHORUS = (r"^Ghé Bell Đức,", 0, 8)          # cả 3 câu điệp khúc dùng chung một nhịp

def style_for(text, hint):
    if re.match(CHORUS[0], text): return CHORUS[1], CHORUS[2]
    if any(k in hint for k in HOTLINE_KEYS): return HOTLINE_RATE, 0
    hits = [(dr, dp) for k, dr, dp in STYLE if k in hint]
    if not hits: return 0, 0
    dr, dp = max(hits, key=lambda x: abs(x[0]) + abs(x[1]))   # chỉ lấy hiệu chỉnh mạnh nhất
    return 0, max(0, min(MAX_PITCH, dp))   # tốc độ đều: chỉ đổi cao độ, không đổi tốc độ

CUE = re.compile(r"\(([^)]*)(?:\)|$)")   # gợi ý trong ngoặc; chịu được ngoặc thiếu đóng

def segments(line):
    """Tách một dòng thành các đoạn (chữ, gợi ý). Gợi ý áp cho chữ đứng ngay trước nó."""
    segs, pos = [], 0
    for m in CUE.finditer(line):
        segs.append((line[pos:m.start()], m.group(1))); pos = m.end()
    segs.append((line[pos:], ""))
    return [(t.strip(" ,."), h) if i else (t.strip(), h) for i, (t, h) in enumerate(segs) if t.strip(" ,.")]

def say(text):
    for pat, rep in PRONUNCIATION: text = re.sub(pat, rep, text)
    return text

async def synth(text, rate, pitch, path):
    if DRY:
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",
            f"sine=frequency=220:duration={max(1,len(text)/14):.1f}",path],check=True); return
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate=f"{BASE_RATE+rate:+d}%", pitch=f"{BASE_PITCH+pitch:+d}Hz").save(path)

async def main():
    lines = [l.strip() for l in (HERE/"script.txt").read_text(encoding="utf-8").splitlines()]
    tmp = pathlib.Path(tempfile.mkdtemp()); parts = []
    sil = tmp/"sil.mp3"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i","anullsrc=r=24000:cl=mono",
        "-t",str(GAP_MS/1000),str(sil)],check=True)
    sil2 = tmp/"sil2.mp3"   # nghỉ ngắn giữa các đoạn cùng một câu
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i","anullsrc=r=24000:cl=mono",
        "-t","0.12",str(sil2)],check=True)
    n = 0
    for l in lines:
        if not l or l.startswith("##"): continue
        segs = segments(l)
        for i, (text, hint) in enumerate(segs):
            r, p = style_for(text, hint)
            f = tmp/f"{n:03d}.mp3"; await synth(say(text), r, p, str(f))
            parts += [f, sil if i == len(segs)-1 else sil2]; n += 1
    lst = tmp/"list.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in parts))
    voice = tmp/"voice.mp3"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),
        "-af",f"atempo={SPEED}","-ar","44100","-ac","1",str(voice)],check=True)
    out = HERE/"ad_derkaiser.mp3"
    bg = HERE/"bg_music.mp3"
    if bg.exists():
        cmd = ["ffmpeg","-y","-loglevel","error","-i",str(voice),"-stream_loop","-1","-i",str(bg),
          "-filter_complex","[1:a]volume=0.16[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5",
          "-ar","44100","-ac","1","-b:a","192k",str(out)]
    else:
        cmd = ["ffmpeg","-y","-loglevel","error","-i",str(voice),"-af","loudnorm=I=-16:TP=-1.5",
          "-ar","44100","-ac","1","-b:a","192k",str(out)]
    subprocess.run(cmd,check=True)
    d = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(out)],
        capture_output=True,text=True).stdout.strip()
    print(f"Xong: {out}  ({float(d):.0f} giây)")
asyncio.run(main())
