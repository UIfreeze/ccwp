import sys, numpy as np, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os; D = os.path.dirname(os.path.abspath(__file__)) + "/assets/"
FD = D
XB = FD + "Poppins-ExtraBold.ttf"; MD = FD + "Poppins-Medium.ttf"
SERIF_I = FD + "InstrumentSerif-Italic.ttf"; MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
MONO_R = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
PINK = (232, 68, 124); WHITE = (255, 255, 255); SOFT = (196, 204, 222); GREEN = (86, 226, 140); GOLD = (255, 205, 96)
KW = (199, 146, 234); STR = (152, 214, 132); CMT = (104, 114, 140); FN = (110, 182, 255); PUN = (170, 178, 196)
S = 2; W, H = 1080 * S, 1350 * S; X = 84 * S

def f(p, s): return ImageFont.truetype(p, int(s * S))

def glow_layer(size, draw_fn, blur):
    g = Image.new("RGBA", size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(g)); return g.filter(ImageFilter.GaussianBlur(blur * S))

def card(name, project, out):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array([9, 12, 26], np.float32); bot = np.array([18, 16, 38], np.float32)
    bg = top + (bot - top) * (yy / H)[..., None]
    def glow(cx, cy, rx, ry, col, k): return np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))[..., None] * np.array(col, np.float32) * k
    bg += glow(W * 0.78, H * 0.30, W * 0.35, H * 0.25, (40, 190, 130), 0.20)
    bg += glow(W * 0.95, H * 0.05, W * 0.45, H * 0.14, (140, 60, 210), 0.35)
    bg += glow(W * 0.05, H * 0.0, W * 0.45, H * 0.12, (30, 170, 140), 0.30)
    bg += glow(W * 0.3, H * 1.0, W * 0.7, H * 0.16, PINK, 0.20)
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    # subtle dot grid (tech texture)
    grid = Image.new("RGBA", img.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(grid)
    for gy in range(0, H, 36 * S):
        for gx in range(0, W, 36 * S): dg.ellipse([gx - S, gy - S, gx + S, gy + S], fill=(255, 255, 255, 14))
    img = Image.alpha_composite(img, grid)
    # snow
    rnd = random.Random(4); sn = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sn)
    for _ in range(220):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H); r = rnd.choice([1, 1, 1.5, 2, 2.5, 3.5]) * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(60, 190)))
    img = Image.alpha_composite(img, sn.filter(ImageFilter.GaussianBlur(0.6 * S)))
    d = ImageDraw.Draw(img)

    # header
    y0 = 70 * S
    d.rectangle([X, y0 + 13 * S, X + 46 * S, y0 + 16 * S], fill=PINK)
    fk = f(MONO, 22); x = X + 62 * S
    for c in "SEASON'S GREETINGS · 2026": d.text((x, y0), c, font=fk, fill=PINK); x += fk.getlength(c) + 3 * S
    u = "#MerryChristmas"; d.text((W - X - fk.getlength(u), y0), u, font=fk, fill=SOFT)

    # ---------- git-graph Christmas tree (right), minimal ----------
    cx = 790 * S; ty0 = 200 * S; ty1 = 680 * S
    MPINK = (214, 88, 132); MGREEN = (110, 196, 156); MGOLD = (222, 186, 118)
    lines = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lines)
    nodes = []; levels = 7
    for k in range(levels):
        yk = ty0 + 60 * S + k * (ty1 - ty0 - 80 * S) / (levels - 1)
        spread = 34 * S + k * 31 * S
        for side in (-1, 1):
            ex = cx + side * spread; ey = yk + 34 * S
            col = [MGREEN, MPINK, MGOLD][(k + (side > 0)) % 3]
            dl.line([(cx, yk), (ex, ey)], fill=col + (210,), width=2 * S)
            nodes.append((ex, ey, col, k, side))
        nodes.append((cx, yk, (235, 238, 245), k, 0))
    dl.line([(cx, ty0 + 26 * S), (cx, ty1 + 50 * S)], fill=(235, 238, 245, 200), width=3 * S)
    img = Image.alpha_composite(img, lines.filter(ImageFilter.GaussianBlur(5 * S)))
    img = Image.alpha_composite(img, lines)
    orn = Image.new("RGBA", img.size, (0, 0, 0, 0)); do = ImageDraw.Draw(orn)
    for (nx, ny, col, k, side) in nodes:
        r = (7 if side else 6) * S
        do.ellipse([nx - r, ny - r, nx + r, ny + r], fill=(12, 16, 30, 255), outline=col + (255,), width=2 * S)
        rr = 2.5 * S; do.ellipse([nx - rr, ny - rr, nx + rr, ny + rr], fill=col + (255,))
    img = Image.alpha_composite(img, orn.filter(ImageFilter.GaussianBlur(6 * S)))
    img = Image.alpha_composite(img, orn)
    d = ImageDraw.Draw(img)
    fl = f(MONO_R, 15)
    labels = {(1, 1): "feat/snow", (3, -1): "release/2026", (5, -1): "hotfix/friday"}
    for (nx, ny, col, k, side) in nodes:
        if (k, side) in labels:
            t = labels[(k, side)]; tw = fl.getlength(t)
            lx = nx + 16 * S if side > 0 else nx - 16 * S - tw
            d.text((lx, ny - 10 * S), t, font=fl, fill=col)
    # understated star: thin 4-point sparkle
    sy = ty0 + 4 * S
    def sparkle(c, R, r):
        return [(c[0] + (R if i % 2 == 0 else r) * math.sin(i * math.pi / 4), c[1] - (R if i % 2 == 0 else r) * math.cos(i * math.pi / 4)) for i in range(8)]
    sl = glow_layer(img.size, lambda g: g.polygon(sparkle((cx, sy), 30 * S, 6 * S), fill=MGOLD + (255,)), 12)
    img = Image.alpha_composite(img, sl); d = ImageDraw.Draw(img)
    d.polygon(sparkle((cx, sy), 26 * S, 5 * S), fill=(250, 226, 170))
    ft = f(MONO_R, 15); d.text((cx + 34 * S, sy - 10 * S), "v2027.0.0", font=ft, fill=MGOLD)
    by = ty1 + 50 * S
    fb = f(MONO_R, 15); t = "main"; d.text((cx + 12 * S, by - 24 * S), t, font=fb, fill=(150, 158, 178))

    # ---------- headline (left) ----------
    hx = X; hy = 150 * S
    fh = f(XB, 98)
    d.text((hx, hy), "Merry", font=fh, fill=WHITE)
    d.text((hx, hy + 104 * S), "Christmas,", font=fh, fill=WHITE)
    fn = f(SERIF_I, 150 if len(name) <= 7 else max(96, int(150 * 7 / len(name))))
    nm = name + "."
    gl = glow_layer(img.size, lambda g: g.text((hx, hy + 196 * S), nm, font=fn, fill=PINK + (230,)), 22)
    img = Image.alpha_composite(img, gl); d = ImageDraw.Draw(img)
    d.text((hx, hy + 196 * S), nm, font=fn, fill=PINK)
    fs = f(MD, 27)
    d.text((hx, hy + 392 * S), "Thank you for building", font=fs, fill=SOFT)
    d.text((hx, hy + 430 * S), "with us this year.", font=fs, fill=SOFT)

    # ---------- code editor window ----------
    ex0, ey0, ex1 = X, 712 * S, W - X
    code = [
        [("// built with you, shipped with care", CMT)],
        [("const ", KW), ("season", WHITE), (" = ", PUN), ("await ", KW), ("christmas", WHITE), (".", PUN), ("deploy", FN), ("({", PUN)],
        [("  to", PINK), (": ", PUN), (f'"{name}"', STR), (",", PUN)],
    ]
    if project: code.append([("  project", PINK), (": ", PUN), (f'"{project}"', STR), (",", PUN)])
    code += [
        [("  wishes", PINK), (": [", PUN), ('"rest"', STR), (", ", PUN), ('"joy"', STR), (", ", PUN), ('"zero bugs"', STR), ("],", PUN)],
        [("  backups", PINK), (": ", PUN), ('"verified ✓"', STR), (",", PUN)],
        [("});", PUN)],
        [("season", WHITE), (".", PUN), ("enjoy", FN), ("(", PUN), ("yourPeople", GOLD), (");", PUN), ("  // press Esc", CMT)],
    ]
    fc = f(MONO_R, 25); lh = 40 * S
    eh = 64 * S + len(code) * lh + 34 * S; ey1 = ey0 + eh
    sh = glow_layer(img.size, lambda g: g.rounded_rectangle([ex0, ey0 + 20 * S, ex1, ey1 + 10 * S], radius=22 * S, fill=(0, 0, 0, 200)), 30)
    img = Image.alpha_composite(img, sh)
    win = Image.new("RGBA", img.size, (0, 0, 0, 0)); dw = ImageDraw.Draw(win)
    dw.rounded_rectangle([ex0, ey0, ex1, ey1], radius=22 * S, fill=(13, 17, 30, 236), outline=(255, 255, 255, 46), width=2 * S)
    dw.rounded_rectangle([ex0, ey0, ex1, ey0 + 52 * S], radius=22 * S, fill=(22, 27, 44, 255))
    dw.rectangle([ex0, ey0 + 30 * S, ex1, ey0 + 52 * S], fill=(22, 27, 44, 255))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        dw.ellipse([ex0 + (24 + i * 24) * S, ey0 + 19 * S, ex0 + (38 + i * 24) * S, ey0 + 33 * S], fill=c)
    ftab = f(MONO, 18); dw.rounded_rectangle([ex0 + 110 * S, ey0 + 10 * S, ex0 + 290 * S, ey0 + 52 * S], radius=10 * S, fill=(13, 17, 30, 255))
    dw.text((ex0 + 126 * S, ey0 + 19 * S), "christmas.ts", font=ftab, fill=SOFT)
    dw.ellipse([ex0 + 266 * S, ey0 + 26 * S, ex0 + 274 * S, ey0 + 34 * S], fill=PINK)
    img = Image.alpha_composite(img, win); d = ImageDraw.Draw(img)
    fln = f(MONO_R, 20)
    for i, line in enumerate(code):
        ly = ey0 + 70 * S + i * lh
        d.text((ex0 + 26 * S, ly + 3 * S), f"{i + 1:>2}", font=fln, fill=(80, 90, 116))
        x = ex0 + 76 * S
        for t, c in line: d.text((x, ly), t, font=fc, fill=c); x += fc.getlength(t)
    # cursor on last line
    d.rectangle([x + 4 * S, ly + 2 * S, x + 16 * S, ly + 32 * S], fill=PINK)

    # ---------- footer ----------
    fy = H - 104 * S
    logo = Image.open(D + "logo_rgba2.png"); lw = 340 * S; lh2 = int(lw * logo.height / logo.width)
    logo = logo.resize((lw, lh2), Image.LANCZOS)
    lg = Image.new("RGBA", img.size, (0, 0, 0, 0)); lg.paste(logo, (X, fy), logo)
    img = Image.alpha_composite(img, lg.filter(ImageFilter.GaussianBlur(12 * S))); img = Image.alpha_composite(img, lg)
    d = ImageDraw.Draw(img)
    fu = f(MONO, 21); u = "decipheringlogic.com"; d.text((W - X - fu.getlength(u), fy + (lh2 - 28 * S) // 2), u, font=fu, fill=SOFT)
    img.convert("RGB").resize((1080, 1350), Image.LANCZOS).save(out, quality=95)

if __name__ == "__main__":
    card(sys.argv[1], sys.argv[2] if sys.argv[2] != "-" else None, sys.argv[3])
