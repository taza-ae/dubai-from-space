#!/usr/bin/env python3
"""Checks on the green layer. Each writes into checks/.

  python scripts/checks.py desert      # NDVI of bare desert, every year: does the threshold keep sand out?
  python scripts/checks.py external    # our green area against ESA WorldCover and Impact Observatory land cover
  python scripts/checks.py sample      # stratified random points + blind true-colour chip sheets for the eye check
  python scripts/checks.py score       # accuracy and error range from the eye labels (checks/eye_labels.csv)
  python scripts/checks.py ghsl        # GHSL's 1975 layer beside Landsat MSS pictures of 1973, 1975 and 1978
"""
import csv, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import build as B

OUT = os.path.join(B.ROOT, "checks")
# Bare-sand reference boxes, 3 x 3 km, chosen on the 2020 true-colour image and confirmed bare in every year's
# image (checks/desert_boxes.jpg). Centre lon, lat.
DESERT = {
    "dunes, Al Qudra south": (55.35, 24.75),
    "dunes, Al Marmoom south": (55.50, 24.70),
    "dunes, southern edge": (55.38, 24.68),
    "dunes, Al Faqa road west": (55.48, 24.85),
    "dunes, Saih Al Salam south": (55.28, 24.72),
    "dunes, Lahbab west": (55.42, 24.93),
}
BOX_M = 3000


def write(name, rows):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def px(lon, lat):
    transform, w, h = B.grid()
    x, y = B.ll2utm().transform(lon, lat)
    c, r = ~transform * (x, y)
    return int(r), int(c)


def box_slices(lon, lat):
    r, c = px(lon, lat)
    k = BOX_M // B.RES // 2
    return slice(r - k, r + k), slice(c - k, c + k)


def cmd_desert(a):
    from PIL import Image
    from scipy import ndimage as ndi
    rows, tiles = [], []
    # Leave out pixels within 300 m of anything GHSL counts as built by 2030: roads, compounds and farms crept
    # into some of the boxes after 2015, and their gardens are not desert.
    near_built = ndi.binary_dilation(np.load(B.path("ghsl", "2030.npy")) > 0, iterations=10)
    for y in range(B.FIRST_YEAR, B.LAST_YEAR + 1):
        z = B.load_year(y)
        if z is None:
            continue
        nd = B.dq8(z["ndvi"])
        rgbimg = np.asarray(Image.open(B.path("years", f"{y}.rgb.jpg")))
        row = dict(year=y)
        allv = []
        strip = []
        for name, (lon, lat) in DESERT.items():
            sr, sc = box_slices(lon, lat)
            v = nd[sr, sc]; v = v[~np.isnan(v) & ~near_built[sr, sc]]
            allv.append(v)
            strip.append(rgbimg[sr, sc])
        v = np.concatenate(allv)
        row.update(pixels=v.size, ndvi_median=round(float(np.median(v)), 3), ndvi_p99=round(float(np.percentile(v, 99)), 3),
                   ndvi_p999=round(float(np.percentile(v, 99.9)), 3), ndvi_max=round(float(v.max()), 3))
        for t in (0.10, 0.125, 0.15, 0.175, 0.20):
            row[f"share_above_{t:.3f}_pct"] = round(100 * float((v > t).mean()), 3)
        rows.append(row)
        if y % 5 == 0 or y in (1984, 2026):
            tiles.append(np.hstack(strip))
    write("desert_ndvi.csv", rows)
    Image.fromarray(np.vstack(tiles)).save(os.path.join(OUT, "desert_boxes.jpg"), quality=85)
    for r in rows:
        print(r["year"], r["ndvi_median"], r["ndvi_p999"], r["ndvi_max"], r["share_above_0.150_pct"], r["share_above_0.200_pct"])


def cmd_external(a):
    """Area of vegetation classes in two land-cover products, read onto our 30 m grid (nearest: an unbiased sample)."""
    from rasterio.enums import Resampling
    transform, w, h = B.grid()
    region = np.load(B.path("region", "region.npy"))
    cat = B.catalog()
    green = {r["year"]: float(r["green_km2"]) for r in csv.DictReader(open(os.path.join(B.ROOT, "data", "green_by_year.csv")))}
    rows = []

    def mosaic(items, asset):
        out = np.zeros((h, w), "u1")
        for it in items:
            a = B.read(it.assets[asset].href, transform, w, h, Resampling.nearest)
            out = np.where(out == 0, a, out)
        return out

    # ESA WorldCover: 10 tree cover, 20 shrubland, 30 grassland, 40 cropland, 95 mangroves
    for y in (2020, 2021):
        its = list(cat.search(collections=["esa-worldcover"], bbox=B.SEARCH_BBOX, datetime=f"{y}").items())
        m = mosaic(its, "map")
        km = lambda codes: round(float(np.isin(m[region], codes).sum() * 900 / 1e6), 1)
        rows.append(dict(product="ESA WorldCover v1/v2", year=y, trees_km2=km([10]), grass_km2=km([30]), crops_km2=km([40]),
                         mangroves_km2=km([95]), shrubs_km2=km([20]),
                         trees_grass_crops_mangroves_km2=km([10, 30, 40, 95]), taza_green_km2=green.get(str(y))))
        print(rows[-1], flush=True)
    # Impact Observatory annual land use / land cover v02: 2 trees, 4 flooded vegetation, 5 crops, 11 rangeland
    for y in range(2017, 2024):
        its = list(cat.search(collections=["io-lulc-annual-v02"], bbox=B.SEARCH_BBOX, datetime=f"{y}").items())
        m = mosaic(its, "data")
        km = lambda codes: round(float(np.isin(m[region], codes).sum() * 900 / 1e6), 1)
        rows.append(dict(product="Impact Observatory LULC v02", year=y, trees_km2=km([2]), grass_km2="", crops_km2=km([5]),
                         mangroves_km2=km([4]), shrubs_km2=km([11]),
                         trees_grass_crops_mangroves_km2=km([2, 4, 5]), taza_green_km2=green.get(str(y))))
        print(rows[-1], flush=True)
    write("external_landcover.csv", rows)


# ---------------------------------------------------------------- eye check
SAMPLE_YEARS = (1990, 2005, 2015, 2020)
N_GREEN, N_EDGE, N_OTHER = 25, 25, 10
CHIP = 15  # pixels each side of the point (31 x 31 px = 930 m)


def strata(y):
    from scipy import ndimage as ndi
    region = np.load(B.path("region", "region.npy"))
    z = B.load_year(y)
    green, water, seen = B.classify(z)
    near = ndi.binary_dilation(green, iterations=5) & ~green & region  # within 150 m of green
    return {"green": green & region, "edge": near, "other": region & ~green & ~near}


def cmd_sample(a):
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(20261217)
    rows = []
    for y in SAMPLE_YEARS:
        st = strata(y)
        rgb = np.asarray(Image.open(B.path("years", f"{y}.rgb.jpg"))).astype("f4")
        for name, n in (("green", N_GREEN), ("edge", N_EDGE), ("other", N_OTHER)):
            rr, cc = np.nonzero(st[name])
            pick = rng.choice(len(rr), n, replace=False)
            for k in pick:
                rows.append(dict(year=y, stratum=name, row=int(rr[k]), col=int(cc[k]),
                                 stratum_px=int(st[name].sum())))
    rng.shuffle(rows)  # labels are made blind: sheets do not show the stratum or the class
    for i, r in enumerate(rows):
        r["point"] = i + 1
    write("eye_sample.csv", [dict(point=r["point"], year=r["year"], stratum=r["stratum"], row=r["row"], col=r["col"],
                                   stratum_px=r["stratum_px"]) for r in rows])
    # sheets: per year, 20 chips per sheet, each chip 31 px of 30 m upscaled x5 with a ring around the centre pixel
    S2 = s2_chips([r for r in rows if r["year"] == 2020])
    for y in SAMPLE_YEARS:
        rgb = np.asarray(Image.open(B.path("years", f"{y}.rgb.jpg")))
        rs = sorted([r for r in rows if r["year"] == y], key=lambda r: r["point"])
        for s in range(0, len(rs), 20):
            sheet = Image.new("RGB", (5 * 2 * (CHIP * 2 + 1) * 5 + 60, 4 * ((CHIP * 2 + 1) * 5 + 30)), "white")
            d = ImageDraw.Draw(sheet)
            for j, r in enumerate(rs[s:s + 20]):
                chip = rgb[r["row"] - CHIP:r["row"] + CHIP + 1, r["col"] - CHIP:r["col"] + CHIP + 1].astype("f4")
                chip = np.clip((chip / 255.0) ** 0.7 * 255 * 1.4, 0, 255).astype("u1")  # brighten for the eye
                im = Image.fromarray(chip).resize((155, 155), Image.NEAREST)
                if y == 2020 and r["point"] in S2:
                    im2 = Image.fromarray(S2[r["point"]]).resize((155, 155), Image.BILINEAR)
                    pair = Image.new("RGB", (315, 155), "white"); pair.paste(im, (0, 0)); pair.paste(im2, (160, 0))
                    im = pair
                dd = ImageDraw.Draw(im)
                for x0 in ((0, 160) if im.size[0] > 200 else (0,)):
                    dd.rectangle([x0 + 75 - 6, 75 - 6, x0 + 75 + 8, 75 + 8], outline=(255, 0, 255))
                cx, cy = (j % 5) * 330 + 10, (j // 5) * 185 + 25
                sheet.paste(im, (cx, cy)); d.text((cx, cy - 14), f"#{r['point']}", fill="black")
            sheet.save(os.path.join(B.CACHE, f"eye_{y}_{s // 20 + 1}.jpg"), quality=90)
    print(len(rows), "points; sheets in", B.CACHE)


def s2_chips(rows):
    """10 m Sentinel-2 true colour around each 2020 point, from the clearest dry-season scene that covers it."""
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    import planetary_computer as pc
    transform, w, h = B.grid()
    cat = B.catalog()
    items = list(cat.search(collections=["sentinel-2-l2a"], bbox=B.SEARCH_BBOX, datetime="2020-05-01/2020-10-31",
                            query={"eo:cloud_cover": {"lt": 2}}).items())
    items.sort(key=lambda i: i.properties["eo:cloud_cover"])
    from shapely.geometry import shape, Point
    out = {}
    for r in rows:
        x = transform.c + (r["col"] + 0.5) * B.RES; y = transform.f - (r["row"] + 0.5) * B.RES
        lon, lat = __import__("pyproj").Transformer.from_crs(B.EPSG, 4326, always_xy=True).transform(x, y)
        it = next((i for i in items if shape(i.geometry).contains(Point(lon, lat))), None)
        if it is None:
            continue
        half = (CHIP + 0.5) * B.RES
        tr = from_origin(x - half, y + half, 10, 10)
        n = int(2 * half / 10)
        bands = []
        for b in ("B04", "B03", "B02"):
            with rasterio.open(pc.sign(it.assets[b].href)) as src:
                with WarpedVRT(src, crs=f"EPSG:{B.EPSG}", transform=tr, width=n, height=n,
                               resampling=Resampling.bilinear) as v:
                    bands.append(v.read(1).astype("f4"))
        off = -1000.0 if float(it.properties.get("s2:processing_baseline", "0")) >= 4.0 else 0.0
        a = np.stack([(x + off) / 10000.0 for x in bands], -1)
        out[r["point"]] = np.clip((np.clip(a / 0.5, 0, 1) ** 0.7) * 255 * 1.4, 0, 255).astype("u1")
    return out


def cmd_score(a):
    """Olofsson et al. (2014) stratified estimators: user's/producer's accuracy and green area with a 95% interval."""
    smp = {int(r["point"]): r for r in csv.DictReader(open(os.path.join(OUT, "eye_sample.csv")))}
    lab = {int(r["point"]): r for r in csv.DictReader(open(os.path.join(OUT, "eye_labels.csv")))}
    rows = []
    for y in SAMPLE_YEARS:
        pts = [(smp[p], lab[p]) for p in smp if int(smp[p]["year"]) == y and p in lab and lab[p]["label"] in ("green", "not")]
        N = {}
        for s, _ in pts:
            N[s["stratum"]] = int(s["stratum_px"])
        tot = sum(N.values())
        area_est, var = 0.0, 0.0
        for st in N:
            ys = np.array([1.0 if l["label"] == "green" else 0.0 for s, l in pts if s["stratum"] == st])
            Wh = N[st] / tot
            area_est += Wh * ys.mean()
            if len(ys) > 1:
                var += Wh ** 2 * ys.var(ddof=1) / len(ys)
        px_km2 = B.RES * B.RES / 1e6
        mapped = N["green"] * px_km2
        est = area_est * tot * px_km2
        se = np.sqrt(var) * tot * px_km2
        g = [l["label"] == "green" for s, l in pts if s["stratum"] == "green"]
        e = [l["label"] == "green" for s, l in pts if s["stratum"] == "edge"]
        o = [l["label"] == "green" for s, l in pts if s["stratum"] == "other"]
        rows.append(dict(year=y, points=len(pts), mapped_green_km2=round(mapped, 1),
                         users_accuracy_green_pct=round(100 * np.mean(g), 1),
                         green_found_in_edge_stratum_pct=round(100 * np.mean(e), 1),
                         green_found_in_other_stratum_pct=round(100 * np.mean(o), 1),
                         estimated_green_km2=round(est, 1), ci95_low_km2=round(est - 1.96 * se, 1),
                         ci95_high_km2=round(est + 1.96 * se, 1),
                         unsure=sum(1 for p in lab if int(smp[p]["year"]) == y and lab[p]["label"] == "unsure")))
        print(rows[-1])
    write("eye_accuracy.csv", rows)



def cmd_ghsl(a):
    """GHSL's 1975 built-up layer beside the earliest Landsat (MSS) pictures of the same place: does 1975 look observed?"""
    from PIL import Image, ImageDraw
    from rasterio.enums import Resampling
    import render as R
    cat = B.catalog()
    transform, w, h = B.grid()
    sl = R.crop_px()
    scenes = ["LM01_L1TP_172043_19730913_02_T2", "LM02_L1TP_172043_19750208_02_T2", "LM03_L1TP_172043_19781222_02_T2"]
    region = np.load(B.path("region", "region.npy"))[sl]
    panels = []
    for sid in scenes:
        it = list(cat.search(collections=["landsat-c2-l1"], ids=[sid]).items())[0]
        bands = [B.read(it.assets[b].href, transform, w, h, Resampling.bilinear)[sl].astype("f4") for b in ("nir08", "red", "green")]
        img = []
        for x in bands:  # MSS digital numbers, stretched per band between the 2nd and 98th percentile of land
            v = x[(x > 0) & region]
            lo, hi = np.percentile(v, 2), np.percentile(v, 98)
            img.append(np.clip((x - lo) / (hi - lo), 0, 1))
        panels.append((f"Landsat MSS {sid[17:21]}-{sid[21:23]}-{sid[23:25]} (false colour: red = vegetation)",
                       (np.stack(img, -1) * 255).astype("u1")))
    for e in (1975, 1990):
        b = np.load(B.path("ghsl", f"{e}.npy"))[sl].astype("f4")
        rgb = np.ones(b.shape + (3,), "f4") * 245
        k = np.clip(b * 1.6, 0, 1)[..., None]
        rgb = rgb * (1 - k) + np.array([12, 33, 60], "f4") * k
        panels.append((f"GHSL built-up surface, epoch {e}", rgb.astype("u1")))
    panels.append(("Landsat TM 1990, dry-season median (this repo)", R.true_colour(1990, sl)))
    ims = []
    for title, arr in panels:
        im = Image.fromarray(arr).resize((560, round(arr.shape[0] * 560 / arr.shape[1])), Image.BILINEAR)
        c = Image.new("RGB", (560, im.size[1] + 28), "white"); c.paste(im, (0, 28))
        ImageDraw.Draw(c).text((4, 6), title, font=R.font(15), fill=(12, 33, 60))
        ims.append(c)
    H = ims[0].size[1]
    out = Image.new("RGB", (3 * 560 + 16, 2 * H + 8), "white")
    for i, c in enumerate(ims):
        out.paste(c, ((i % 3) * 568, (i // 3) * (H + 8)))
    out.save(os.path.join(OUT, "ghsl_1975_vs_mss.jpg"), quality=85)
    print("checks/ghsl_1975_vs_mss.jpg")


if __name__ == "__main__":
    globals()["cmd_" + sys.argv[1]](None)
