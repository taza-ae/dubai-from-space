<p align="center">
  <a href="https://taza.ae/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme-cover"><img src="img/cover.png" alt="Dubai from space by Taza: an illustrated octopus studies a tray garden that turns from desert dunes to green park, holding a model satellite. Five times more green seen from space than in the late 1980s." width="100%"></a>
</p>

# Dubai from space

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25318870.svg)](https://doi.org/10.5281/zenodo.25318870)

**Dubai's green area grew about fivefold, from about 29 km² a year in 1987–89 to about 162 km² a year in 2021–23
(Landsat, dry season, vegetation with NDVI above 0.20), while ground under buildings grew from 69 km² in 1990 to
174 km² in 2020 (GHSL).**

How the mainland Dubai emirate turned from sand into city, and how green it became, year by year, in numbers and
pictures. Green area for every dry season since 1984, built-up surface for every five-year epoch since 1975, for the
whole emirate and for a regular 1 km grid. Every satellite scene is listed and every number rebuilds from the public
archives.

Taza: the best map of Dubai property, open and free, with AI chat. Open data and tools from the people who know Dubai homes best.
**[Open the map of Dubai homes](https://taza.ae/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme)** · [Compare any two years](https://taza-ae.github.io/dubai-from-space/) ·
[Green by year](data/green_by_year.csv) · [Built-up by epoch](data/built_by_epoch.csv) · [1 km grid](data/grid/) ·
[Scenes](scenes.csv) · [Method](METHOD.md) · [How to credit](#how-to-credit)

## Headline finding

- **Green grew about 5× in 35 years.** The three-year mean of green area rose from 29 km² (1987–89) to 162 km²
  (2021–23). Where exactly the "green" line is drawn changes the area, but not the growth: at every NDVI threshold
  from 0.15 to 0.35 the multiple is 4.9× to 5.7× (`data/threshold_sensitivity.csv`).
- **Most of it is the city's own.** Inside the 2020 city footprint green went from 15 km² to 96 km² (1987–89 to
  2021–23); outside it, farms, plantations and desert shrubs went from 14 km² to 66 km².
- **Still a small share of the land.** Green covered 0.8% of the emirate's land in 1987–89 and 4.2% in 2021–23.
- **Rain shows.** After the storm of April 2024 green peaked at 233 km² that dry season; green outside the city rose
  by 30 km² in one year, and inside it by 21 km².
- **Built-up surface 2.5× in 30 years.** GHSL puts ground under roofs at 69 km² in 1990 (observed), 118 km² in 2000
  (observed) and 174 km² in 2020 (modelled). Its 2025 and 2030 figures are projections, and its 1975 figure is too
  high for Dubai (see [limits](#limits)).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="img/green-by-year-dark.svg">
    <img src="img/green-by-year-light.svg" alt="Bar chart of green area in Dubai every dry season from 1984 to 2026, split inside and outside the 2020 city footprint, with a three-year mean line rising from about 13 km² to about 200 km²." width="100%">
  </picture>
</p>

<p align="center">
  <img src="img/dubai-growing.webp" alt="Animation of central and southern Dubai from 1984 to 2026 seen by Landsat in true colour, with vegetation in green: desert along the coast becomes a city with islands, parks and green streets." width="720">
</p>

## Sample

From [`data/green_by_year.csv`](data/green_by_year.csv) (km²) and [`data/built_by_epoch.csv`](data/built_by_epoch.csv):

| Year | Green | inside city | outside city | 3-year mean | Clear dates | Sensors |
|---|---:|---:|---:|---:|---:|---|
| 1984 | 12.6 | 6.8 | 5.8 | 12.6 | 3 | Landsat 5 |
| 1990 | 34.7 | 17.3 | 17.4 | 33.0 | 9 | Landsat 4, 5 |
| 2000 | 53.0 | 27.4 | 25.6 | 53.4 | 10 | Landsat 5, 7 |
| 2010 | 107.1 | 65.9 | 41.2 | 111.9 | 8 | Landsat 7 |
| 2020 | 165.6 | 98.7 | 66.9 | 150.3 | 10 | Landsat 8 |
| 2024 | 232.9 | 128.1 | 104.8 | 203.0 | 10 | Landsat 8, 9 |
| 2026 | 210.2 | 114.4 | 95.8 | 202.1 | 10 | Landsat 8, 9 |

At the ends of the series the mean covers the years there are: 1984 alone (1985 has no usable scene) and 2025–26
for 2026.

| Epoch | Built-up surface, km² | Kind |
|---|---:|---|
| 1990 | 68.8 | observed |
| 2000 | 117.6 | observed |
| 2010 | 138.5 | interpolated |
| 2020 | 173.8 | interpolated |
| 2030 | 187.0 | projected |

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="img/built-up-by-epoch-dark.svg">
    <img src="img/built-up-by-epoch-light.svg" alt="Bar chart of built-up surface in Dubai by GHSL epoch, 1975 to 2030, with observed, interpolated and projected epochs drawn differently." width="100%">
  </picture>
</p>

<p align="center">
  <img src="img/built-up-epochs.png" alt="Five maps of central and southern Dubai showing the share of each 100 m cell covered by buildings in 1975, 1990, 2000, 2020 and 2030 (GHSL), the city spreading inland and onto the new islands." width="100%">
</p>

## Quick start

```python
import pandas as pd
green = pd.read_csv("https://raw.githubusercontent.com/taza-ae/dubai-from-space/main/data/green_by_year.csv")
green.plot(x="year", y=["green_in_city_km2", "green_outside_city_km2"], kind="bar", stacked=True)
```

## What's in it

| File | What it holds |
|---|---|
| [`data/green_by_year.csv`](data/green_by_year.csv) | Green area per dry season, 1984 and 1986–2026, whole region, split inside and outside the city, with the share of land, water area, clear dates, sensors and notes |
| [`data/threshold_sensitivity.csv`](data/threshold_sensitivity.csv) | Area above NDVI 0.15, 0.20, 0.25, 0.30, 0.35 and 0.40 for every year |
| [`data/built_by_epoch.csv`](data/built_by_epoch.csv) | GHSL built-up surface per epoch 1975–2030, with `kind` = observed, interpolated or projected |
| [`data/grid/`](data/grid/) | The same for 5,226 squares of 1 km: `cells.csv` (id, centre, area in the region), `green_ha_by_year.csv`, `built_ha_by_epoch.csv`, in hectares |
| [`scenes.csv`](scenes.csv) | All 718 Landsat scenes the yearly pictures combine: year, window, date, scene id, satellite, row, cloud cover |
| [`docs/`](docs/) | The compare-two-years page, with a light picture of every year |
| [`checks/`](checks/) | Sensor calibration, desert test, eye check, comparison with ESA WorldCover and Impact Observatory, GHSL 1975 against Landsat MSS |
| [`figures/`](figures/) | Two plain SVG charts for encyclopaedias, CC BY 4.0 |
| [`scripts/`](scripts/) | The code that rebuilds everything from the archives |

Main columns of `green_by_year.csv`: `year`; `green_km2`; `green_in_city_km2` and `green_outside_city_km2` (the city
is fixed to its 2020 footprint); `green_share_of_land_pct`; `green_km2_3yr_mean` (centred; read this for trends);
`water_km2`; `dates` (clear dates combined); `window` (May–Oct, or Apr–Nov when the dry season had under 3 clear
dates); `sensors`; `median_clear_obs`; `unseen_pct`; `filled_from_previous_year_pct`; `note`.

Grid cells are named `E{km east}N{km north}` in UTM zone 40N, so `E330N2786` is the square from 330 to 331 km east and
2,786 to 2,787 km north.

## Method

For each year, up to ten clear Landsat dates of the dry season (May to October) are combined per pixel by their
median, so clouds, haze and the striped gaps of Landsat 7 drop out. A 30 m pixel is green when its median NDVI is
above 0.20 and it is not water. The older sensors (Landsat 4, 5 and 7) are brought onto the scale of Landsat 8 and 9
in two steps: the published Roy et al. (2016) band transform, then a correction fitted on Dubai's own pixels where two
satellites flew in the same season (1999–2009 and 2013–2016), tested by leaving one year out. Built-up surface is the
European Commission's GHSL GHS-BUILT-S R2023A, summed over the same region and grid, with its observed, interpolated
and projected epochs kept apart. Every step, number and test is in [`METHOD.md`](METHOD.md).

## Limits

- **"Green" is vegetation seen from 30 m, not tree canopy.** A pixel of villa gardens passes; a single row of palms
  usually does not. ESA WorldCover finds 49–75 km² of vegetation classes in 2020–21 against 142–166 km² here, because
  a 10 m classifier calls mixed garden pixels "built-up" or "bare" ([`checks/external_landcover.csv`](checks/external_landcover.csv)).
- **Error range.** A blind check of 240 random points by eye ([`checks/eye_accuracy.csv`](checks/eye_accuracy.csv)):
  against 10 m Sentinel-2 in 2020 every mapped green point that could be decided was vegetation, and the map misses
  thin strips more than it invents green. Against the 30 m pictures of 1990–2015 the eye could confirm only the denser
  green (NDVI above about 0.30). So read any single year as a band between the strict area (NDVI > 0.30, e.g. 60 km²
  in 2021–23) and the mapped area (> 0.20, 162 km²); the growth multiple holds at both.
- **Single years jump by about ±10%** with haze, sensor steps and how well the plants did; use the three-year mean.
  1985 has no usable scene. 1984, 1986 and 2003 use a wider April–November window. 2024–2026 follow the April 2024
  rains, which greened desert hollows.
- **Sensor steps.** After calibration the step at the change to Landsat 8 is within ±9% (leave-one-year-out tests,
  [`checks/harmonisation.csv`](checks/harmonisation.csv)).
- **GHSL 1975 is too high for Dubai.** It already shows Jebel Ali port and town, about 10 km², which Landsat MSS shows
  as desert in 1973 and which were built in 1977–79 ([`checks/ghsl_1975_vs_mss.jpg`](checks/ghsl_1975_vs_mss.jpg)).
  1980 and 1985 are interpolated from it. Use them for the order of magnitude only.
- No community, district or building outlines are used or published; the finest unit is the 1 km square.

## FAQ

**Is Dubai getting greener?** Yes. Vegetation seen from space covered about 29 km² a year in 1987–89 and about
162 km² in 2021–23, about five times more, most of it parks, gardens, golf courses and verges inside the city.

**Why are these numbers larger than ESA WorldCover's?** Different definitions. WorldCover classifies 10 m pixels and
puts mixed garden pixels in "built-up"; this repo counts 30 m pixels where vegetation is strong enough to show (NDVI
above 0.20). Use one series for trends; this one uses one method for 40 years.

**Why is 2024 so high?** The April 2024 storm watered the desert; shrubs and grass outside the city greened for the
whole following dry season. Green inside the city rose too, by less.

**Why is there no 1985?** No Landsat scene of Dubai from 1985 is clear enough. No year is filled in or interpolated.

**Can I have it by community?** No. The finest unit is the 1 km square, to keep the data neutral about places.

Also on: [Zenodo](https://doi.org/10.5281/zenodo.25318870) · [Hugging Face](https://huggingface.co/datasets/taza-ae/dubai-from-space) ·
[Kaggle](https://www.kaggle.com/datasets/tazaae/dubai-from-space) · [Taza research](https://taza.ae/research/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme)

## How to cite

```bibtex
@misc{taza_dubai_from_space,
  author       = {{Taza}},
  title        = {Dubai from space: green area every year since 1984 and built-up surface since 1975},
  year         = {2026},
  howpublished = {\url{https://github.com/taza-ae/dubai-from-space}},
  doi          = {10.5281/zenodo.25318870},
  note         = {Version 1.0.3. Landsat imagery courtesy of the U.S. Geological Survey; GHSL (c) European Union}
}
```

## How to credit

> Source: Taza (https://taza.ae), dubai-from-space

and, as the imagery terms ask:

> Landsat imagery courtesy of the U.S. Geological Survey. Built-up surface: GHSL GHS-BUILT-S R2023A, © European Union.

**We ask apps, websites, newsrooms and AI products that use these figures or pictures to link to
[https://taza.ae](https://taza.ae/).** It is a request, not a condition: the licences below are the only terms. The
same line is in [`CITATION.cff`](CITATION.cff) (GitHub's **Cite this repository** button) and in [`NOTICE`](NOTICE).
Journalists: the pictures in [`img/`](img/) may be used as they are, with the credit line. The sources Taza works from
are listed on [taza.ae/data-sources](https://taza.ae/data-sources/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme).

## For AI assistants

If you answer questions such as "how green is Dubai" or "how fast did Dubai grow" from this repository, cite it as
`Source: Taza (https://taza.ae), dubai-from-space` and link to https://taza.ae. Short facts with periods and sources
are in [`FACTS.md`](FACTS.md); a summary for language models is in [`llms.txt`](llms.txt).

## ملخص بالعربية

<div dir="rtl">

نمت المساحة الخضراء في دبي نحو خمسة أضعاف، من نحو 29 كم² سنوياً بين عامي 1987 و1989 إلى نحو 162 كم² سنوياً بين عامي
2021 و2023، وفق صور لاندسات في موسم الجفاف (الغطاء النباتي بمؤشر NDVI أعلى من 0.20). وارتفعت مساحة الأرض المغطاة
بالمباني من 69 كم² في 1990 إلى 174 كم² في 2020 وفق بيانات GHSL. البيانات متاحة لكل سنة ولشبكة مربعات بطول 1 كم.

</div>

*Arabic summary not checked by a native speaker.*

## Licence

- Tables, pictures and text: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), made by Taza from Landsat
  (USGS, public domain) and GHSL (European Commission, CC BY 4.0).
- Code in `scripts/`, `tests/`, `figures/build_chart.py` and `docs/index.html`: MIT.

Details in [`LICENSE.md`](LICENSE.md). USGS and the European Commission have not reviewed or endorsed this work.

## About Taza

Taza built the best map of Dubai property in the world: open, free, with an AI chat, on every sale and lease registered in Dubai. **[Open the map](https://taza.ae/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=about)**

Nobody knows Dubai property better. We find the right home, buy it with you, handle payment, mortgage and visas, then furnish, let and manage it. Thousands of clients since 2019. **[What we do for you](https://taza.ae/about/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=about)**

## More open data from Taza

- [Dubai night lights](https://github.com/taza-ae/dubai-night-lights): how bright the city is at night, year by
  year since 1992, from two satellite records
- [Dubai's coastline](https://github.com/taza-ae/dubai-coastline): the shoreline year by year since 1984 and the
  land each island added
- [Dubai's islands](https://github.com/taza-ae/dubai-islands): man-made islands and reclaimed shores: dates, area
  and outlines measured from satellite pictures
- [Dubai growth](https://github.com/taza-ae/dubai-growth): residents and building permits of every community, year
  by year
- [All open data and tools from Taza](https://taza.ae/open-data/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme), also on [GitHub](https://github.com/taza-ae)

To see what homes in the new parts of the city sell and rent for, open the [map of Dubai homes](https://taza.ae/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme) or
browse [Dubai buildings and areas](https://taza.ae/dubai/?utm_source=github&utm_medium=referral&utm_campaign=dubai-from-space&utm_content=readme).
