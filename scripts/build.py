#!/usr/bin/env python3
"""Dubai from space: green area by year (Landsat, 1984 onward) and built-up area by epoch (GHSL, 1975-2030).

Steps
  region     the study region on a 30 m grid (UTM 40N): mainland Dubai emirate plus its waters
  scenes     dry-season Landsat scenes per year -> scenes.csv
  composite  per year: per-pixel median of clear observations (NDVI, MNDWI, true colour), sensors harmonised
  ghsl       GHSL built-up surface per epoch, warped to the same grid
  tables     green_by_year.csv, built_by_epoch.csv, grid_1km_*.csv, threshold_sensitivity.csv

Usage
  python scripts/build.py region
  python scripts/build.py scenes
  python scripts/build.py composite [--years 1984-2026]
  python scripts/build.py ghsl --ghsl-dir <folder with the 12 unzipped GHSL tiles>
  python scripts/build.py tables

Downloads and composites are cached in ./cache (not committed); set FROMSPACE_CACHE to move it.
"""
import argparse, csv, json, math, os, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

warnings.filterwarnings("ignore")
for k, v in {"GDAL_HTTP_TIMEOUT": "90", "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "3",
             "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MULTIRANGE": "YES"}.items():
    os.environ.setdefault(k, v)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.environ.get("FROMSPACE_CACHE", os.path.join(ROOT, "cache"))
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
BOUNDARIES = "https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/ARE/ADM1/geoBoundaries-ARE-ADM1.geojson"

EPSG = 32640            # WGS 84 / UTM zone 40N
RES = 30                # metres, the Landsat grid
SEA_BUFFER_M = 10000    # waters within 10 km of Dubai's land and closer to Dubai than to another emirate
HATTA_LON = 56.0        # parts of the emirate east of this (the Hatta exclave) are left out
SEARCH_BBOX = [54.80, 24.55, 55.85, 25.45]
WRS_PATH = "160"        # rows 042 and 043 cover the region on the same date

FIRST_YEAR, LAST_YEAR = 1984, 2026
SEASON = (5, 10)        # May to October: the dry season, after winter rain has stopped greening the desert
WIDE_SEASON = (4, 11)   # used only when the dry season has fewer than MIN_DATES clear dates
MIN_DATES = 3
MAX_DATES = 10
MAX_CLOUD = 20          # scene cloud cover, percent
OLI_FROM = 2013         # from 2013 only Landsat 8 and 9 (OLI); before, Landsat 4, 5 and 7 (TM, ETM+)

GREEN_NDVI = 0.20       # a pixel is green when its dry-season median NDVI is above this (see METHOD.md, threshold test)
WATER_MNDWI = 0.0       # and not water: median MNDWI above this is water
WATER_MNDWI_OFFSHORE = -0.1
CELL_M = 1000           # the regular grid
CITY_WINDOW_PX = 33     # ~1 km
CITY_MIN_BUILT = 0.05
YEAR_NOTES = {
    1984: "Apr-Nov window, 3 dates",
    1986: "Apr-Nov window, 4 dates",
    2003: "Apr-Nov window, 3 dates; Landsat 7 scan-line gaps from June",
    2024: "after the April 2024 rains: desert shrubs crossed the threshold outside the city",
}

# Harmonisation, step 1: TM/ETM+ surface reflectance -> OLI-equivalent (Roy et al. 2016, Remote Sensing of
# Environment 185, Table 2, OLS), slope and intercept per band. Step 2 (to_oli_ndvi) corrects NDVI further with lines
# fitted on Dubai's own sensor pairs, because step 1 alone leaves a large gap over Dubai (checks/harmonisation.csv).
ROY2016 = {"blue": (0.8474, 0.0003), "green": (0.8483, 0.0088), "red": (0.9047, 0.0061),
           "nir08": (0.8462, 0.0412), "swir16": (0.8937, 0.0254)}
BANDS = ["blue", "green", "red", "nir08", "swir16"]


def years(spec):
    a, _, b = spec.partition("-")
    return list(range(int(a), int(b or a) + 1))


def path(*p):
    q = os.path.join(CACHE, *p)
    os.makedirs(os.path.dirname(q), exist_ok=True)
    return q


# ---------------------------------------------------------------- region and grid
def ll2utm():
    from pyproj import Transformer
    return Transformer.from_crs(4326, EPSG, always_xy=True)


def grid():
    """30 m grid covering the region, origin on whole kilometres so that 1 km cells hold whole rows of pixels' centres."""
    g = json.load(open(path("region", "grid.json")))
    from rasterio.transform import from_origin
    return from_origin(g["x0"], g["y1"], RES, RES), g["w"], g["h"]


def cmd_region(a):
    import urllib.request
    from shapely.geometry import shape, mapping
    from shapely.ops import transform as stransform, unary_union
    from rasterio import features
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    p = path("region", "adm1.geojson")
    if not os.path.exists(p):
        req = urllib.request.Request(BOUNDARIES, headers={"User-Agent": "curl/8"})
        open(p, "wb").write(urllib.request.urlopen(req, timeout=120).read())
    fc = json.load(open(p))
    t = ll2utm()
    dubai, others = [], []
    for f in fc["features"]:
        g = shape(f["geometry"])
        parts = list(getattr(g, "geoms", [g]))
        if f["properties"]["shapeName"] == "Dubai":
            dubai += [q for q in parts if q.centroid.x < HATTA_LON]
        else:
            others += parts
    dubai = stransform(lambda x, y: t.transform(x, y), unary_union(dubai))
    others = stransform(lambda x, y: t.transform(x, y), unary_union(others))
    x0, y0, x1, y1 = dubai.buffer(SEA_BUFFER_M + 2000).bounds
    x0 = math.floor(x0 / 1000) * 1000; y0 = math.floor(y0 / 1000) * 1000
    x1 = math.ceil(x1 / 1000) * 1000; y1 = math.ceil(y1 / 1000) * 1000
    w, h = int((x1 - x0) / RES), int((y1 - y0) / RES)
    tr = from_origin(x0, y1, RES, RES)
    in_d = features.rasterize([(mapping(dubai), 1)], (h, w), transform=tr).astype(bool)
    in_o = features.rasterize([(mapping(others), 1)], (h, w), transform=tr).astype(bool)
    dd = ndi.distance_transform_edt(~in_d) * RES
    do = ndi.distance_transform_edt(~in_o) * RES
    region = in_d | (~in_o & (dd <= SEA_BUFFER_M) & (dd < do))
    np.save(path("region", "region.npy"), region)
    np.save(path("region", "in_boundary.npy"), in_d)
    json.dump(dict(x0=x0, y1=y1, w=w, h=h, epsg=EPSG, res=RES), open(path("region", "grid.json"), "w"))
    print(f"grid {w}x{h}, region {region.sum() * RES * RES / 1e6:.0f} km2, inside the 2017 boundary {in_d.sum() * RES * RES / 1e6:.0f} km2")


# ---------------------------------------------------------------- scenes
def catalog():
    from pystac_client import Client
    import planetary_computer as pc
    return Client.open(STAC, modifier=pc.sign_inplace)


def sensor_ok(year, platform):
    oli = platform in ("landsat-8", "landsat-9")
    return oli if year >= OLI_FROM else not oli


def cmd_scenes(a):
    cat = catalog()
    rows = []
    for y in years(a.years):
        items = list(cat.search(collections=["landsat-c2-l2"], bbox=SEARCH_BBOX,
                                datetime=f"{y}-01-01/{y}-12-31",
                                query={"eo:cloud_cover": {"lt": MAX_CLOUD}}).items())
        items = [i for i in items if i.properties.get("landsat:wrs_path") == WRS_PATH
                 and sensor_ok(y, i.properties["platform"])]
        by_date = {}
        for i in items:
            by_date.setdefault(i.properties["datetime"][:10], []).append(i)

        def pick(m0, m1):
            ds = [d for d in by_date if m0 <= int(d[5:7]) <= m1]
            return sorted(ds, key=lambda d: np.mean([i.properties["eo:cloud_cover"] for i in by_date[d]]))

        window = "May-Oct"
        ds = pick(*SEASON)
        if len(ds) < MIN_DATES:
            ds, window = pick(*WIDE_SEASON), "Apr-Nov"
        ds = sorted(ds[:MAX_DATES])
        for d in ds:
            for i in sorted(by_date[d], key=lambda i: i.id):
                rows.append(dict(year=y, window=window, date=d, scene_id=i.id, platform=i.properties["platform"],
                                 wrs_row=i.properties.get("landsat:wrs_row"),
                                 cloud_cover=round(i.properties["eo:cloud_cover"], 2)))
        print(y, window, len(ds), "dates", flush=True)
    with open(os.path.join(ROOT, "scenes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["year", "window", "date", "scene_id", "platform", "wrs_row", "cloud_cover"])
        w.writeheader(); w.writerows(rows)


def scene_rows():
    return list(csv.DictReader(open(os.path.join(ROOT, "scenes.csv"))))


# ---------------------------------------------------------------- per-scene reflectance
def read(href, transform, w, h, resampling):
    import rasterio
    from rasterio.vrt import WarpedVRT
    import planetary_computer as pc
    for attempt in range(5):
        try:
            with rasterio.open(pc.sign(href)) as src:
                with WarpedVRT(src, crs=f"EPSG:{EPSG}", transform=transform, width=w, height=h,
                               resampling=resampling, nodata=0) as v:
                    return v.read(1)
        except Exception:
            if attempt == 4:
                raise
            time.sleep(4 * (attempt + 1))


def harmonise(band, sr, platform):
    """Surface reflectance of TM/ETM+ to the OLI scale; OLI unchanged."""
    if platform in ("landsat-8", "landsat-9"):
        return sr
    s, i = ROY2016[band]
    return s * sr + i


def read_date(items, harmonised=True):
    """One acquisition date (one or two WRS rows) -> dict of band -> float32 SR (nan where not clear)."""
    from rasterio.enums import Resampling
    transform, w, h = grid()
    out = {b: np.full((h, w), np.nan, "f4") for b in BANDS}
    for it in items:
        names = ["qa_pixel"] + BANDS
        with ThreadPoolExecutor(len(names)) as ex:
            arrs = dict(zip(names, ex.map(lambda b: read(it.assets[b].href, transform, w, h, Resampling.nearest), names)))
        qa = arrs["qa_pixel"]
        # clear: not fill, dilated cloud, cirrus, cloud or cloud shadow
        clear = (qa != 0) & ((qa & 0b11111) == 0)
        for b in BANDS:
            dn = arrs[b]
            ok = clear & (dn > 0) & np.isnan(out[b])
            sr = dn.astype("f4") * 0.0000275 - 0.2
            if harmonised:
                sr = harmonise(b, sr, it.properties["platform"])
            out[b][ok] = sr[ok]
    allok = np.ones((h, w), bool)
    for b in BANDS:
        allok &= ~np.isnan(out[b])
    for b in BANDS:
        out[b][~allok] = np.nan
    # reflectance outside 0..1 (saturation, bad retrieval) is not a clear observation
    bad = np.zeros((h, w), bool)
    for b in BANDS:
        bad |= (out[b] < -0.01) | (out[b] > 1.0)
    for b in BANDS:
        out[b][bad] = np.nan
    return out


_FIT = None


def to_oli_ndvi(ndvi, platform):
    """Second step of the harmonisation: NDVI of TM and ETM+ (already Roy-transformed) onto the OLI scale with the lines
    fitted on Dubai's own sensor pairs (checks/harmonisation_fit.json, made by scripts/harmonise_check.py)."""
    global _FIT
    if platform in ("landsat-8", "landsat-9"):
        return ndvi
    if _FIT is None:
        _FIT = json.load(open(os.path.join(ROOT, "checks", "harmonisation_fit.json")))
    f = _FIT["etm_to_oli"] if platform == "landsat-7" else _FIT["tm_to_oli"]
    return (f["slope"] * ndvi + f["intercept"]).astype("f4")


def indices(d):
    with np.errstate(all="ignore"):
        ndvi = (d["nir08"] - d["red"]) / (d["nir08"] + d["red"])
        mndwi = (d["green"] - d["swir16"]) / (d["green"] + d["swir16"])
    return ndvi.astype("f4"), mndwi.astype("f4")


def items_for(ids):
    cat = catalog()
    out = []
    for k in range(0, len(ids), 50):
        out += list(cat.search(collections=["landsat-c2-l2"], ids=ids[k:k + 50]).items())
    return {i.id: i for i in out}


def composite_year(year, rows, harmonised=True, tag=""):
    rs = [r for r in rows if int(r["year"]) == year]
    if not rs:
        return None
    its = items_for([r["scene_id"] for r in rs])
    dates = sorted({r["date"] for r in rs})
    groups = [[its[r["scene_id"]] for r in rs if r["date"] == d and r["scene_id"] in its] for d in dates]

    def one(g):
        d = read_date(g, harmonised)
        ndvi, mndwi = indices(d)
        if harmonised:
            ndvi = to_oli_ndvi(ndvi, g[0].properties["platform"])
        return ndvi, mndwi, np.stack([d["red"], d["green"], d["blue"]]).astype("f2")

    with ThreadPoolExecutor(min(5, len(groups))) as ex:
        res = list(ex.map(one, groups))
    ndvi = np.stack([r[0] for r in res]); mndwi = np.stack([r[1] for r in res])
    nobs = (~np.isnan(ndvi)).sum(0).astype("u1")
    rgb = np.nanmedian(np.stack([r[2] for r in res]).astype("f4"), 0)
    out = dict(ndvi=q8(np.nanmedian(ndvi, 0), NDVI_SCALE), mndwi=q8(np.nanmedian(mndwi, 0), NDVI_SCALE), nobs=nobs,
               dates=np.array(dates))
    np.savez_compressed(path("years", f"{year}{tag}.npz"), **out)
    save_rgb(rgb, path("years", f"{year}{tag}.rgb.jpg"))
    return out


NDVI_SCALE = 200  # NDVI and MNDWI are stored as int8 in steps of 0.005 (-128 = never seen clear); +-0.635 is the cap


def q8(a, scale):
    return np.where(np.isnan(a), -128, np.clip(np.round(a * scale), -127, 127)).astype("i1")


def dq8(a, scale=NDVI_SCALE):
    return np.where(a == -128, np.nan, a.astype("f4") / scale)


def save_rgb(rgb, p):
    """True-colour median as a JPEG, reflectance 0..0.5 mapped to 0..255 (linear)."""
    from PIL import Image
    a = np.where(np.isnan(rgb), 0, np.clip(rgb / 0.5 * 255, 0, 255)).astype("u1")
    Image.fromarray(np.moveaxis(a, 0, 2)).save(p, quality=92)


def cmd_composite(a):
    rows = scene_rows()
    for y in years(a.years):
        p = path("years", f"{y}.npz")
        if os.path.exists(p) and not a.force:
            continue
        t0 = time.time()
        out = composite_year(y, rows)
        if out is None:
            print(y, "no scenes"); continue
        region = np.load(path("region", "region.npy"))
        seen = (out["nobs"] > 0)[region].mean()
        print(f"{y}: {len(out['dates'])} dates, {seen:.1%} of region seen clear, {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- GHSL
GHSL_EPOCHS = list(range(1975, 2031, 5))
GHSL_ANCHORS = {1975, 1990, 2000}       # epochs that coincide with an observed image collection (1975, 1990, 2000)
GHSL_PROJECTED = {2025, 2030}           # extrapolated by GHSL beyond its last observation (2018)


GHSL_NOTES = {
    1975: "includes ~10 km2 at Jebel Ali port and town, built 1977-79 (desert in Landsat MSS 1973); order of magnitude only",
    1980: "interpolated from the 1975 layer, so it carries the same Jebel Ali excess",
    1985: "interpolated from the 1975 layer, so it carries the same Jebel Ali excess",
}


def ghsl_kind(e):
    return "observed" if e in GHSL_ANCHORS else ("projected" if e in GHSL_PROJECTED else "interpolated")


def cmd_ghsl(a):
    import glob, rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.enums import Resampling
    transform, w, h = grid()
    for e in GHSL_EPOCHS:
        f = glob.glob(os.path.join(a.ghsl_dir, f"**/GHS_BUILT_S_E{e}_GLOBE_R2023A_54009_100_V1_0_*.tif"), recursive=True)
        assert f, f"GHSL epoch {e} not found in {a.ghsl_dir}"
        with rasterio.open(f[0]) as src:
            # each 100 m Mollweide cell holds built-up square metres out of 10,000 (equal-area grid);
            # as a fraction, nearest-neighbour onto 30 m pixels keeps totals unbiased
            with WarpedVRT(src, crs=f"EPSG:{EPSG}", transform=transform, width=w, height=h,
                           resampling=Resampling.nearest, src_nodata=65535, nodata=65535) as v:
                b = v.read(1).astype("f4")
        b[b == 65535] = 0
        np.save(path("ghsl", f"{e}.npy"), (b / 10000.0).astype("f2"))
        print(e, ghsl_kind(e), flush=True)


# ---------------------------------------------------------------- tables
def load_year(y):
    p = path("years", f"{y}.npz")
    return np.load(p) if os.path.exists(p) else None


_INB = None


def _in_boundary():
    global _INB
    if _INB is None:
        _INB = np.load(path("region", "in_boundary.npy"))
    return _INB


def classify(z, prev=None, thr=GREEN_NDVI):
    """green, water, seen masks for one year's composite; pixels never seen clear take last year's class."""
    ndvi = dq8(z["ndvi"]); mndwi = dq8(z["mndwi"])
    seen = z["nobs"] > 0
    water = mndwi > WATER_MNDWI
    # offshore (outside the 2017 land boundary), turbid or algal sea can read slightly below 0; island gardens sit
    # near -0.3 like gardens on land, so offshore the water line is drawn at -0.1
    water |= ~_in_boundary() & (mndwi > WATER_MNDWI_OFFSHORE)
    green = (ndvi > thr) & ~water
    if prev is not None:
        green = np.where(seen, green, prev[0]); water = np.where(seen, water, prev[1])
    return green, water, seen


def cells(transform, w, h):
    """1 km cell index of every 30 m pixel (by pixel centre) and the cell ids."""
    x0, y1 = transform.c, transform.f
    cx = ((np.arange(w) + 0.5) * RES // CELL_M).astype(int)
    cy = ((np.arange(h) + 0.5) * RES // CELL_M).astype(int)
    nx = cx.max() + 1
    idx = cy[:, None] * nx + cx[None, :]
    return idx, nx, cy.max() + 1


def cell_id(i, nx, transform):
    cx, cy = i % nx, i // nx
    e = int(transform.c / 1000) + cx
    n = int(transform.f / 1000) - cy - 1
    return f"E{e}N{n}"


def cmd_tables(a):
    from pyproj import Transformer
    transform, w, h = grid()
    region = np.load(path("region", "region.npy"))
    in_b = np.load(path("region", "in_boundary.npy"))
    px_km2 = RES * RES / 1e6
    rows_scn = scene_rows()
    idx, nx, ny = cells(transform, w, h)
    ncell = nx * ny
    reg_cell = np.bincount(idx[region], minlength=ncell)

    # ---- a fixed city footprint, to split green into the city's and the rest (farms, desert shrubs after rain):
    # 30 m pixels whose surrounding ~1 km has at least 5% built-up surface in GHSL's 2020 epoch
    from scipy import ndimage as ndi
    b20 = np.load(path("ghsl", "2020.npy")).astype("f4")
    city = (ndi.uniform_filter(b20, size=CITY_WINDOW_PX) >= CITY_MIN_BUILT) & region
    np.save(path("region", "city2020.npy"), city)

    # ---- green by year
    out, grid_green, prev, sens = [], {}, None, []
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        z = load_year(y)
        if z is None:
            continue
        green, water, seen = classify(z, prev)
        prev = (green, water)
        land = region & ~water
        rs = [r for r in rows_scn if int(r["year"]) == y]
        nobs = z["nobs"][region]
        out.append(dict(year=y, green_km2=round(green[region].sum() * px_km2, 2),
                        green_in_city_km2=round((green & city).sum() * px_km2, 2),
                        green_outside_city_km2=round((green & region & ~city).sum() * px_km2, 2),
                        land_km2=round(land.sum() * px_km2, 1),
                        green_share_of_land_pct=round(100 * green[region].sum() / land.sum(), 2),
                        water_km2=round((water & region).sum() * px_km2, 1),
                        dates=len({r['date'] for r in rs}), window=rs[0]["window"],
                        sensors="+".join(sorted({r["platform"].replace("landsat-", "L") for r in rs})),
                        median_clear_obs=int(np.median(nobs)),
                        unseen_pct=round(100 * (nobs == 0).mean(), 2),
                        filled_from_previous_year_pct=round(100 * ((nobs == 0).mean() if y > FIRST_YEAR else 0), 2)))
        grid_green[y] = np.bincount(idx[region & green], minlength=ncell) * RES * RES / 1e4  # hectares
        ndvi = dq8(z["ndvi"])
        row = dict(year=y)
        for thr in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
            g = (ndvi > thr) & ~water & region
            row[f"ndvi_gt_{thr:.2f}_km2"] = round(g.sum() * px_km2, 2)
        sens.append(row)
        print(y, out[-1]["green_km2"], flush=True)
    # three-year centred mean (two-year at the ends and next to the gap of 1985): single years move by about 10%
    # with haze and with how the vegetation fared that season, see METHOD.md
    byy = {r["year"]: r for r in out}
    for r in out:
        vals = [byy[k]["green_km2"] for k in (r["year"] - 1, r["year"], r["year"] + 1) if k in byy]
        r["green_km2_3yr_mean"] = round(sum(vals) / len(vals), 1)
        r["note"] = YEAR_NOTES.get(r["year"], "")
    write_csv("green_by_year.csv", out)
    write_csv("threshold_sensitivity.csv", sens)

    # ---- built-up by GHSL epoch
    bout, grid_built = [], {}
    for e in GHSL_EPOCHS:
        b = np.load(path("ghsl", f"{e}.npy")).astype("f4")
        bout.append(dict(epoch=e, kind=ghsl_kind(e), built_km2=round(float(b[region].sum() * px_km2), 2),
                         built_inside_2017_boundary_km2=round(float(b[in_b].sum() * px_km2), 2),
                         note=GHSL_NOTES.get(e, "")))
        grid_built[e] = np.bincount(idx[region], weights=b[region], minlength=ncell) * RES * RES / 1e4
    write_csv("built_by_epoch.csv", bout)

    # ---- the 1 km grid: every cell with any part in the region
    t = Transformer.from_crs(EPSG, 4326, always_xy=True)
    keep = np.nonzero(reg_cell)[0]
    gy = sorted(grid_green); gyb = GHSL_EPOCHS
    rows_g, rows_b, cells_out = [], [], []
    for i in keep:
        cid = cell_id(i, nx, transform)
        cx, cy = i % nx, i // nx
        lon, lat = t.transform(transform.c + (cx + 0.5) * CELL_M, transform.f - (cy + 0.5) * CELL_M)
        cells_out.append(dict(cell=cid, lon=round(lon, 5), lat=round(lat, 5),
                              region_ha=round(reg_cell[i] * RES * RES / 1e4, 2)))
        rows_g.append(dict(cell=cid, **{str(y): round(float(grid_green[y][i]), 2) for y in gy}))
        rows_b.append(dict(cell=cid, **{str(e): round(float(grid_built[e][i]), 2) for e in gyb}))
    write_csv("grid/cells.csv", cells_out)
    write_csv("grid/green_ha_by_year.csv", rows_g)
    write_csv("grid/built_ha_by_epoch.csv", rows_b)


def write_csv(name, rows):
    p = os.path.join(ROOT, "data", name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["region", "scenes", "composite", "ghsl", "tables"])
    ap.add_argument("--years", default=f"{FIRST_YEAR}-{LAST_YEAR}")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ghsl-dir", default=os.path.join(CACHE, "ghsl_tiles"))
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
