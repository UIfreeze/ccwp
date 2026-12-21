# Build an ASS subtitle file: topic title + word-highlighted captions.
# usage: captions.py <words.tsv> <title_line1> <title_line2> <out.ass> [end_time]
# words.tsv: start<TAB>end<TAB>word   (a line with just "#" forces a caption break)
import sys

words_path, t1, t2, out = sys.argv[1:5]
end_time = float(sys.argv[5]) if len(sys.argv) > 5 else None

def ts(t):
    t = max(t, 0); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

rows, breaks = [], set()
for line in open(words_path, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line: continue
    if line.strip() == "#": breaks.add(len(rows)); continue
    s, e, w = line.split("\t")
    rows.append((float(s), float(e), w.strip()))

# chunk into 2-4 word captions, breaking on punctuation, pauses and forced breaks
chunks, cur = [], []
for i, (s, e, w) in enumerate(rows):
    if cur and (i in breaks or s - cur[-1][1] > 0.45 or len(cur) >= 4
                or sum(len(x[2]) for x in cur) + len(w) > 20):
        chunks.append(cur); cur = []
    cur.append((s, e, w))
    if w.endswith(("।", "?", "!", ",", ".")):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

GOLD = "&H0038C8FF&"   # BGR -> warm gold
WHITE = "&H00FFFFFF&"
hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Mukta ExtraBold,108,&H00FFFFFF,&H00FFFFFF,&H00101010,&H8C000000,0,0,0,0,100,100,0,0,1,8,5,2,60,60,540,1
Style: Title,Mukta Bold,66,&H00FFFFFF,&H00FFFFFF,&H70100818,&H00000000,0,0,0,0,100,100,0,0,3,14,0,8,60,60,105,1
Style: Title2,Mukta ExtraBold,110,&H0038D0FF,&H0038D0FF,&H00081020,&H78000000,0,0,0,0,100,100,0,0,1,8,4,8,50,50,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
total = end_time if end_time else rows[-1][1] + 1
ev.append(f"Dialogue: 2,{ts(0)},{ts(total)},Title,,0,0,0,,{{\\fad(300,0)}}{t1}")
ev.append(f"Dialogue: 2,{ts(0)},{ts(total)},Title2,,0,0,0,,{{\\fad(300,0)}}{t2}")

for ci, ch in enumerate(chunks):
    c_end_hold = ch[-1][1] + 0.25
    nxt = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else c_end_hold
    c_end = min(c_end_hold, nxt)
    for wi, (s, e, w) in enumerate(ch):
        st = s if wi else ch[0][0]
        en = ch[wi + 1][0] if wi + 1 < len(ch) else c_end
        if en <= st: continue
        parts = []
        for k, (_, _, ww) in enumerate(ch):
            parts.append(f"{{\\c{GOLD}}}{ww}{{\\c{WHITE}}}" if k == wi else ww)
        pop = "{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
        ev.append(f"Dialogue: 1,{ts(st)},{ts(en)},Cap,,0,0,0,,{pop}{' '.join(parts)}")

open(out, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")
print("chunks", len(chunks), "events", len(ev))
