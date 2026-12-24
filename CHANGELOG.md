# Changelog

## v1.0.3

No change in the data tables.

- **Green area in 2021–23 is 162 km² a year, not 163.** The mean of the three years is 162.48; the texts had rounded it
  twice. The growth, about fivefold, is the same. A test now compares the texts with the table.
- `METHOD.md`: after the April 2024 rains green outside the city rose by about 30 km², not 40, as the table shows; this
  series finds two to three and a half times the green area of WorldCover, not two to three.
- The starter notebook reads the tables of the release it came with.
- Checks of the links and of the release number on every push.

## v1.0.2

- First release archived on Zenodo, with a DOI. No change in the data.

## v1.0.1

- Hugging Face card: dataset name without a colon, so the card header reads. No data changed.

## v1.0.0

First release.

- `data/green_by_year.csv`: green area for every dry season, 1984 and 1986–2026 (1985 has no clear scene), split
  inside and outside the 2020 city footprint, from Landsat 4, 5, 7, 8 and 9 with the sensors harmonised.
- `data/threshold_sensitivity.csv`: area at six NDVI thresholds for every year.
- `data/built_by_epoch.csv`: GHSL built-up surface for 12 epochs 1975–2030, observed, interpolated and projected kept apart.
- `data/grid/`: both series for 5,226 squares of 1 km.
- `scenes.csv`: 718 Landsat scenes.
- `checks/`: sensor calibration, desert threshold test, blind eye check with error ranges, comparison with ESA
  WorldCover and Impact Observatory, GHSL 1975 against Landsat MSS.
- Pictures: animation of the city growing, a compare-two-years page in `docs/`, charts in light and dark, two plain
  SVG charts in `figures/`.
- `scripts/build.py`, `scripts/harmonise_check.py`, `scripts/checks.py` and `scripts/render.py` rebuild everything
  from the public archives.
