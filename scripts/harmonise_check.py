#!/usr/bin/env python3
"""Cross-calibrate Landsat sensors over Dubai, and test the result on years not used to fit it.

Why: the published TM/ETM+ -> OLI transform (Roy et al. 2016) is a global average. Over Dubai it leaves OLI seeing
far more pixels above a green threshold than ETM+ does in the same season, because Dubai's green is mostly small,
mixed 30 m pixels just above any threshold. So each sensor's NDVI (after the Roy transform) is mapped onto the OLI
scale with a line fitted here, on Dubai's own pixels, by matching the upper tail of the NDVI distribution (Q-Q,
95th to 99.9th percentile, where green thresholds cut) on the same pixels in years when both sensors flew:

  TM  (Landsat 5)    -> ETM+ : 2000, 2001, 2002, 2008, 2009 (1999 tested only: one Landsat 7 date)
  ETM+ (Landsat 7)   -> OLI  : 2013, 2014, 2015, 2016 (Landsat 7's orbit drifted later)
  OLI-2 (Landsat 9)  vs OLI  : 2022, checked only (no mapping is applied)
Each year is also tested with a fit made without it (leave one year out).

  python scripts/harmonise_check.py fetch   # per-sensor dry-season NDVI medians, cached (network)
  python scripts/harmonise_check.py fit     # fits -> checks/harmonisation_fit.json, tests -> checks/harmonisation.csv
"""
import csv, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import build as B

RUNS = [(1999, "landsat-5"), (1999, "landsat-7"), (2000, "landsat-5"), (2000, "landsat-7"),
        (2001, "landsat-5"), (2001, "landsat-7"), (2002, "landsat-5"), (2002, "landsat-7"),
        (2008, "landsat-5"), (2008, "landsat-7"), (2009, "landsat-5"), (2009, "landsat-7"),
        (2013, "landsat-7"), (2013, "landsat-8"), (2014, "landsat-7"), (2014, "landsat-8"),
        (2015, "landsat-7"), (2015, "landsat-8"), (2016, "landsat-7"), (2016, "landsat-8"),
        (2022, "landsat-8"), (2022, "landsat-9")]
# Sensor pairs flown in the same dry season. The mapping of each pair is fitted on all its years pooled; every year is
# also tested with a fit made without it (leave one year out), which is the error reported in METHOD.md.
PAIRS = {"tm_to_etm": ("landsat-5", "landsat-7", [2000, 2001, 2002, 2008, 2009]),
         "etm_to_oli": ("landsat-7", "landsat-8", [2013, 2014, 2015, 2016])}
EXTRA_TESTS = [(1999, "landsat-5", "landsat-7"), (2022, "landsat-8", "landsat-9")]  # 1999: one L7 date; 2022: OLI-2
THRS = (0.15, 0.20, 0.25, 0.30)
N_DATES = 8
Q = np.arange(95.0, 99.95, 0.05)  # quantiles used for the fit: the upper tail, where the green thresholds cut (sand is below)


def cached(year, platform):
    return B.path("calib", f"{year}_{platform}.npz")


def fetch_one(year, platform):
    if os.path.exists(cached(year, platform)):
        return
    cat = B.catalog()
    items = [i for i in cat.search(collections=["landsat-c2-l2"], bbox=B.SEARCH_BBOX,
                                   datetime=f"{year}-{B.SEASON[0]:02d}-01/{year}-{B.SEASON[1]:02d}-31",
                                   query={"eo:cloud_cover": {"lt": B.MAX_CLOUD}}).items()
             if i.properties.get("landsat:wrs_path") == B.WRS_PATH and i.properties["platform"] == platform]
    by = {}
    for i in items:
        by.setdefault(i.properties["datetime"][:10], []).append(i)
    dates = sorted(sorted(by, key=lambda d: np.mean([i.properties["eo:cloud_cover"] for i in by[d]]))[:N_DATES])

    def one(d):
        return B.indices(B.read_date(by[d], harmonised=True))  # Roy-transformed for TM/ETM+, unchanged for OLI

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, dates))
    nd = np.nanmedian(np.stack([r[0] for r in res]), 0)
    mw = np.nanmedian(np.stack([r[1] for r in res]), 0)
    np.savez_compressed(cached(year, platform), ndvi=B.q8(nd, B.NDVI_SCALE), mndwi=B.q8(mw, B.NDVI_SCALE),
                        dates=np.array(dates), ids=np.array([i.id for d in dates for i in by[d]]))
    print(year, platform, len(dates), "dates", flush=True)


def cmd_fetch():
    for y, p in RUNS:
        fetch_one(y, p)


def pair(year, pa, pb):
    region = np.load(B.path("region", "region.npy"))
    a = np.load(cached(year, pa)); b = np.load(cached(year, pb))
    na, nb = B.dq8(a["ndvi"]), B.dq8(b["ndvi"])
    wa, wb = B.dq8(a["mndwi"]), B.dq8(b["mndwi"])
    both = region & ~np.isnan(na) & ~np.isnan(nb) & ~(wa > 0) & ~(wb > 0)
    return na[both], nb[both], len(a["dates"]), len(b["dates"])


def qq_fit(years, pa, pb):
    qx, qy = [], []
    for y in years:
        x, yy, _, _ = pair(y, pa, pb)
        qx.append(np.percentile(x, Q)); qy.append(np.percentile(yy, Q))
    qx, qy = np.concatenate(qx), np.concatenate(qy)
    slope, icpt = np.polyfit(qx, qy, 1)
    return float(slope), float(icpt)


def test_row(y, pa, pb, version, fit):
    x, yy, da, db = pair(y, pa, pb)
    xa = x if fit is None else fit[0] * x + fit[1]
    row = dict(year=y, sensor_a=pa, sensor_b=pb, version=version, dates_a=da, dates_b=db, pixels=x.size)
    for th in THRS:
        ga, gb = (xa > th).sum() * 900 / 1e6, (yy > th).sum() * 900 / 1e6
        row[f"green_a_km2_{th:.2f}"] = round(float(ga), 2)
        row[f"green_b_km2_{th:.2f}"] = round(float(gb), 2)
        row[f"b_minus_a_pct_{th:.2f}"] = round(float(100 * (gb - ga) / ga), 1)
    print(y, pa[-1], pb[-1], version, " ".join(f"{th}:{row[f'b_minus_a_pct_{th:.2f}']}%" for th in THRS), flush=True)
    return row


def cmd_fit():
    fits, rows = {}, []
    for name, (pa, pb, ys) in PAIRS.items():
        ys = [y for y in ys if os.path.exists(cached(y, pa)) and os.path.exists(cached(y, pb))]
        s, i = qq_fit(ys, pa, pb)
        fits[name] = dict(slope=round(s, 4), intercept=round(i, 4), sensor_from=pa, sensor_to=pb, fitted_on=ys,
                          quantiles="95.0-99.9")
        for y in ys:
            rows.append(test_row(y, pa, pb, "roy2016 only", None))
            others = [v for v in ys if v != y]
            rows.append(test_row(y, pa, pb, "roy2016 + Dubai fit without this year", qq_fit(others, pa, pb)))
    t, e = fits["tm_to_etm"], fits["etm_to_oli"]
    fits["tm_to_oli"] = dict(slope=round(e["slope"] * t["slope"], 4),
                             intercept=round(e["slope"] * t["intercept"] + e["intercept"], 4), note="tm_to_etm then etm_to_oli")
    for y, pa, pb in EXTRA_TESTS:
        if os.path.exists(cached(y, pa)) and os.path.exists(cached(y, pb)):
            f = fits["tm_to_etm"] if pa == "landsat-5" else None
            rows.append(test_row(y, pa, pb, "roy2016 only", None))
            if f:
                rows.append(test_row(y, pa, pb, "roy2016 + Dubai fit", (f["slope"], f["intercept"])))
    json.dump(fits, open(os.path.join(B.ROOT, "checks", "harmonisation_fit.json"), "w"), indent=1)
    print(json.dumps(fits, indent=1))
    keys = list(rows[0].keys())
    with open(os.path.join(B.ROOT, "checks", "harmonisation.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    {"fetch": cmd_fetch, "fit": cmd_fit}[sys.argv[1]]()
