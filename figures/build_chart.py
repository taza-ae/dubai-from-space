#!/usr/bin/env python3
"""Charts from the CSVs in data/. Plain Python 3, no packages.

  python figures/build_chart.py

figures/  two neutral SVGs for encyclopaedias and newsrooms (CC BY 4.0)
img/      the same two charts in the Taza palette, light and dark, for the README
"""
import csv, os
from xml.sax.saxutils import escape

FIG = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(FIG)
FONT = "'DejaVu Sans', 'Liberation Sans', Arial, Helvetica, sans-serif"
SOURCE = "Data: Taza (taza.ae), dubai-from-space, CC BY 4.0"

THEMES = {
    "neutral": dict(bg="#ffffff", ink="#202122", ink2="#54595d", grid="#dcdcdc", axis="#a2a9b1",
                    city="#1f9e89", outside="#a8dccf", line="#202122", obs="#3366cc", interp="#9fbbe8", proj="#ffffff"),
    "light": dict(bg="#ffffff", ink="#0c213c", ink2="#41566b", grid="#e3e8ee", axis="#9fb0bf",
                  city="#16a596", outside="#a9e0d5", line="#0c213c", obs="#2a6fb0", interp="#a9c6e6", proj="#ffffff"),
    "dark": dict(bg="#0b1f33", ink="#e8eef4", ink2="#a9b8c6", grid="#1d3550", axis="#3d5873",
                 city="#1fb39b", outside="#1d5e58", line="#e8eef4", obs="#4c8fd6", interp="#2a4f78", proj="#0b1f33"),
}


def t(s):
    return escape(str(s))


def rows(name):
    with open(os.path.join(ROOT, "data", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_if_changed(path, text):
    data = text.encode("utf-8")
    if os.path.exists(path) and open(path, "rb").read() == data:
        print("same   ", os.path.relpath(path, ROOT)); return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data); print("written", os.path.relpath(path, ROOT), f"{len(data) / 1024:.0f} KB")


def head(W, H, title, desc, c):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="{FONT}" fill="{c["ink"]}">', f'<title>{t(title)}</title>', f'<desc>{t(desc)}</desc>',
            f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>']


def nice_max(v, step):
    return (int(v / step) + 1) * step


def green_chart(theme):
    c = THEMES[theme]
    d = [r for r in rows("green_by_year.csv")]
    W, H = 1000, 560
    L, R, T, B = 64, 30, 100, 78
    x0, x1 = 1983.4, 2026.6
    ymax = nice_max(max(float(r["green_km2"]) for r in d), 50)
    X = lambda y: L + (y - x0) / (x1 - x0) * (W - L - R)
    Y = lambda v: T + (ymax - v) / ymax * (H - T - B)
    first, last = d[0]["year"], d[-1]["year"]
    title = f"Green area in Dubai, {first}–{last}"
    out = head(W, H, title, "Area of vegetation seen by Landsat in the mainland Dubai emirate each dry season (May to October), "
               "square kilometres: 30 m pixels with median NDVI above 0.20, sensors harmonised. Bars split inside and outside "
               "the 2020 city footprint; the line is the three-year mean. 1985: no clear image. " + SOURCE +
               ". Landsat imagery courtesy of the U.S. Geological Survey.", c)
    out.append(f'<text x="{L}" y="36" font-size="22" font-weight="bold">{t(title)}</text>')
    out.append(f'<text x="{L}" y="62" font-size="14" fill="{c["ink2"]}">Vegetation seen from space each dry season, km² '
               f'(Landsat, 30 m, NDVI above 0.20)</text>')
    lx = L
    for col, name in ((c["city"], "inside the 2020 city footprint"), (c["outside"], "outside it: farms, plantations, desert shrubs")):
        out.append(f'<rect x="{lx}" y="74" width="12" height="12" fill="{col}"/>')
        out.append(f'<text x="{lx + 18}" y="85" font-size="13">{t(name)}</text>'); lx += 26 + len(name) * 7.2
    out.append(f'<line x1="{lx}" x2="{lx + 22}" y1="80" y2="80" stroke="{c["line"]}" stroke-width="2.5"/>')
    out.append(f'<text x="{lx + 28}" y="85" font-size="13">three-year mean</text>')
    for v in range(0, ymax + 1, 50):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{c["grid"] if v else c["axis"]}"/>')
        out.append(f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="{c["ink2"]}">{v}</text>')
    bw = (W - L - R) / (x1 - x0) * 0.72
    for r in d:
        y = int(r["year"]); a = float(r["green_in_city_km2"]); b = float(r["green_outside_city_km2"])
        out.append(f'<rect x="{X(y) - bw / 2:.1f}" y="{Y(a):.1f}" width="{bw:.1f}" height="{Y(0) - Y(a):.1f}" fill="{c["city"]}">'
                   f'<title>{y}: {a:.0f} km² inside, {b:.0f} km² outside</title></rect>')
        out.append(f'<rect x="{X(y) - bw / 2:.1f}" y="{Y(a + b):.1f}" width="{bw:.1f}" height="{Y(a) - Y(a + b):.1f}" fill="{c["outside"]}"/>')
    for y in range(1985, 2026, 5):
        out.append(f'<text x="{X(y):.1f}" y="{Y(0) + 20:.1f}" font-size="12" text-anchor="middle" fill="{c["ink2"]}">{y}</text>')
    segs, cur, prev = [], [], None
    for r in d:
        y = int(r["year"])
        if prev is not None and y != prev + 1:
            segs.append(cur); cur = []
        cur.append((y, float(r["green_km2_3yr_mean"]))); prev = y
    segs.append(cur)
    for s in segs:
        if len(s) > 1:
            pts = " ".join(f"{X(y):.1f},{Y(v):.1f}" for y, v in s)
            out.append(f'<polyline points="{pts}" fill="none" stroke="{c["line"]}" stroke-width="2.5" stroke-linejoin="round"/>')
    out.append(f'<text x="{L}" y="{H - 34}" font-size="11.5" fill="{c["ink2"]}">Single years move by about ±10% with haze and how '
               f'the plants fared; read the line. 1985: no clear image. 2024 follows the April 2024 rains.</text>')
    out.append(f'<text x="{W - 12}" y="{H - 12}" font-size="10" text-anchor="end" fill="{c["ink2"]}">{t(SOURCE)} · '
               f'Landsat imagery courtesy of the U.S. Geological Survey</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n", f"{first}-{last}"


def built_chart(theme):
    c = THEMES[theme]
    d = rows("built_by_epoch.csv")
    W, H = 1000, 520
    L, R, T, B = 64, 30, 100, 78
    ymax = nice_max(max(float(r["built_km2"]) for r in d), 50)
    n = len(d); slot = (W - L - R) / n; bw = slot * 0.62
    X = lambda i: L + slot * (i + 0.5)
    Y = lambda v: T + (ymax - v) / ymax * (H - T - B)
    title = f"Built-up surface in Dubai, {d[0]['epoch']}–{d[-1]['epoch']}"
    out = head(W, H, title, "Built-up surface (ground covered by buildings) in the mainland Dubai emirate, square kilometres, from "
               "the European Commission's GHSL GHS-BUILT-S R2023A. Solid: epochs at an observed image collection (1975, 1990, "
               "2000); light: interpolated by GHSL between observations; outline: GHSL projections (2025, 2030). " + SOURCE +
               "; GHSL © European Union, CC BY 4.0.", c)
    out.append(f'<text x="{L}" y="36" font-size="22" font-weight="bold">{t(title)}</text>')
    out.append(f'<text x="{L}" y="62" font-size="14" fill="{c["ink2"]}">Ground covered by buildings, km² (GHSL, European Commission JRC)</text>')
    lx = L
    for kind, name in (("observed", "at an observed epoch"), ("interpolated", "interpolated by GHSL"), ("projected", "GHSL projection")):
        fill = {"observed": c["obs"], "interpolated": c["interp"], "projected": c["proj"]}[kind]
        out.append(f'<rect x="{lx}" y="74" width="12" height="12" fill="{fill}" stroke="{c["obs"]}" stroke-width="1.5"/>')
        out.append(f'<text x="{lx + 18}" y="85" font-size="13">{t(name)}</text>'); lx += 34 + len(name) * 7.2
    for v in range(0, ymax + 1, 50):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{c["grid"] if v else c["axis"]}"/>')
        out.append(f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="{c["ink2"]}">{v}</text>')
    for i, r in enumerate(d):
        v = float(r["built_km2"]); k = r["kind"]
        fill = {"observed": c["obs"], "interpolated": c["interp"], "projected": c["proj"]}[k]
        dash = ' stroke-dasharray="4 3"' if k == "projected" else ""
        out.append(f'<rect x="{X(i) - bw / 2:.1f}" y="{Y(v):.1f}" width="{bw:.1f}" height="{Y(0) - Y(v):.1f}" fill="{fill}" '
                   f'stroke="{c["obs"]}" stroke-width="1.5"{dash}/>')
        out.append(f'<text x="{X(i):.1f}" y="{Y(v) - 6:.1f}" font-size="12" text-anchor="middle">{v:.0f}</text>')
        out.append(f'<text x="{X(i):.1f}" y="{Y(0) + 20:.1f}" font-size="12" text-anchor="middle" fill="{c["ink2"]}">{r["epoch"]}</text>')
    out.append(f'<text x="{L}" y="{H - 34}" font-size="11.5" fill="{c["ink2"]}">Too high in 1975: that layer already shows Jebel Ali port and town, '
               f'built in 1977–79 (about 10 km², see METHOD.md). 2025 and 2030 are GHSL projections, not observations.</text>')
    out.append(f'<text x="{W - 12}" y="{H - 12}" font-size="10" text-anchor="end" fill="{c["ink2"]}">{t(SOURCE)} · '
               f'GHSL © European Union, CC BY 4.0</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n", f"{d[0]['epoch']}-{d[-1]['epoch']}"


if __name__ == "__main__":
    g, gs = green_chart("neutral"); write_if_changed(os.path.join(FIG, f"Dubai_green_area_{gs}.svg"), g)
    b, bs = built_chart("neutral"); write_if_changed(os.path.join(FIG, f"Dubai_built-up_surface_{bs}.svg"), b)
    for th in ("light", "dark"):
        write_if_changed(os.path.join(ROOT, "img", f"green-by-year-{th}.svg"), green_chart(th)[0])
        write_if_changed(os.path.join(ROOT, "img", f"built-up-by-epoch-{th}.svg"), built_chart(th)[0])
