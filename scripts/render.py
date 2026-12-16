#!/usr/bin/env python3
"""Pictures from the yearly composites that build.py leaves in the cache.

  python scripts/render.py slider     # docs/years/<year>.webp (true colour) + docs/green/<year>.png (green layer)
  python scripts/render.py animation  # img/dubai-growing.webp and img/dubai-growing.gif
  python scripts/render.py ghsl       # img/built-up-epochs.png: GHSL built-up surface, four epochs side by side
  python scripts/render.py checks     # checks/eye/<year>.jpg: true colour beside the green layer, for the eye check
"""
import csv, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import build as B

ROOT = B.ROOT
IMG = os.path.join(ROOT, "img")
DOCS = os.path.join(ROOT, "docs")
INK = (12, 33, 60)
MINT = (127, 214, 194)
SAND = (243, 231, 200)
GREEN = (46, 204, 113)
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
# The city and its edge: Jebel Ali to the Sharjah border, the coast to Al Qudra (lon, lat).
CITY = (54.97, 24.93, 55.47, 25.34)


def font(size, bold=True):
    try:
        return ImageFont.truetype(FONT, size, index=1 if bold else 0)
    except Exception:
        return ImageFont.load_default()


def years():
    return [y for y in range(B.FIRST_YEAR, B.LAST_YEAR + 1) if os.path.exists(B.path("years", f"{y}.npz"))]


def crop_px(box=CITY):
    transform, w, h = B.grid()
    t = B.ll2utm()
    x0, y0 = t.transform(box[0], box[1]); x1, y1 = t.transform(box[2], box[3])
    c0, r1 = ~transform * (x0, y0); c1, r0 = ~transform * (x1, y1)
    return slice(max(0, int(r0)), min(h, int(r1))), slice(max(0, int(c0)), min(w, int(c1)))


def true_colour(y, sl):
    """Fixed stretch for every year, so that years compare: reflectance 0..0.32, gamma 0.8."""
    a = np.asarray(Image.open(B.path("years", f"{y}.rgb.jpg")))[sl].astype("f4") / 255 * 0.5
    a = np.clip(a / 0.32, 0, 1) ** 0.8
    return (a * 255).astype("u1")


def green_mask(y, prev=None):
    z = B.load_year(y)
    g, water, seen = B.classify(z, prev)
    return g, water


def all_green():
    out, prev = {}, None
    for y in years():
        g, w = green_mask(y, prev)
        prev = (g, w)
        out[y] = g
    return out


def cmd_slider():
    sl = crop_px()
    os.makedirs(os.path.join(DOCS, "years"), exist_ok=True); os.makedirs(os.path.join(DOCS, "green"), exist_ok=True)
    W = 1200
    greens = all_green()
    for y in years():
        tc = Image.fromarray(true_colour(y, sl))
        H = round(tc.size[1] * W / tc.size[0])
        tc.resize((W, H), Image.LANCZOS).save(os.path.join(DOCS, "years", f"{y}.webp"), quality=72, method=6)
        g = greens[y][sl].astype("f4")
        gi = Image.fromarray((g * 255).astype("u1")).resize((W, H), Image.BOX)
        a = np.asarray(gi).astype("f4") / 255
        rgba = np.zeros((H, W, 4), "u1"); rgba[..., :3] = GREEN; rgba[..., 3] = (np.clip(a * 1.6, 0, 1) * 235).astype("u1")
        Image.fromarray(rgba).quantize(colors=16, method=Image.FASTOCTREE).save(os.path.join(DOCS, "green", f"{y}.png"), optimize=True)
    tot = sum(os.path.getsize(os.path.join(DOCS, d, f)) for d in ("years", "green") for f in os.listdir(os.path.join(DOCS, d)))
    print("slider images", tot // 1024, "KB")
    import csv, json, re
    rows = {int(r["year"]): r for r in csv.DictReader(open(os.path.join(ROOT, "data", "green_by_year.csv")))}
    data = {y: {"g": round(float(r["green_km2"])), "s": r["sensors"], "n": int(r["dates"]), "w": r["window"]} for y, r in rows.items()}
    ip = os.path.join(DOCS, "index.html"); html = open(ip).read()
    html = re.sub(r"/\*DATA\*/.*?/\*END\*/", lambda m: "/*DATA*/" + json.dumps(data, separators=(",", ":")) + "/*END*/", html, flags=re.S)
    open(ip, "w").write(html)


def label(im, y, sub, W):
    d = ImageDraw.Draw(im)
    pad = round(W / 40)
    d.rectangle([0, 0, W, round(W / 7.2)], fill=INK)
    d.text((pad, round(pad * 0.6)), "Dubai from space", font=font(round(W / 30)), fill=(255, 255, 255))
    d.text((pad, round(pad * 0.6 + W / 24)), sub, font=font(round(W / 46), False), fill=(207, 232, 238))
    yw = d.textlength(str(y), font=font(round(W / 11)))
    d.text((W - pad - yw, round(pad * 0.2)), str(y), font=font(round(W / 11)), fill=MINT)
    tw = d.textlength("taza.ae", font=font(round(W / 34)))
    d.text((W - pad - tw, im.size[1] - round(W / 34) - pad), "taza.ae", font=font(round(W / 34)), fill=MINT)


def cmd_animation():
    sl = crop_px()
    W = 720
    greens = all_green()
    frames = []
    ys = [y for y in years()]
    for y in ys:
        tc = true_colour(y, sl).astype("f4")
        g = greens[y][sl]
        tc[g] = tc[g] * 0.35 + np.array(GREEN) * 0.65
        im = Image.fromarray(tc.astype("u1"))
        H = round(im.size[1] * W / im.size[0])
        im = im.resize((W, H), Image.LANCZOS)
        top = round(W / 7.2)
        canvas = Image.new("RGB", (W, H + top), INK); canvas.paste(im, (0, top))
        label(canvas, y, "Landsat, dry-season median · green: vegetation (NDVI > %.2f)" % B.GREEN_NDVI, W)
        frames.append(canvas)
    durs = [380] * len(frames); durs[0] = 1200; durs[-1] = 2600
    webp = os.path.join(IMG, "dubai-growing.webp")
    frames[0].save(webp, save_all=True, append_images=frames[1:], duration=durs, loop=0, quality=62, method=6)
    small = [f.resize((480, round(f.size[1] * 480 / W)), Image.LANCZOS) for f in frames]
    pal = small[-1].quantize(colors=128, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in small]
    gif = os.path.join(IMG, "dubai-growing.gif")
    q[0].save(gif, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True)
    for p in (webp, gif):
        print(p, os.path.getsize(p) // 1024, "KB")


def cmd_ghsl():
    sl = crop_px()
    region = np.load(B.path("region", "region.npy"))[sl]
    panels = []
    ys = years()
    for e, note in ((1975, "observed, too high (Jebel Ali)"), (1990, "observed"), (2000, "observed"),
                    (2020, "interpolated"), (2030, "projection")):
        b = np.load(B.path("ghsl", f"{e}.npy"))[sl].astype("f4")
        wy = min(ys, key=lambda y: abs(y - e))        # water from the nearest Landsat year
        water = np.load(B.path("years", f"{wy}.npz"))["mndwi"][sl].astype("f4") / B.NDVI_SCALE > 0
        rgb = np.ones(b.shape + (3,), "f4") * np.array(SAND)
        dark = np.array(INK, "f4")
        a = np.clip(b * 1.6, 0, 1)[..., None]
        rgb = rgb * (1 - a) + dark * a
        rgb[water & (b < 0.05)] = (176, 207, 222)
        rgb[~region] = (236, 238, 240)
        im = Image.fromarray(rgb.astype("u1")).resize((420, round(b.shape[0] * 420 / b.shape[1])), Image.BOX)
        canvas = Image.new("RGB", (420, im.size[1] + 56), "white"); canvas.paste(im, (0, 56))
        d = ImageDraw.Draw(canvas)
        d.text((8, 4), str(e), font=font(30), fill=INK); d.text((8 + d.textlength(str(e), font=font(30)) + 10, 14), note, font=font(18, False), fill=(90, 100, 110))
        panels.append(canvas)
    W = sum(p.size[0] for p in panels) + 12 * (len(panels) - 1)
    out = Image.new("RGB", (W, panels[0].size[1] + 40), "white")
    x = 0
    for p in panels:
        out.paste(p, (x, 0)); x += p.size[0] + 12
    d = ImageDraw.Draw(out)
    d.text((8, out.size[1] - 30), "Built-up surface share of each 100 m cell, GHSL GHS-BUILT-S R2023A (European Commission, JRC); water from Landsat. taza.ae",
           font=font(17, False), fill=(90, 100, 110))
    out.save(os.path.join(IMG, "built-up-epochs.png"), optimize=True)
    print("built-up-epochs.png", os.path.getsize(os.path.join(IMG, "built-up-epochs.png")) // 1024, "KB")


def cmd_checks():
    """Close-ups of three places, true colour beside the green layer, for the years of the eye check."""
    places = {"Al Barsha and Emirates Hills": (55.15, 25.06, 55.22, 25.11),
              "Zabeel and Al Safa parks": (55.25, 25.17, 55.32, 25.22),
              "Mushrif and Al Khawaneej": (55.43, 25.20, 55.50, 25.25)}
    os.makedirs(os.path.join(ROOT, "checks", "eye"), exist_ok=True)
    greens = all_green()
    for y in (1990, 2005, 2015, 2020, B.LAST_YEAR):
        rows = []
        for name, box in places.items():
            sl = crop_px(box)
            tc = true_colour(y, sl)
            ov = tc.astype("f4").copy(); g = greens[y][sl]
            ov[g] = ov[g] * 0.3 + np.array(GREEN) * 0.7
            pair = np.hstack([tc, np.full((tc.shape[0], 4, 3), 255, "u1"), ov.astype("u1")])
            im = Image.fromarray(pair); im = im.resize((im.size[0] * 3, im.size[1] * 3), Image.NEAREST)
            c = Image.new("RGB", (im.size[0], im.size[1] + 30), "white"); c.paste(im, (0, 30))
            ImageDraw.Draw(c).text((4, 4), f"{name}, {y}: true colour | green layer", font=font(18), fill=INK)
            rows.append(c)
        W = max(r.size[0] for r in rows)
        out = Image.new("RGB", (W, sum(r.size[1] for r in rows)), "white")
        yy = 0
        for r in rows:
            out.paste(r, (0, yy)); yy += r.size[1]
        out.save(os.path.join(ROOT, "checks", "eye", f"{y}.jpg"), quality=82)


if __name__ == "__main__":
    globals()["cmd_" + sys.argv[1]]()
