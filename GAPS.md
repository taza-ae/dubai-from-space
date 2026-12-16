# Gaps

What is not verified, or not done, in this release. Each item says what would close it.

1. **One labeller.** All 240 eye-check points were labelled by one person. A second, independent labelling, and
   Sentinel-2 or aerial pictures for the 1990–2015 points, would narrow the error range of the early years.
2. **Early years have no sharper reference.** Before Sentinel-2 (2015) the eye check could use only the same 30 m
   Landsat pictures, which cannot confirm sparse green. Historical aerial photographs of Dubai would close this.
3. **Landsat 5 to 7 calibration rests on few dates.** The Landsat 7 seasons of 1999 and 2000 had one and five clear
   dates. The fitted Landsat 5 to 7 correction is the identity; a year-by-year step of up to about 10% around 1999
   cannot be ruled out.
4. **Dip around 1998–2001.** Green fell from 67 km² (1997) to 52 km² (2001). The two sensors agree in those years,
   so it is not a sensor step, but the cause (drought, farm changes, haze) is not checked.
5. **GHSL is used as published.** Only its 1975 layer was checked against pictures (it is too high). The interpolated
   and projected epochs are GHSL's model, not checked here.
6. **City footprint is fixed to 2020.** Green "inside the city" in early years includes desert that later became
   city. A moving footprint would need a built-up layer for every year, which GHSL does not give.
7. **No winter series.** Only the dry season is measured. Winter green after rain is left out on purpose.
8. **Hugging Face and Kaggle editions** are prepared in `.github/editions/` but not uploaded; the "Also on" links in the
   README go live when they are.
9. **The compare-two-years page** needs GitHub Pages turned on (source: `docs/` on `main`) before its link works.
