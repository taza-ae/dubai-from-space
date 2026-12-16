# %% [markdown]
# # Dubai from space: starter notebook
#
# Green area in Dubai for every dry season since 1984 from Landsat, and built-up surface since 1975 from GHSL, made
# by [Taza](https://taza.ae/). This notebook charts the green series, shows that its growth does not depend on the
# NDVI threshold, draws the built-up epochs, and maps the 1 km grid.
#
# GitHub: [taza-ae/dubai-from-space](https://github.com/taza-ae/dubai-from-space) ·
# Map of Dubai homes: [taza.ae](https://taza.ae/)

# %%
import glob

import matplotlib.pyplot as plt
import pandas as pd

RELEASE = "https://raw.githubusercontent.com/taza-ae/dubai-from-space/v1.0.0/"
CREDIT = ("Source: Taza (https://taza.ae), dubai-from-space. Landsat imagery courtesy of the U.S. Geological Survey. "
          "GHSL (c) European Union.")


def path(name, folder=""):
    """Find a file of the dataset on Kaggle; elsewhere read it from the GitHub release."""
    hits = glob.glob(f"/kaggle/input/**/{name}", recursive=True)
    return hits[0] if hits else RELEASE + folder + name


green = pd.read_csv(path("green_by_year.csv", "data/"))
thr = pd.read_csv(path("threshold_sensitivity.csv", "data/"))
built = pd.read_csv(path("built_by_epoch.csv", "data/"))
cells = pd.read_csv(path("cells.csv", "data/grid/"))
grid = pd.read_csv(path("green_ha_by_year.csv", "data/grid/")).set_index("cell")
print(f"{len(green)} dry seasons ({green.year.min()}-{green.year.max()}), {len(built)} GHSL epochs, {len(cells):,} squares")
green.head()

# %% [markdown]
# ## Green area, inside and outside the city
#
# The city is fixed to its 2020 footprint. Single years move by about ±10%; the three-year mean is the line to read.

# %%
fig, ax = plt.subplots(figsize=(11, 5))
ax.bar(green.year, green.green_in_city_km2, color="#1aa392", label="inside the 2020 city footprint")
ax.bar(green.year, green.green_outside_city_km2, bottom=green.green_in_city_km2, color="#a8e0d4",
       label="outside it")
ax.plot(green.year, green.green_km2_3yr_mean, color="#0b2236", lw=2, label="three-year mean")
ax.set_ylabel("km² (NDVI above 0.20)")
ax.set_title("Green area in Dubai, every dry season")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.005, CREDIT, fontsize=8, color="#555")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Does the growth depend on the threshold?
#
# Area at each NDVI threshold, as a multiple of its own 1987–89 mean.

# %%
cols = [c for c in thr.columns if c.startswith("ndvi_gt_")]
base = thr[thr.year.between(1987, 1989)][cols].mean()
recent = thr[thr.year.between(2021, 2023)][cols].mean()
print((recent / base).round(1).rename(lambda c: c.replace("ndvi_gt_", "NDVI > ").replace("_km2", "")).to_string())

fig, ax = plt.subplots(figsize=(11, 5))
for c in cols:
    ax.plot(thr.year, thr[c] / base[c], label=c.replace("ndvi_gt_", "NDVI > ").replace("_km2", ""))
ax.set_ylabel("× the 1987–89 mean")
ax.set_title("Growth of green area at six NDVI thresholds")
ax.legend(frameon=False, ncol=3)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Built-up surface by GHSL epoch
#
# Observed epochs are solid, GHSL's interpolations lighter, its projections hollow.

# %%
style = {"observed": dict(color="#2f6fd0"), "interpolated": dict(color="#9dbbe8"),
         "projected": dict(color="white", edgecolor="#2f6fd0", linestyle="--")}
fig, ax = plt.subplots(figsize=(11, 5))
for _, r in built.iterrows():
    ax.bar(str(r.epoch), r.built_km2, **style[r.kind])
ax.set_ylabel("km² under buildings")
ax.set_title("Built-up surface in Dubai, GHSL R2023A")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
built[["epoch", "kind", "built_km2", "note"]]

# %% [markdown]
# ## Where the green grew: the 1 km grid
#
# Square centres coloured by hectares of green gained between 1987–89 and 2021–23.

# %%
early = grid[["1987", "1988", "1989"]].mean(axis=1)
late = grid[["2021", "2022", "2023"]].mean(axis=1)
gain = (late - early).rename("gain_ha")
m = cells.set_index("cell").join(gain)
fig, ax = plt.subplots(figsize=(9, 8))
sc = ax.scatter(m.lon, m.lat, c=m.gain_ha, s=6, cmap="BrBG", vmin=-30, vmax=30)
ax.set_aspect(1 / 0.905)
ax.set_title("Green gained per 1 km square, 1987–89 to 2021–23 (ha)")
fig.colorbar(sc, ax=ax, shrink=0.7)
ax.set_axis_off()
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Next steps
#
# - Every Landsat scene behind each year is in `scenes.csv`; the method and its limits in `METHOD.md`.
# - Dubai's shoreline every year since 1984: [dubai-coastline](https://github.com/taza-ae/dubai-coastline).
# - What homes in the new parts of the city sell and rent for: [taza.ae](https://taza.ae/).
#
# **Credit:** Source: Taza (https://taza.ae), dubai-from-space. Landsat imagery courtesy of the U.S. Geological Survey.
# GHSL (c) European Union. Licence: CC BY 4.0.
