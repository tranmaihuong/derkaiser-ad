"""Đọc script.txt: tách gợi ý trong ngoặc. Dùng chung cho mọi giọng."""
import re

CUE = re.compile(r"\(([^)]*)(?:\)|$)")   # gợi ý trong ngoặc; chịu được ngoặc thiếu đóng

def segments(line):
    """Tách một dòng thành các đoạn (chữ, gợi ý). Gợi ý áp cho chữ đứng ngay trước nó."""
    segs, pos = [], 0
    for m in CUE.finditer(line):
        segs.append((line[pos:m.start()], m.group(1))); pos = m.end()
    segs.append((line[pos:], ""))
    return [(t.strip(" ,."), h) if i else (t.strip(), h) for i, (t, h) in enumerate(segs) if t.strip(" ,.")]

