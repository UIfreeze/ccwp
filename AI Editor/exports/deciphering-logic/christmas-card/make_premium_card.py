import sys, os, numpy as np, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
D = os.environ.get("CARD_ASSETS", "/tmp/claude-0/s/015448683647/scratchpad/")
FD = D + "fonts/"; LOGO = D + "card/logo_rgba2.png"; MARK = D + "card/mark_vec.png"
if not os.path.exists(FD): FD = D; LOGO = D + "logo_rgba2.png"; MARK = D + "mark_vec.png"
SER = FD + "InstrumentSerif-Regular.ttf"; SER_I = FD + "InstrumentSerif-Italic.ttf"
MD = FD + "Poppins-Medium.ttf"; SB = FD + "Poppins-SemiBold.ttf"
IVORY = (238, 232, 218); SOFT = (186, 190, 204); PINK = (226, 64, 118); BLUSH = (240, 150, 178)
S = 2; W, H = 1080 * S, 1350 * S; CX = W // 2

def f(p, s): return ImageFont.truetype(p, int(s * S))

def gold_fill(size, y0, y1):
    """vertical foil gradient with a bright band"""
    h = size[1]; ys = np.arange(h, dtype=np.float32)[:, None]
    t = np.clip((ys - y0) / max(1, (y1 - y0)), 0, 1)
    stops = [(0.0, (250, 233, 180)), (0.35, (214, 172, 86)), (0.55, (255, 240, 196)), (0.75, (190, 146, 64)), (1.0, (232, 200, 120))]
    out = np.zeros((h, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = ((t[:, 0] >= a) & (t[:, 0] <= b)); k = (t[m, 0] - a) / (b - a)
        out[m] = np.array(ca) * (1 - k[:, None]) + np.array(cb) * k[:, None]
    arr = np.repeat(out[:, None, :], size[0], axis=1)
    return Image.fromarray(arr.astype(np.uint8)).convert("RGBA")

def gold_text(img, xy, txt, font, anchor="mt", glow=True, tracking=0):
    mask = Image.new("L", img.size, 0); dm = ImageDraw.Draw(mask)
    if tracking:
        tw = sum(font.getlength(c) for c in txt) + tracking * S * (len(txt) - 1); x = xy[0] - tw / 2 if anchor[0] == "m" else xy[0]
        base = xy[1] + font.getmetrics()[0] if anchor[1] == "t" else xy[1]
        for c in txt: dm.text((x, base), c, font=font, fill=255, anchor="ls"); x += font.getlength(c) + tracking * S
    else: dm.text(xy, txt, font=font, fill=255, anchor=anchor)
    bb = mask.getbbox()
    if not bb: return img
    g = gold_fill(img.size, bb[1], bb[3])
    if glow:
        gl = Image.new("RGBA", img.size, (214, 172, 86, 0)); gl.putalpha(mask.filter(ImageFilter.GaussianBlur(10 * S)).point(lambda v: int(v * 0.45)))
        img = Image.alpha_composite(img, gl)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(mask.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: int(v * 0.7)))
    sh = ImageChops.offset(sh, 0, 3 * S); img = Image.alpha_composite(img, sh)
    g.putalpha(mask); return Image.alpha_composite(img, g)

def card(name, out):
    rnd = random.Random(9)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    c0 = np.array([7, 10, 24], np.float32); c1 = np.array([14, 18, 40], np.float32)
    r = np.sqrt(((xx - CX) / W) ** 2 + ((yy - H * 0.32) / H) ** 2)
    bg = c1 + (c0 - c1) * np.clip(r * 1.9, 0, 1)[..., None]
    bg += np.exp(-(((xx - CX) / (W * 0.35)) ** 2 + ((yy - H * 0.30) / (H * 0.22)) ** 2))[..., None] * np.array([90, 30, 60], np.float32) * 0.35
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    # fine gold dust + tiny stars
    dust = Image.new("RGBA", img.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(dust)
    for _ in range(420):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H); rr = rnd.choice([0.8, 1, 1, 1.4, 2]) * S
        dd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(236, 206, 140, rnd.randint(30, 140)))
    img = Image.alpha_composite(img, dust)
    d = ImageDraw.Draw(img)
    # double gold frame
    m1, m2 = 34 * S, 44 * S
    fr = Image.new("RGBA", img.size, (0, 0, 0, 0)); df = ImageDraw.Draw(fr)
    df.rectangle([m1, m1, W - m1, H - m1], outline=(214, 172, 86, 210), width=2 * S)
    df.rectangle([m2, m2, W - m2, H - m2], outline=(214, 172, 86, 90), width=1 * S)
    for (cx_, cy_) in [(m2, m2), (W - m2, m2), (m2, H - m2), (W - m2, H - m2)]:
        q = 9 * S; df.polygon([(cx_, cy_ - q), (cx_ + q, cy_), (cx_, cy_ + q), (cx_ - q, cy_)], fill=(232, 200, 120, 255))
    img = Image.alpha_composite(img, fr)

    # ---- hanging bauble with DL mark ----
    by, br = 455 * S, 178 * S
    th = Image.new("RGBA", img.size, (0, 0, 0, 0)); dt = ImageDraw.Draw(th)
    dt.line([(CX, 128 * S), (CX, by - br - 62 * S)], fill=(214, 172, 86, 230), width=2 * S)
    # bow loop
    dt.ellipse([CX - 16 * S, by - br - 62 * S, CX + 16 * S, by - br - 28 * S], outline=(232, 200, 120, 255), width=3 * S)
    img = Image.alpha_composite(img, th)
    # glow behind
    gl = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse([CX - br * 1.25, by - br * 1.25, CX + br * 1.25, by + br * 1.25], fill=PINK + (110,))
    img = Image.alpha_composite(img, gl.filter(ImageFilter.GaussianBlur(60 * S)))
    # sphere shading
    ys, xs = np.mgrid[-br:br, -br:br].astype(np.float32)
    rr = np.sqrt(xs ** 2 + ys ** 2) / br; inside = rr <= 1
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    lx, ly, lz = -0.45, -0.55, 0.70
    diff = np.clip((xs / br) * lx + (ys / br) * ly + nz * lz, 0, 1)
    base_dark = np.array([70, 8, 34], np.float32); base_lit = np.array([226, 64, 118], np.float32)
    col = base_dark + (base_lit - base_dark) * (diff[..., None] ** 1.2)
    spec = np.clip((xs / br) * lx + (ys / br) * ly + nz * lz, 0, 1) ** 40
    col += spec[..., None] * 255
    rim = np.clip((rr - 0.86) / 0.14, 0, 1) * inside
    col += rim[..., None] * np.array([120, 60, 80], np.float32) * 0.6
    alpha = np.clip((1 - rr) * br / 1.5, 0, 1) * 255
    sph = Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha]).astype(np.uint8), "RGBA")
    img.alpha_composite(sph, (int(CX - br), int(by - br)))
    # gold band around the bauble (equator, slightly curved)
    band = Image.new("RGBA", img.size, (0, 0, 0, 0)); dbn = ImageDraw.Draw(band)
    for off, wdt, a in [(0, 3, 230), (14, 1, 150), (-14, 1, 150)]:
        dbn.arc([CX - br, by - 40 * S + off * S, CX + br, by + 40 * S + off * S], 10, 170, fill=(232, 200, 120, a), width=wdt * S)
    img = Image.alpha_composite(img, band)
    # cap
    d = ImageDraw.Draw(img)
    cw, ch = 46 * S, 34 * S
    capg = gold_fill((cw, ch), 0, ch); capm = Image.new("L", (cw, ch), 0); ImageDraw.Draw(capm).rounded_rectangle([0, 0, cw, ch], radius=5 * S, fill=255)
    capg.putalpha(capm); img.alpha_composite(capg, (CX - cw // 2, by - br - 26 * S))
    d = ImageDraw.Draw(img)
    for i in range(5): d.line([(CX - cw // 2 + (6 + i * 9) * S, by - br - 24 * S), (CX - cw // 2 + (6 + i * 9) * S, by - br + 6 * S)], fill=(150, 110, 40, 200), width=S)
    # DL monogram engraved in gold
    logo = Image.open(LOGO).convert("RGBA")
    mark = Image.open(MARK).convert("RGBA")
    mh = int(br * 0.88); mw = int(mh * mark.width / mark.height); mark = mark.resize((mw, mh), Image.LANCZOS)
    mm = mark.split()[3]
    mg = gold_fill((mw, mh), 0, mh); mg.putalpha(mm)
    shm = Image.new("RGBA", (mw, mh), (40, 0, 15, 0)); shm.putalpha(mm.filter(ImageFilter.GaussianBlur(4 * S)).point(lambda v: int(v * 0.8)))
    img.alpha_composite(shm, (CX - mw // 2 + 3 * S, by - mh // 2 + 4 * S))
    img.alpha_composite(mg, (CX - mw // 2, by - mh // 2))
    # sparkles around
    sp = Image.new("RGBA", img.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sp)
    def sparkle(c, R):
        rr_ = R * 0.18; return [(c[0] + (R if i % 2 == 0 else rr_) * math.sin(i * math.pi / 4), c[1] - (R if i % 2 == 0 else rr_) * math.cos(i * math.pi / 4)) for i in range(8)]
    for (sx, sy, R) in [(CX - 255 * S, 330 * S, 22), (CX + 250 * S, 380 * S, 30), (CX + 205 * S, 620 * S, 16), (CX - 215 * S, 600 * S, 14), (CX - 150 * S, 225 * S, 10), (CX + 170 * S, 230 * S, 12)]:
        ds.polygon(sparkle((sx, sy), R * S), fill=(246, 224, 168, 255))
    img = Image.alpha_composite(img, sp.filter(ImageFilter.GaussianBlur(6 * S))); img = Image.alpha_composite(img, sp)

    # ---- typography ----
    img = gold_text(img, (CX, 88 * S), "SEASON'S GREETINGS  ·  2026", f(MD, 19), "mt", glow=False, tracking=6)
    img = gold_text(img, (CX, 690 * S), "Merry Christmas", f(SER, 128), "mm")
    d = ImageDraw.Draw(img)
    g = f(SER_I, 50); d.text((CX, 790 * S), f"Dear {name},", font=g, fill=BLUSH, anchor="mm")
    body = ["Across every time zone we worked in this year,",
            "thank you for trusting us with your ideas.",
            "Here's to the products we'll build, the problems",
            "we'll solve and the partnership we'll grow in 2027."]
    fb = f(MD, 25); y = 846 * S
    for line in body: d.text((CX, y), line, font=fb, fill=IVORY, anchor="mt"); y += 40 * S
    # multilingual line
    img = gold_text(img, (CX, 1030 * S), "JOYEUX NOËL  ·  FROHE WEIHNACHTEN  ·  FELIZ NAVIDAD  ·  BUON NATALE  ·  GOD JUL", f(MD, 14), "mt", glow=False, tracking=2)
    d = ImageDraw.Draw(img)
    # rule with diamond
    ry = 1086 * S
    d.line([(CX - 230 * S, ry), (CX - 16 * S, ry)], fill=(214, 172, 86, 200), width=S * 1)
    d.line([(CX + 16 * S, ry), (CX + 230 * S, ry)], fill=(214, 172, 86, 200), width=S * 1)
    q = 7 * S; d.polygon([(CX, ry - q), (CX + q, ry), (CX, ry + q), (CX - q, ry)], fill=(232, 200, 120))
    d.text((CX, 1124 * S), "With gratitude,", font=f(SER_I, 30), fill=SOFT, anchor="mm")
    # logo
    lw = 330 * S; lg = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
    lgl = Image.new("RGBA", img.size, (0, 0, 0, 0)); lgl.paste(lg, (CX - lw // 2, 1158 * S), lg)
    img = Image.alpha_composite(img, lgl.filter(ImageFilter.GaussianBlur(10 * S))); img = Image.alpha_composite(img, lgl)
    d = ImageDraw.Draw(img)
    d.text((CX, 1262 * S), "You bring the problem. We've got the rest.", font=f(SER_I, 24), fill=(214, 186, 130), anchor="mm")
    img.convert("RGB").resize((1080, 1350), Image.LANCZOS).save(out, quality=95)

if __name__ == "__main__":
    card(sys.argv[1], sys.argv[2])
