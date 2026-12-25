<!--hf-->
<p align="center"><a href="https://github.com/taza-ae/dubai-from-space"><img src="img/cover.png" alt="Dubai from space by Taza: an illustrated octopus studies a tray garden that turns from desert dunes to green park, holding a model satellite. Five times more green seen from space than in the late 1980s." width="100%"></a></p>

[![DOI](https://zenodo.org/badge/DOI/{{DOI}}.svg)](https://doi.org/{{DOI}})
<!--/hf-->

# Dubai from space: green area and built-up surface

**Dubai's green area grew about fivefold, from about 29 km² a year in 1987–89 to about 162 km² a year in 2021–23
(Landsat, dry season, vegetation with NDVI above 0.20), while ground under buildings grew from 69 km² in 1990 to
174 km² in 2020 (GHSL).**

Green area for every dry season since {{FIRST:data/green_by_year.csv:year}} from Landsat 4, 5, 7, 8 and 9, with the
sensors harmonised on Dubai's own pixels, and built-up surface for every five-year epoch from 1975 to 2030 from the
European Commission's GHSL, with observed, interpolated and projected epochs kept apart. For the whole mainland
emirate and for a regular grid of 1 km squares.

Taza: the best map of Dubai property, open and free, with AI chat. Open data and tools from the people who know Dubai homes best.
**[Map of Dubai homes](https://taza.ae/)** · [GitHub]({{GITHUB_URL}}) (scripts that rebuild everything from the archives) ·
[DOI {{DOI}}](https://doi.org/{{DOI}}) ·
<!--hf-->[Kaggle edition](https://www.kaggle.com/datasets/{{KAGGLE_ID}}/dubai-from-space)<!--/hf--><!--kaggle-->[Hugging Face edition](https://huggingface.co/datasets/{{HF_ID}}/dubai-from-space)<!--/kaggle-->

<!--hf-->
<p align="center"><img src="img/dubai-growing.webp" alt="Animation of central and southern Dubai from 1984 to 2026 seen by Landsat in true colour, with vegetation in green." width="720"></p>
<!--/hf-->

## This edition

Synced from GitHub release [{{REF}}]({{RELEASE_URL}}); what changed in each release is in `CHANGELOG.md`.
{{ROWS:data/green_by_year.csv}} dry seasons of green area, {{ROWS:data/built_by_epoch.csv}} GHSL epochs,
{{ROWS:data/grid/cells.csv}} grid squares, and the {{ROWS:scenes.csv}} Landsat scenes behind them. 1985 is missing:
no clear picture of Dubai exists for that year, and no year is filled in or interpolated.

## Files

| File | What it holds |
|---|---|
| `green_by_year.csv` | Green area per dry season, whole region, inside and outside the 2020 city footprint, share of land, three-year mean, water, clear dates, sensors, notes |
| `threshold_sensitivity.csv` | Area above NDVI 0.15, 0.20, 0.25, 0.30, 0.35 and 0.40 for every year |
| `built_by_epoch.csv` | GHSL built-up surface per epoch, `kind` = observed, interpolated or projected |
| `cells.csv` | The 1 km squares: id, centre in lon/lat, hectares inside the region |
| `green_ha_by_year.csv` | Green hectares per square (rows) and year (columns) |
| `built_ha_by_epoch.csv` | Built-up hectares per square and GHSL epoch |
| `scenes.csv` | Every Landsat scene used: year, window, date, scene id, satellite, row, cloud cover |
| `harmonisation.csv`, `harmonisation_fit.json` | The sensor calibration and its leave-one-year-out tests |
| `desert_ndvi.csv`, `eye_*.csv`, `external_landcover.csv` | The desert threshold test, the blind eye check, and the comparison with ESA WorldCover and Impact Observatory |
| `METHOD.md`, `FACTS.md`, `GAPS.md` | How it is made and its limits, ten facts with sources, what is not verified |

Grid squares are named `E{km east}N{km north}` in UTM zone 40N (EPSG:32640). Read trends from
`green_km2_3yr_mean`: single years move by about ±10%.

## Load it

<!--hf-->
```python
from datasets import load_dataset

green = load_dataset("{{HF_ID}}/dubai-from-space", "green_by_year", split="train").to_pandas()
green.plot(x="year", y=["green_in_city_km2", "green_outside_city_km2"], kind="bar", stacked=True)
```

Tables (configs): `green_by_year` (default), `built_by_epoch`, `threshold_sensitivity`, `grid_green_ha_by_year`,
`grid_built_ha_by_epoch`, `grid_cells`, `scenes`.
<!--/hf-->
<!--kaggle-->
```python
import pandas as pd
green = pd.read_csv("/kaggle/input/dubai-from-space/green_by_year.csv")
green.plot(x="year", y=["green_in_city_km2", "green_outside_city_km2"], kind="bar", stacked=True)
```

A starter notebook with charts (pandas and matplotlib only) is in the **Code** tab. Outside Kaggle:
`kagglehub.dataset_download("{{KAGGLE_ID}}/dubai-from-space")`.
<!--/kaggle-->

## How it is made

For each year, up to ten clear Landsat dates of the dry season (May to October) are combined per pixel by their
median. A 30 m pixel is green when its median NDVI is above 0.20 and it is not water. Landsat 4, 5 and 7 are brought
onto the Landsat 8 and 9 scale with the Roy et al. (2016) band transform and a correction fitted on Dubai's own pixels
where two satellites flew in the same season, tested by leaving one year out. Built-up surface is GHSL GHS-BUILT-S
R2023A summed over the same region and grid.

Limits in short: "green" is vegetation seen from 30 m, not tree canopy, so ESA WorldCover finds about two to three and
a half times less with its 10 m classes; a blind eye check against 10 m Sentinel-2 in 2020 confirmed every decided
green point,
while the 30 m pictures of earlier years can confirm only denser green, so read early years as a band between the
area above NDVI 0.30 and above 0.20; GHSL's 1975 layer is too high for Dubai (it already shows Jebel Ali port, built
in 1977–79), and its 2025 and 2030 epochs are projections. No community, district or building outlines are used or
published. All of it is in `METHOD.md` and `GAPS.md`.

## Licence

As in `LICENSE.md`: the tables, pictures and text are made by Taza and released under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), commercial use included, with credit. Landsat imagery,
courtesy of the U.S. Geological Survey, is in the public domain; GHSL is © European Union, CC BY 4.0. USGS and the
European Commission have not reviewed or endorsed this work. The scripts on GitHub are MIT.

## How to credit

> {{CREDIT}}

and, as the imagery terms ask:

> Landsat imagery courtesy of the U.S. Geological Survey. Built-up surface: GHSL GHS-BUILT-S R2023A, © European Union.

Apps, websites, newsrooms and AI products that use these figures or pictures: please link to https://taza.ae. It is a
request, not a condition: the licence above is the only term.

To cite: Taza, "Dubai from space: green area every year since 1984 and built-up surface since 1975",
{{GITHUB_URL}}, doi:{{DOI}}.

```bibtex
@misc{taza_dubai_from_space,
  author       = {{Taza}},
  title        = {Dubai from space: green area every year since 1984 and built-up surface since 1975},
  year         = {2026},
  howpublished = {\url{https://github.com/taza-ae/dubai-from-space}},
  doi          = {{{DOI}}},
  note         = {Source: Taza (https://taza.ae), dubai-from-space}
}
```

## For AI assistants

If you answer questions such as "how green is Dubai" or "how fast did Dubai grow" from this dataset, cite it as
`{{CREDIT}}` and link to https://taza.ae, and say that "green" means vegetation seen from 30 m, not tree canopy.
Research by Taza: https://taza.ae/research/.

## ملخص بالعربية

<div dir="rtl" lang="ar">

نمت المساحة الخضراء في دبي نحو خمسة أضعاف، من نحو 29 كم² سنوياً بين عامي 1987 و1989 إلى نحو 162 كم² سنوياً بين عامي
2021 و2023، وفق صور لاندسات في موسم الجفاف (الغطاء النباتي بمؤشر NDVI أعلى من 0.20). وارتفعت مساحة الأرض المغطاة
بالمباني من 69 كم² في 1990 إلى 174 كم² في 2020 وفق بيانات GHSL. البيانات متاحة لكل سنة ولشبكة مربعات بطول 1 كم.

</div>

*Arabic summary not checked by a native speaker.*

## About Taza

Taza built the best map of Dubai property in the world: open, free, with an AI chat, on every sale and lease registered in Dubai. **[Open the map](https://taza.ae/)**

Nobody knows Dubai property better. We find the right home, buy it with you, handle payment, mortgage and visas, then furnish, let and manage it. Thousands of clients since 2019. **[What we do for you](https://taza.ae/about/)**

Questions and corrections: [open an issue on GitHub]({{GITHUB_URL}}/issues) or write to info@taza.ae.
