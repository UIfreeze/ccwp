"""Animated premium Christmas card. usage: card_anim.py <name> <out.mp4> [seconds]"""
import sys, os, math, random, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card3 as C
from PIL import Image, ImageDraw, ImageFilter

NAME = sys.argv[1]; OUT = sys.argv[2]; DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
FPS = 30; W1, H1 = 1080, 1350; S = C.S; W, H, CX = C.W, C.H, C.CX
f = C.f

def blank(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def to_layer(im):
    """2x RGBA -> 1x premultiplied float crop with bbox"""
    im = im.resize((W1, H1), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    bb = Image.fromarray((a[..., 3] * 255).astype(np.uint8)).getbbox()
    if not bb: return None
    x0, y0, x1, y1 = bb; pad = 4
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(W1, x1 + pad), min(H1, y1 + pad)
    c = a[y0:y1, x0:x1].copy(); c[..., :3] *= c[..., 3:4]
    return dict(px=c, x=x0, y=y0)

# ---------------- build static layers ----------------
rnd = random.Random(9)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
c0 = np.array([7, 10, 24], np.float32); c1 = np.array([14, 18, 40], np.float32)
r = np.sqrt(((xx - CX) / W) ** 2 + ((yy - H * 0.32) / H) ** 2)
bg = c1 + (c0 - c1) * np.clip(r * 1.9, 0, 1)[..., None]
bg += np.exp(-(((xx - CX) / (W * 0.35)) ** 2 + ((yy - H * 0.30) / (H * 0.22)) ** 2))[..., None] * np.array([90, 30, 60], np.float32) * 0.35
BG = cv2.resize(np.clip(bg, 0, 255).astype(np.float32), (W1, H1), interpolation=cv2.INTER_AREA) / 255.0
del yy, xx, r, bg

m1, m2 = 34 * S, 44 * S
fr = blank(); df = ImageDraw.Draw(fr)
df.rectangle([m1, m1, W - m1, H - m1], outline=(214, 172, 86, 210), width=2 * S)
df.rectangle([m2, m2, W - m2, H - m2], outline=(214, 172, 86, 90), width=1 * S)
for (cx_, cy_) in [(m2, m2), (W - m2, m2), (m2, H - m2), (W - m2, H - m2)]:
    q = 9 * S; df.polygon([(cx_, cy_ - q), (cx_ + q, cy_), (cx_, cy_ + q), (cx_ - q, cy_)], fill=(232, 200, 120, 255))
FRAME = to_layer(fr)

# bauble group (thread, loop, glow, sphere, band, cap, monogram)
by, br = 455 * S, 178 * S
g = blank(); dt = ImageDraw.Draw(g)
dt.line([(CX, 128 * S), (CX, by - br - 62 * S)], fill=(214, 172, 86, 230), width=2 * S)
dt.ellipse([CX - 16 * S, by - br - 62 * S, CX + 16 * S, by - br - 28 * S], outline=(232, 200, 120, 255), width=3 * S)
gl = blank(); ImageDraw.Draw(gl).ellipse([CX - br * 1.25, by - br * 1.25, CX + br * 1.25, by + br * 1.25], fill=C.PINK + (110,))
GLOW = to_layer(gl.filter(ImageFilter.GaussianBlur(60 * S)))
ys, xs = np.mgrid[-br:br, -br:br].astype(np.float32)
rr = np.sqrt(xs ** 2 + ys ** 2) / br; inside = rr <= 1
nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1)); lx, ly, lz = -0.45, -0.55, 0.70
diff = np.clip((xs / br) * lx + (ys / br) * ly + nz * lz, 0, 1)
col = np.array([70, 8, 34], np.float32) + (np.array([226, 64, 118], np.float32) - np.array([70, 8, 34], np.float32)) * (diff[..., None] ** 1.2)
col += (diff ** 40)[..., None] * 255
col += (np.clip((rr - 0.86) / 0.14, 0, 1) * inside)[..., None] * np.array([120, 60, 80], np.float32) * 0.6
alpha = np.clip((1 - rr) * br / 1.5, 0, 1) * 255
sph = Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha]).astype(np.uint8), "RGBA")
g.alpha_composite(sph, (int(CX - br), int(by - br)))
band = blank(); dbn = ImageDraw.Draw(band)
for off, wdt, a in [(0, 3, 230), (14, 1, 150), (-14, 1, 150)]:
    dbn.arc([CX - br, by - 40 * S + off * S, CX + br, by + 40 * S + off * S], 10, 170, fill=(232, 200, 120, a), width=wdt * S)
g = Image.alpha_composite(g, band)
cw, ch = 46 * S, 34 * S
capg = C.gold_fill((cw, ch), 0, ch); capm = Image.new("L", (cw, ch), 0); ImageDraw.Draw(capm).rounded_rectangle([0, 0, cw, ch], radius=5 * S, fill=255)
capg.putalpha(capm); g.alpha_composite(capg, (CX - cw // 2, by - br - 26 * S))
d = ImageDraw.Draw(g)
for i in range(5): d.line([(CX - cw // 2 + (6 + i * 9) * S, by - br - 24 * S), (CX - cw // 2 + (6 + i * 9) * S, by - br + 6 * S)], fill=(150, 110, 40, 200), width=S)
mark = Image.open(C.MARK).convert("RGBA")
mh = int(br * 0.88); mw = int(mh * mark.width / mark.height); mark = mark.resize((mw, mh), Image.LANCZOS)
mm = mark.split()[3]; mg = C.gold_fill((mw, mh), 0, mh); mg.putalpha(mm)
shm = Image.new("RGBA", (mw, mh), (40, 0, 15, 0)); shm.putalpha(mm.filter(ImageFilter.GaussianBlur(4 * S)).point(lambda v: int(v * 0.8)))
g.alpha_composite(shm, (CX - mw // 2 + 3 * S, by - mh // 2 + 4 * S)); g.alpha_composite(mg, (CX - mw // 2, by - mh // 2))
BAUBLE = to_layer(g)
# sphere-only mask (1x) for the light sweep across the glass
sm = blank(); ImageDraw.Draw(sm).ellipse([CX - br + 3 * S, by - br + 3 * S, CX + br - 3 * S, by + br - 3 * S], fill=(255, 255, 255, 255))
SPHM = to_layer(sm)
PIVOT = (CX / S, 128.0)

# sparkles (each its own sprite)
def sparkle_pts(c, R):
    r_ = R * 0.18; return [(c[0] + (R if i % 2 == 0 else r_) * math.sin(i * math.pi / 4), c[1] - (R if i % 2 == 0 else r_) * math.cos(i * math.pi / 4)) for i in range(8)]
SPARKS = []
for k, (sx, sy, R) in enumerate([(-255, 330, 22), (250, 380, 30), (205, 620, 16), (-215, 600, 14), (-150, 225, 10), (170, 230, 12), (-330, 470, 9), (330, 540, 10)]):
    sz = int(R * 2.2 * S); im = Image.new("RGBA", (2 * sz, 2 * sz), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.polygon(sparkle_pts((sz, sz), R * S), fill=(246, 224, 168, 255))
    im = Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(6 * S)), im).resize((sz, sz), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255; a[..., :3] *= a[..., 3:4]
    SPARKS.append(dict(px=a, cx=CX / S + sx, cy=sy, ph=k * 1.7, sp=1.3 + 0.37 * k % 1.1, t0=1.7 + 0.12 * k))

# text layers
def text_layer(fn):
    im = blank(); im = fn(im) or im; return to_layer(im)
L = {}
L["kicker"] = text_layer(lambda im: C.gold_text(im, (CX, 88 * S), "SEASON'S GREETINGS  ·  2026", f(C.MD, 19), "mt", glow=False, tracking=6))
L["title"] = text_layer(lambda im: C.gold_text(im, (CX, 690 * S), "Merry Christmas", f(C.SER, 128), "mm"))
def _t(xy, s, font, fill, anchor="mm"):
    def fn(im): ImageDraw.Draw(im).text(xy, s, font=font, fill=fill, anchor=anchor); return im
    return fn
L["dear"] = text_layer(_t((CX, 790 * S), f"Dear {NAME},", f(C.SER_I, 50), C.BLUSH))
body = ["Across every time zone we worked in this year,", "thank you for trusting us with your ideas.",
        "Here's to the products we'll build, the problems", "we'll solve and the partnership we'll grow in 2027."]
for i, line in enumerate(body): L[f"b{i}"] = text_layer(_t((CX, (846 + 40 * i) * S), line, f(C.MD, 25), C.IVORY, "mt"))
L["langs"] = text_layer(lambda im: C.gold_text(im, (CX, 1030 * S), "JOYEUX NOËL  ·  FROHE WEIHNACHTEN  ·  FELIZ NAVIDAD  ·  BUON NATALE  ·  GOD JUL", f(C.MD, 14), "mt", glow=False, tracking=2))
def rule(im):
    d = ImageDraw.Draw(im); ry = 1086 * S
    d.line([(CX - 230 * S, ry), (CX - 16 * S, ry)], fill=(214, 172, 86, 200), width=S)
    d.line([(CX + 16 * S, ry), (CX + 230 * S, ry)], fill=(214, 172, 86, 200), width=S); return im
L["rule"] = text_layer(rule)
def dia(im):
    q = 7 * S; ry = 1086 * S; ImageDraw.Draw(im).polygon([(CX, ry - q), (CX + q, ry), (CX, ry + q), (CX - q, ry)], fill=(232, 200, 120)); return im
L["dia"] = text_layer(dia)
L["grat"] = text_layer(_t((CX, 1124 * S), "With gratitude,", f(C.SER_I, 30), C.SOFT))
logo = Image.open(C.LOGO).convert("RGBA"); lw = 330 * S; lg = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
la = np.asarray(lg).astype(int); red = (la[..., 3] > 0) & (la[..., 0] > 150) & (la[..., 1] < 140) & (np.arange(lg.width)[None, :] < lg.width * 0.17)
lr = lg.copy(); lr.putalpha(Image.fromarray(np.where(red, la[..., 3], 0).astype(np.uint8)))
lo = lg.copy(); lo.putalpha(Image.fromarray(np.where(red, 0, la[..., 3]).astype(np.uint8)))
def place(src, blur=0):
    im = blank(); im.paste(src, (CX - lw // 2, 1158 * S), src)
    return im.filter(ImageFilter.GaussianBlur(blur * S)) if blur else im
L["logo"] = to_layer(Image.alpha_composite(place(lo, 10), place(lo)))
L["logo_red"] = to_layer(place(lr)); L["logo_redglow"] = to_layer(place(lr, 9))
L["tag"] = text_layer(_t((CX, 1262 * S), "You bring the problem. We've got the rest.", f(C.SER_I, 24), (214, 186, 130)))
print("layers ready", flush=True)

# ---------------- animation helpers ----------------
def clamp(x): return max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_back(x, s=1.4): x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1

def over(dst, lay, a=1.0, dx=0.0, dy=0.0, M=None, mask=None):
    if lay is None or a <= 0.001: return
    px = lay["px"]; h, w = px.shape[:2]
    if M is None and abs(dx) < 1e-3 and abs(dy) < 1e-3:
        x0, y0 = lay["x"], lay["y"]; src = px
    else:
        if M is None: M = np.float32([[1, 0, lay["x"] + dx], [0, 1, lay["y"] + dy]])
        src = cv2.warpAffine(px, M, (W1, H1), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        x0 = y0 = 0
    hh, ww = src.shape[:2]
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W1, x0 + ww), min(H1, y0 + hh)
    if xa >= xb or ya >= yb: return
    s = src[ya - y0:yb - y0, xa - x0:xb - x0] * a
    if mask is not None: s = s * mask[ya:yb, xa:xb, None]
    dst[ya:yb, xa:xb] = s[..., :3] + dst[ya:yb, xa:xb] * (1 - s[..., 3:4])

def add(dst, lay, a, dx=0, dy=0):
    if lay is None or a <= 0.001: return
    px = lay["px"]; h, w = px.shape[:2]; x0, y0 = int(lay["x"] + dx), int(lay["y"] + dy)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W1, x0 + w), min(H1, y0 + h)
    if xa < xb and ya < yb: dst[ya:yb, xa:xb] += px[ya - y0:yb - y0, xa - x0:xb - x0, :3] * a

def neon(t, t0):
    if t < t0: return 0.0
    u = t - t0
    seq = [(0.00, 0.9), (0.06, 0.0), (0.12, 0.7), (0.16, 0.0), (0.30, 1.0), (0.36, 0.25), (0.42, 1.0)]
    v = 0.0
    for (ts, val) in seq:
        if u >= ts: v = val
    if u > 0.42:
        k = int(t * 30)
        if (k * 7919) % 97 in (3, 4) and int(t * 10) % 23 == 5: v = 0.35
    return v

# particles: drifting gold dust + soft snow
prng = np.random.default_rng(4)
NP = 260
P = dict(x=prng.uniform(0, W1, NP), y=prng.uniform(0, H1, NP), r=prng.choice([0.6, 0.8, 1.0, 1.3, 1.8], NP),
         vy=prng.uniform(-8, -3, NP), ph=prng.uniform(0, 6.28, NP), tw=prng.uniform(0.6, 2.2, NP), a=prng.uniform(0.25, 0.8, NP))
NS = 110
SN = dict(x=prng.uniform(0, W1, NS), y=prng.uniform(0, H1, NS), r=prng.uniform(1.0, 3.2, NS),
          vy=prng.uniform(18, 46, NS), ph=prng.uniform(0, 6.28, NS), a=prng.uniform(0.25, 0.7, NS))

uu = (np.arange(W1)[None, :] + 0.45 * np.arange(H1)[:, None]).astype(np.float32)
xs1 = np.arange(W1, dtype=np.float32)[None, :].repeat(H1, 0)

# ---------------- timeline ----------------
T_BAUBLE = 0.35; T_KICK = 0.5; T_TITLE = 1.75; T_DEAR = 2.65; T_BODY = 3.05; T_LANG = 4.75
T_RULE = 5.25; T_GRAT = 5.6; T_LOGO = 5.95; T_TAG = 6.6

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W1}x{H1}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUT + ".silent.mp4"], stdin=subprocess.PIPE)
NF = int(DUR * FPS)
for n in range(NF):
    t = n / FPS
    fr = BG * min(1.0, 0.35 + t / 0.6)
    fr = fr.copy()
    # dust
    lay = np.zeros((H1, W1), np.float32)
    px_ = (P["x"] + 6 * np.sin(t * 0.6 + P["ph"])) % W1; py_ = (P["y"] + P["vy"] * t) % H1
    al = P["a"] * (0.55 + 0.45 * np.sin(t * P["tw"] * 2 + P["ph"])) * clamp(t / 0.8)
    for x, y, rr_, a in zip(px_, py_, P["r"], al): cv2.circle(lay, (int(x * 4), int(y * 4)), int(rr_ * 4), float(a), -1, cv2.LINE_AA, 2)
    fr += lay[..., None] * np.array([0.93, 0.81, 0.55], np.float32)
    # frame
    over(fr, FRAME, ease((t - 0.1) / 0.8))
    # bauble: drop in, then damped swing that settles into a gentle sway
    u = t - T_BAUBLE
    if u > 0:
        drop = (1 - ease_back(u / 1.1, 1.2)) * -620
        ang = 7.0 * math.exp(-1.1 * max(0, u - 0.9)) * math.sin(2.6 * max(0, u - 0.9)) + 1.3 * math.sin(1.25 * t)
        M = cv2.getRotationMatrix2D(PIVOT, ang, 1.0); M[1, 2] += drop
        M2 = M.copy(); M2[:, 2] += M[:, :2] @ np.float32([GLOW["x"], GLOW["y"]]); MG = M2
        Mb = M.copy(); Mb[:, 2] += M[:, :2] @ np.float32([BAUBLE["x"], BAUBLE["y"]])
        over(fr, GLOW, clamp(u / 1.0) * (0.85 + 0.15 * math.sin(t * 1.9)), M=MG)
        over(fr, BAUBLE, 1.0, M=Mb)
        # light sweep across the glass every few seconds
        for ts in (2.2, 7.0):
            v = (t - ts) / 1.3
            if 0 < v < 1:
                Ms = M.copy(); Ms[:, 2] += M[:, :2] @ np.float32([SPHM["x"], SPHM["y"]])
                sm_ = cv2.warpAffine(SPHM["px"][..., 3], Ms, (W1, H1))
                c = (PIVOT[0] - 240) + v * 480 + 0.45 * (455 - drop)
                band_ = np.exp(-((uu - c) / 30) ** 2) * sm_ * 0.42
                fr += band_[..., None]
    # sparkles twinkle after the bauble lands
    for spk in SPARKS:
        a = clamp((t - spk["t0"]) / 0.4)
        if a <= 0: continue
        tw = 0.55 + 0.45 * math.sin(t * spk["sp"] * 2.2 + spk["ph"]); sc = 0.55 + 0.6 * tw * a
        h, w = spk["px"].shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), 20 * math.sin(t * 0.7 + spk["ph"]), sc); M[0, 2] += spk["cx"] - w / 2; M[1, 2] += spk["cy"] - h / 2
        over(fr, dict(px=spk["px"], x=0, y=0), a * (0.5 + 0.5 * tw), M=M)
    # text reveals
    over(fr, L["kicker"], ease((t - T_KICK) / 0.8), dy=8 * (1 - ease((t - T_KICK) / 0.8)))
    v = ease((t - T_TITLE) / 1.0)
    if v > 0:
        sc = 1.06 - 0.06 * v; lt = L["title"]; h, w = lt["px"].shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, sc); M[0, 2] += lt["x"]; M[1, 2] += lt["y"] + 14 * (1 - v)
        over(fr, lt, v, M=M)
        for ts in (2.9, 8.2):
            q = (t - ts) / 1.1
            if 0 < q < 1:
                c = lt["x"] - 120 + q * (w + 600) + 0.45 * (lt["y"] + h / 2)
                a_ = np.zeros((H1, W1), np.float32); a_[lt["y"]:lt["y"] + h, lt["x"]:lt["x"] + w] = lt["px"][..., 3]
                fr += (np.exp(-((uu - c) / 26) ** 2) * a_ * 0.55)[..., None] * np.array([1.0, 0.95, 0.82], np.float32)
    v = ease((t - T_DEAR) / 0.8); over(fr, L["dear"], v, dy=12 * (1 - v))
    for i in range(4):
        v = ease((t - T_BODY - 0.28 * i) / 0.75); over(fr, L[f"b{i}"], v, dy=14 * (1 - v))
    v = clamp((t - T_LANG) / 1.2)
    if v > 0:
        lt = L["langs"]; edge = lt["x"] + v * (lt["px"].shape[1] + 40)
        over(fr, lt, 1.0, mask=np.clip((edge - xs1) / 40, 0, 1))
    v = ease((t - T_RULE) / 0.8)
    if v > 0:
        over(fr, L["rule"], 1.0, mask=np.clip((v * 235 - np.abs(xs1 - CX / S)) / 6, 0, 1))
        over(fr, L["dia"], ease((t - T_RULE) / 0.4))
    v = ease((t - T_GRAT) / 0.8); over(fr, L["grat"], v, dy=10 * (1 - v))
    v = ease((t - T_LOGO) / 0.7); over(fr, L["logo"], v, dy=10 * (1 - v))
    nv = neon(t, T_LOGO + 0.35)
    over(fr, L["logo_red"], nv * v, dy=10 * (1 - v)); add(fr, L["logo_redglow"], 0.9 * nv * v, dy=10 * (1 - v))
    v = ease((t - T_TAG) / 0.9); over(fr, L["tag"], v, dy=10 * (1 - v))
    # snow on top
    lay = np.zeros((H1, W1), np.float32)
    sx = (SN["x"] + 14 * np.sin(t * 0.8 + SN["ph"])) % W1; sy = (SN["y"] + SN["vy"] * t) % H1
    for x, y, rr_, a in zip(sx, sy, SN["r"], SN["a"]): cv2.circle(lay, (int(x * 4), int(y * 4)), int(rr_ * 4), float(a), -1, cv2.LINE_AA, 2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.9)
    fr = fr * (1 - lay[..., None] * 0.9) + lay[..., None] * np.array([0.96, 0.95, 1.0], np.float32) * 0.9
    # fade out at the end for a clean loop
    fo = clamp((DUR - t) / 0.6); fr *= fo
    ff.stdin.write((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    if n % 60 == 0: print("frame", n, "/", NF, flush=True)
ff.stdin.close(); ff.wait()

# ---------------- audio ----------------
SR = 48000; SC = "/tmp/claude-0/s/015448683647/scratchpad/"
MUS = "/mnt/user-data/uploads/888a13b3-8b0a-4d50-8bfd-30a42b06a883/4-S8D2ULP2-JUtjjAi2T5w.mp4"
def load(p, norm=True):
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
    return a / (np.abs(a).max() + 1e-9) if norm else a
N = int(DUR * SR); out = np.zeros((N, 2), np.float32)
m = load(MUS, norm=False)[:N]; out[:len(m)] += m * 0.8
fi = int(0.5 * SR); out[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(1.4 * SR); out[N - fo:] *= np.linspace(1, 0, fo)[:, None]
def put(p, t, gain):
    s = load(SC + p); i = int(t * SR); e = min(N, i + len(s)); out[i:e] += s[:e - i] * gain
put("sfx_dl2/whoosh-magic-sparkle.mp3", T_BAUBLE + 0.05, 0.30)
put("sfx_dl/ui-glass-chime.mp3", T_BAUBLE + 0.95, 0.35)
put("sfx_dl2/ding-bell-swoop.mp3", T_TITLE + 0.1, 0.32)
put("sfx_dl/whoosh-airy-tail.m4a", T_LANG, 0.16)
put("sfx_dl/ui-glass-chime.mp3", T_LOGO + 0.35, 0.28)
out.astype(np.float32).tofile(OUT + ".f32")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".silent.mp4", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", OUT + ".f32",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", OUT], check=True)
os.remove(OUT + ".silent.mp4"); os.remove(OUT + ".f32")
print("done", OUT)
