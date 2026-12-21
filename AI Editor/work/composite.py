# Background replacement + relighting + upscale to 1080x1920.
# usage: composite.py <src.mp4> <alpha.mkv> <out.mkv> <theme> [max_frames] [start_frame]
import sys, subprocess, json, numpy as np, cv2

src, alp, dst, theme = sys.argv[1:5]
limit = int(sys.argv[5]) if len(sys.argv) > 5 else 10**9
start = int(sys.argv[6]) if len(sys.argv) > 6 else 0
W0, H0 = 478, 850
W, H = 1080, 1920
SHIFT = 170  # move the speaker down to leave room for the topic title

THEMES = {
    # base top, base bottom, glow colour, rim colour (BGR, 0-1)
    "warm":  dict(top=(0.04, 0.09, 0.26), bot=(0.02, 0.025, 0.06), glow=(0.22, 0.60, 1.00), rim=(0.55, 0.82, 1.00), bokeh=(0.35, 0.78, 1.0)),
    "blue":  dict(top=(0.30, 0.16, 0.06), bot=(0.06, 0.03, 0.01), glow=(0.95, 0.60, 0.25), rim=(1.00, 0.85, 0.60), bokeh=(1.0, 0.70, 0.35)),
    "green": dict(top=(0.14, 0.20, 0.06), bot=(0.03, 0.05, 0.02), glow=(0.55, 0.90, 0.40), rim=(0.75, 1.00, 0.70), bokeh=(0.5, 0.95, 0.6)),
}
T = THEMES[theme]
rng = np.random.default_rng(7)

# ---------- background (static base + slowly drifting bokeh) ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
t = (yy / H)[..., None]
base = np.array(T["top"], np.float32) * (1 - t) + np.array(T["bot"], np.float32) * t
# soft spotlight behind the speaker's head/shoulders
d = np.sqrt(((xx - W * 0.5) / (W * 0.55)) ** 2 + ((yy - H * 0.30) / (H * 0.32)) ** 2)
glow = np.exp(-d ** 2 * 1.6)[..., None] * np.array(T["glow"], np.float32) * 0.55
base = base + glow
# vignette
v = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.70)) ** 2)
base *= np.clip(1.15 - 0.55 * v ** 2, 0.35, 1.0)[..., None]
# subtle vertical light streaks (studio panel feel)
for cx in (0.12, 0.88):
    s = np.exp(-((xx - W * cx) / (W * 0.035)) ** 2) * np.clip(1 - yy / H, 0, 1) ** 1.5
    base += s[..., None] * np.array(T["glow"], np.float32) * 0.10

BW, BH = W + 400, H + 200
bokeh = np.zeros((BH, BW, 3), np.float32)
for _ in range(22):
    r = int(rng.uniform(18, 70)); x = int(rng.uniform(0, BW)); y = int(rng.uniform(0, BH * 0.75))
    c = np.array(T["bokeh"], np.float32) * rng.uniform(0.04, 0.10)
    layer = np.zeros_like(bokeh); cv2.circle(layer, (x, y), r, tuple(float(k) for k in c), -1, cv2.LINE_AA)
    bokeh = np.maximum(bokeh, layer)
bokeh = cv2.GaussianBlur(bokeh, (0, 0), 9)
BOT = (1 - 0.55 * np.clip((yy / H - 0.72) / 0.28, 0, 1) ** 1.4)[..., None]
# fine grain so gradients don't band after encoding
grain = rng.normal(0, 0.006, (H, W, 1)).astype(np.float32)

def background(n):
    ox = int(200 + 160 * np.sin(n / 900.0)); oy = int(100 + 60 * np.cos(n / 1300.0))
    return base + bokeh[oy:oy + H, ox:ox + W] + grain

# ---------- lighting helpers ----------
def face_box(a):
    rows = np.where((a > 128).sum(1) > 12)[0]
    if not len(rows): return None
    top = rows[0]; band = a[top:top + int(H0 * 0.13)] > 128
    cols = np.where(band.any(0))[0]
    if not len(cols): return None
    cx = int(cols.mean())
    return top, cx

def auto_params(frames, alphas):
    """Per-clip exposure measured on the face, so skin lands at a natural level."""
    lum = []
    for f, a in zip(frames, alphas):
        fb = face_box((a * 255).astype(np.uint8))
        if fb is None: continue
        top, cx = fb
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        patch = g[top + int(H0 * 0.045): top + int(H0 * 0.12), max(cx - int(W0 * 0.07), 0): cx + int(W0 * 0.07)]
        if patch.size: lum.append(np.median(patch))
    med = float(np.median(lum)) if lum else 0.5
    gamma = np.clip(np.log(0.40) / np.log(max(med, 1e-3)), 0.85, 1.0)
    return dict(gamma=float(gamma), med=med)

clahe = cv2.createCLAHE(clipLimit=1.25, tileGridSize=(8, 8))

def relight(img, a, P, face):
    """Tone changes on luminance only (ratio-preserving), so skin keeps its colour."""
    Y = (0.114 * img[..., 0] + 0.587 * img[..., 1] + 0.299 * img[..., 2])[..., None] + 1e-4
    Yn = np.power(Y, P["gamma"])
    Yn = Yn + 0.40 * Yn * (1 - Yn) ** 3                       # lift shadows on the body
    fx, fy = face
    d2 = ((xx - fx) / (W * 0.40)) ** 2 + ((yy - fy) / (H * 0.28)) ** 2
    key = np.exp(-d2)[..., None]
    Yn = Yn * (0.92 + 0.20 * key)                               # soft key light on the face
    Yn = Yn / (1 + 0.25 * np.maximum(Yn - 0.85, 0) * 4)        # roll off highlights
    x = img * (Yn / Y)
    x = x * np.array([0.965, 1.0, 1.04], np.float32)            # warmer skin (BGR)
    # local contrast for detail (detail layer on luminance)
    Yx = (0.114 * x[..., 0] + 0.587 * x[..., 1] + 0.299 * x[..., 2])[..., None]
    det = Yx - cv2.GaussianBlur(Yx, (0, 0), 12)[..., None]
    x = x + 0.35 * det
    # gentle vibrance
    m = x.mean(2, keepdims=True)
    x = m + (x - m) * 1.12
    return np.clip(x, 0, 1)

def unsharp(img, amt=0.55, sig=1.4):
    return np.clip(img + amt * (img - cv2.GaussianBlur(img, (0, 0), sig)), 0, 1)

# ---------- IO ----------
def reader(path, fmt, w, h, ch):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", fmt, "-"], stdout=subprocess.PIPE)
    sz = w * h * ch
    def nxt():
        b = p.stdout.read(sz)
        return None if len(b) < sz else np.frombuffer(b, np.uint8).reshape(h, w, ch) if ch > 1 else np.frombuffer(b, np.uint8).reshape(h, w)
    return p, nxt

# exposure from a sample of frames
ps, rs = reader(src, "bgr24", W0, H0, 3); pa, ra = reader(alp, "gray", W0, H0, 1)
samp_f, samp_a = [], []
i = 0
while True:
    f, a = rs(), ra()
    if f is None or a is None: break
    if i % 60 == 0: samp_f.append(f.copy()); samp_a.append(a.astype(np.float32) / 255)
    i += 1
ps.kill(); pa.kill()
P = auto_params(samp_f, samp_a)
print("params", P, flush=True)

ps, rs = reader(src, "bgr24", W0, H0, 3); pa, ra = reader(alp, "gray", W0, H0, 1)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "149/6", "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", dst], stdin=subprocess.PIPE)
face = None
n = 0
for _ in range(start): rs(); ra()
while n < limit:
    f, a = rs(), ra()
    if f is None or a is None: break
    # denoise at native res (cheap), then upscale
    f = cv2.fastNlMeansDenoisingColored(f, None, 4, 4, 5, 15)
    fu = cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    fu = unsharp(fu)
    au = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
    au = np.clip((au - 0.15) / 0.80, 0, 1)
    au = cv2.GaussianBlur(au, (0, 0), 1.2)[..., None]
    fu = np.roll(fu, SHIFT, axis=0); au = np.roll(au, SHIFT, axis=0); au[:SHIFT] = 0

    # face position: top of the head + horizontal centroid of the head band
    rows = np.where((a > 128).sum(1) > 12)[0]
    if len(rows):
        top = rows[0]; band = a[top:top + int(H0 * 0.13)] > 128
        cols = np.where(band.any(0))[0]
        cx = cols.mean() if len(cols) else W0 / 2
        fc = np.array([cx * W / W0, (top + H0 * 0.075) * H / H0 + SHIFT])
        face = fc if face is None else face * 0.9 + fc * 0.1
    if face is None: face = np.array([W / 2, H * 0.25])

    core = (au[..., 0] > 0.97).astype(np.float32)[..., None]
    est = cv2.GaussianBlur(fu * core, (0, 0), 5) / (cv2.GaussianBlur(core, (0, 0), 5)[..., None] + 1e-4)
    wdec = np.clip((0.97 - au) / 0.6, 0, 1) * (cv2.GaussianBlur(core, (0, 0), 5)[..., None] > 0.03)
    fu = fu * (1 - wdec) + est * wdec
    fg = relight(fu, au, P, face)
    bg = background(start + n)
    # soft contact shadow behind the subject
    sh = cv2.GaussianBlur(au[..., 0], (0, 0), 28)[..., None]
    bg = bg * (1 - 0.55 * np.roll(sh, 18, axis=1))
    # rim light on the subject's edges, in the backdrop's colour
    edge = np.clip(au[..., 0] - cv2.GaussianBlur(au[..., 0], (0, 0), 7), 0, 1)[..., None]
    upper = np.clip(1.2 - yy / H, 0, 1)[..., None]
    fg = fg + edge * upper * np.array(T["rim"], np.float32) * 0.30
    # light wrap: bleed a little blurred background into the edges
    wrap = cv2.GaussianBlur(bg, (0, 0), 10)
    fg = fg * (1 - 0.6 * edge) + wrap * 0.6 * edge
    out = fg * au + bg * (1 - au)
    out = out * BOT
    enc.stdin.write((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    n += 1
    if n % 100 == 0: print(dst, n, flush=True)
enc.stdin.close(); enc.wait(); ps.kill(); pa.kill()
print("done", dst, n)
