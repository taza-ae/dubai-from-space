# Method

Everything here is rebuilt by the scripts in `scripts/` from public satellite data. Nothing is hand-edited.

## 1. The region and the grid

- **Region:** the mainland Dubai emirate plus its waters. The land boundary is the 2017 emirate outline in
  geoBoundaries (`ARE-ADM1`, from OpenStreetMap, ODbL). The Hatta exclave is left out. Waters within 10 km of
  Dubai's land are added when they are closer to Dubai than to another emirate, so islands built after 2017 are
  inside. Total 5,033 km², of which 3,872 km² inside the 2017 land boundary.
- **Pixels:** 30 m, WGS 84 / UTM zone 40N (EPSG:32640), origin on whole kilometres.
- **Grid:** 1 km squares of the same projection. Cell id `E{km east}N{km north}` (UTM 40N), so `E330N2786` is the
  square from 330 to 331 km east and 2,786 to 2,787 km north. `data/grid/cells.csv` gives each centre in lon/lat and
  how much of the square lies in the region. Each 30 m pixel belongs to the square that holds its centre. Since 1,000 m is not a whole number of 30 m
  pixels, a square holds 33 or 34 pixels a side, so a full square counts 98.0–104.0 ha (`region_ha`); the grid sums
  to the regional totals exactly.
- No community, district or building outlines are used or published.

## 2. Green area, every year since 1984

### Scenes
- Landsat Collection 2 Level-2 surface reflectance (USGS), read as cloud-optimised files from Microsoft Planetary
  Computer. WRS-2 path 160, rows 042 and 043 (the same overpass covers the region).
- **Same season every year:** the dry season, May to October. Winter rain can green the desert for a few weeks; by May
  it has stopped. When a year has fewer than 3 clear dates in May–October the window widens to April–November. That
  happened in 1984, 1986 and 2003.
- Scene cloud cover under 20%, up to the 10 clearest dates of the window. 1985 has no usable scene: no figure.
- Sensors: Landsat 4 and 5 (TM) and Landsat 7 (ETM+) to 2012; from 2013 only Landsat 8 and 9 (OLI). Landsat 7's orbit
  drifted after 2017, and its scan-line corrector failed on 31 May 2003, leaving striped gaps; the per-pixel median of
  several dates fills them.
- Every scene used is listed in `scenes.csv` (year, window, date, scene id, platform, row, cloud cover).

### Per pixel
1. Clear observation: QA_PIXEL bits 0–4 all zero (not fill, dilated cloud, cirrus, cloud or cloud shadow) and every
   reflectance between −0.01 and 1.
2. Bands to the OLI scale (see 3).
3. NDVI = (NIR − red) / (NIR + red) and MNDWI = (green − SWIR1) / (green + SWIR1) for each clear date.
4. The year's value is the **median** over the clear dates. In every year at least 99.96% of the region had a clear
   date; the few pixels with none keep the previous year's class (`unseen_pct`, `filled_from_previous_year_pct`).
5. **Water:** median MNDWI above 0. Offshore (outside the 2017 land boundary) above −0.1, because turbid or algal sea
   can read slightly below 0 (it did in 2018); gardens on the islands sit near −0.3 like gardens on land.
6. **Green:** median NDVI above **0.20**, and not water.
7. Area = pixels × 900 m².

## 3. Harmonising the sensors

The sensors see red and near-infrared through different filters, so the same garden gives a different NDVI on
Landsat 5, 7 and 8. Two steps:

1. **Published transform** (Roy et al. 2016, Table 2, OLS) takes TM and ETM+ surface reflectance to the OLI scale,
   band by band.
2. **Dubai's own correction.** Step 1 alone is not enough here. In years when two sensors flew, we built each
   sensor's dry-season median on the same pixels and compared the area above each threshold
   (`scripts/harmonise_check.py`, results in `checks/harmonisation.csv`):

   | Pair | Years | Area above NDVI 0.20, second sensor vs first, Roy only | after Dubai's correction (leave one year out) |
   |---|---|---|---|
   | Landsat 7 → 8 | 2013, 2014, 2015, 2016 | +53%, +43%, +37%, +52% | −2%, −5%, −9%, −3% |
   | Landsat 5 → 7 | 2000, 2001, 2002, 2008, 2009 | +24%, +4%, −1%, −7%, +8% | none needed (fit = identity) |
   | Landsat 8 → 9 | 2022 | +6% | none applied |

   Landsat 8 sees far more green than Landsat 7 because Dubai's green is mostly small parcels mixed into 30 m pixels
   just above any threshold, where a small shift in NDVI moves a lot of area. The correction is a straight line on
   NDVI, fitted by matching the upper tail of the two distributions (95th to 99.9th percentile, where the green
   thresholds cut) on pixels both sensors saw clear, all years of the pair pooled:

   - ETM+ → OLI: NDVI_OLI = 1.338 × NDVI_ETM+ − 0.026 (fitted on 2013–2016)
   - TM → ETM+: slope 1.005, intercept 0.0005: no correction in practice; TM uses the ETM+ → OLI line.
   - The coefficients are in `checks/harmonisation_fit.json`, and are applied per date, before the median, so years
     that mix Landsat 5 and 7 are handled.

   Leave-one-year-out errors at NDVI 0.20 stay within ±9% for Landsat 7/8. For Landsat 5/7 four of five years agree
   within ±8%; 2000 is +24% (Landsat 7 had five dates that summer). These are the size of the steps that remain at
   the sensor changes (1999, 2013): treat a jump of under 10% at those years as noise.

## 4. Is 0.20 the right threshold for a desert?

- **Bare sand stays out.** Six 3 × 3 km boxes of open dunes (`checks/desert_boxes.jpg`, one row every five years).
  Roads, compounds and farms reached parts of three boxes after about 2015, so pixels within 300 m of anything GHSL
  counts as built by 2030 are left out of the test (52,776 pixels remain). Median NDVI 0.08–0.12, 99.9th percentile
  0.09–0.16, share above 0.20 nil in every year except 2024 and 2025 (0.006% and 0.008%, after the April 2024 rains)
  (`checks/desert_ndvi.csv`). At 0.15 up to 0.15% of sand would count after rain, which over 3,800 km² of desert is
  several km²; at 0.10 most of the desert would.
- **Desert plants after rain do come in.** Gravel plains and inter-dune hollows hold shrubs and ghaf trees that green
  after a wet winter or spring. After the April 2024 storm, green outside the city rose by about 30 km² in one
  season while the dunes stayed bare. These are real plants, not noise, but they are not gardens: the table splits
  green inside and outside the city (see 5), and 2024 is marked.
- **Sensitivity:** `data/threshold_sensitivity.csv` gives the area at 0.15, 0.20, 0.25, 0.30, 0.35 and 0.40 for every
  year, so anyone can use another line.

## 5. Inside and outside the city
The city footprint is fixed: 30 m pixels whose surrounding ~1 km (33 × 33 pixels) has at least 5% built-up surface in
GHSL's 2020 epoch. Green inside it is parks, gardens, golf courses, street trees and verges; green outside is farms,
plantations, the Al Marmoom and Al Qudra planted areas and desert shrubs. A fixed footprint means the inside series
also counts the desert that became city after 1984 (it had no green then).

## 6. What "green area" means here
A 30 m pixel counts whole when its median NDVI is above 0.20. A pixel with a few trees and a lawn among villas can pass;
a single row of palms along a road usually does not. So this is **area of pixels where vegetation dominates enough to
be seen from 30 m**, not tree canopy. Products with other definitions give other numbers for the same place
(`checks/external_landcover.csv`):

| Product | Year | Its vegetation classes, km² | This repo, km² |
|---|---|---|---|
| ESA WorldCover v100 | 2020 | 48.6 (trees, grass, crops, mangroves) | 166 |
| ESA WorldCover v200 | 2021 | 75.4 | 142 |
| Impact Observatory v02 | 2017–2023 | 20–26 (trees, crops, flooded vegetation; parks fall in "rangeland") | 127–182 |

The two WorldCover versions differ by 55% between consecutive years, which is a change of algorithm, not of Dubai.
That is why this repo builds its own series with one method for 40 years instead of joining products. This repo's
area is about two to three and a half times WorldCover's because a 30 m pixel of villa gardens, verges or sparse farm
trees passes 0.20 while a 10 m classifier calls most of it "built-up" or "bare"; see the eye check (8) for what that
green is.

## 7. Built-up surface by epoch (GHSL)

- GHS-BUILT-S R2023A (European Commission, Joint Research Centre), total built-up surface, 100 m Mollweide tiles
  (R6_C24), 12 epochs 1975–2030, CC BY 4.0. Each 100 m cell holds the square metres covered by buildings.
- Warped by nearest neighbour onto the 30 m grid as a fraction of the cell (unbiased for totals), then summed over the
  region and the 1 km squares.
- **Observed and modelled epochs are kept apart** (`kind` column): GHSL's inputs are Landsat collections for 1975,
  1990, 2000 and 2014 and a Sentinel-2 composite for 2018. The published 5-year epochs **1975, 1990, 2000** sit on an
  observed collection (`observed`); 1980, 1985, 1995, 2005, 2010, 2015 and 2020 are interpolated by GHSL's model
  (`interpolated`); 2025 and 2030 are GHSL's projections (`projected`), not measurements.
- **1975 is weak for Dubai.** GHSL's 1975 layer already shows Jebel Ali port and its industrial area, which were built
  in 1977–79. Compare `checks/ghsl_1975_vs_mss.jpg`, which sets it beside Landsat MSS pictures of 1973, 1975 and 1978.
  The 1975 collection behind GHSL was sparse and coarse (MSS, 60 m), and GHSL's model fills it. Use 1975 for the
  order of magnitude only.
- Built-up surface is ground under roofs, not the urban area: roads, car parks, yards and parks are not in it.

## 8. The eye check and the error range

`scripts/checks.py sample` draws stratified random points in four years (1990, 2005, 2015, 2020): 25 in mapped green,
25 in a 150 m ring around mapped green (where misses would be), 10 elsewhere. Chips of the true-colour composite (and,
for 2020, of a 10 m Sentinel-2 scene) are shown without the map's answer; each point was labelled green or not by eye.
`scripts/checks.py score` turns the labels into user's accuracy and a stratified estimate of green area with a 95%
interval (Olofsson et al. 2014). Results: `checks/eye_accuracy.csv`, summarised in the README.

**Results** (`checks/eye_accuracy.csv`, 240 points, 55 marked unsure and left out):

| Year | Reference seen | Mapped green, km² | Mapped green confirmed by eye | Estimate, km² (95% interval) |
|---|---|---:|---:|---:|
| 1990 | Landsat 5, 30 m | 34.7 | 36% | 12 (3–21) |
| 2005 | Landsat 7, 30 m | 76.1 | 59% | 45 (26–63) |
| 2015 | Landsat 8, 30 m | 118.8 | 67% | 79 (53–106) |
| 2020 | Sentinel-2, 10 m | 165.6 | 100% | 237 (160–313) |

How to read it:

- **With a sharper picture the map is right, and errs low.** In 2020, with 10 m Sentinel-2 beside each chip, every
  mapped green point that could be decided was vegetation, and 3 of the 21 decided points in the ring around green were green
  too. The map misses thin strips (single tree rows, verges) more than it invents green.
- **With only the 30 m picture the eye cannot confirm the faint green.** Points labelled "not green" in 1990–2015
  have a median NDVI of 0.22–0.24, just above the line; points labelled green have 0.34–0.40. At 30 m a pixel of
  sparse garden among roofs looks beige to the eye. So the early-year estimates are a lower bound on what is there,
  not proof that the map is too high.
- **The error range used in the README** is therefore the threshold band, not one point estimate: the strict area
  (NDVI > 0.30, the green the eye confirms at 30 m) to the mapped area (> 0.20). Both are in
  `data/threshold_sensitivity.csv`. The growth multiple between 1987–89 and 2021–23 is 4.9× to 5.7× at every
  threshold from 0.15 to 0.35, so the headline does not depend on the line.
- One labeller, the author, did all 240 points. A second, independent labelling would tighten this; it is listed in
  `GAPS.md`.


## 9. Sources

- Landsat Collection 2 Level-2: U.S. Geological Survey, public domain. Read through Microsoft Planetary Computer.
- GHSL GHS-BUILT-S R2023A: Pesaresi, M., Politis, P. (2023), European Commission, JRC. doi:10.2905/9F06F36F-4B11-47EC-ABB0-4F8B7B1D72EA. CC BY 4.0.
- geoBoundaries ARE ADM1 (OpenStreetMap contributors, ODbL), used only to cut the region; the outline is not published.
- Copernicus Sentinel-2 Level-2A (ESA, free and open), used only to look at the 2020 eye-check points; no Sentinel-2
  picture or value is published here.
- ESA WorldCover 2020 v100 and 2021 v200 (CC BY 4.0) and Impact Observatory 10 m annual land use / land cover v02
  (CC BY 4.0), for comparison only.
- Roy, D.P. et al. (2016). Characterization of Landsat-7 to Landsat-8 reflective wavelength and normalized difference
  vegetation index continuity. Remote Sensing of Environment 185, 57–70.
- Olofsson, P. et al. (2014). Good practices for estimating area and assessing accuracy of land change. Remote Sensing
  of Environment 148, 42–57.
