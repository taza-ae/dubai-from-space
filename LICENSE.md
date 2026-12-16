# Licence

This repository has two parts under two licences. Both allow any use, commercial included, with credit.

## 1. The data, pictures and text: CC BY 4.0

The tables in `data/`, `scenes.csv`, the files in `checks/`, the pictures in `img/`, `docs/` and `figures/`, and the
prose of this repository (`README.md`, `METHOD.md`, `FACTS.md`, `CHANGELOG.md`, `llms.txt`) are made by Taza
(https://taza.ae/) and released under the **Creative Commons Attribution 4.0 International licence (CC BY 4.0)**:
https://creativecommons.org/licenses/by/4.0/

Credit: `Source: Taza (https://taza.ae), dubai-from-space`.

They are derived from open sources, whose own terms are kept:

- **Landsat 4, 5, 7, 8 and 9**, courtesy of the U.S. Geological Survey. Landsat data is in the public domain; USGS asks
  to be credited as the source ("Landsat imagery courtesy of the U.S. Geological Survey").
- **GHSL GHS-BUILT-S R2023A**, © European Union, 1995–2026, European Commission, Joint Research Centre, licensed under
  CC BY 4.0. The built-up figures in `data/built_by_epoch.csv` and `data/grid/built_ha_by_epoch.csv` are sums of GHSL
  cells over our region and grid (changes made: reprojected and summed).
- **geoBoundaries / OpenStreetMap** (© OpenStreetMap contributors, ODbL 1.0) was used only to cut the study region and
  to mark which 1 km squares touch it; no boundary geometry is published here.
- **ESA WorldCover** and **Impact Observatory** land cover (both CC BY 4.0) appear only as comparison totals in
  `checks/external_landcover.csv`.

Neither USGS, the European Commission, ESA nor any other source has reviewed or endorsed this work.

## 2. The code: MIT

The scripts in `scripts/`, `figures/build_chart.py`, `tests/` and the page in `docs/index.html` are released under the
MIT licence:

> Copyright (c) 2026 Taza (https://taza.ae)
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
> documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
> rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
> persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
> Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
> WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
> COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
> OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
