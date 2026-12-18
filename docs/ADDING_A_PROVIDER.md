# Adding a satellite data provider

The app is a small shell (`app.py`) around independent providers. A provider never needs to change another provider's code or the shell itself.

## How it fits together

1. `core/registry.py` holds the list `PROVIDERS`. The shell reads it to build the dropdown, the navigation (one address per provider, e.g. `/aws`) and the branding.
2. Each provider brings its own code under `providers/<id>/`, its own login and its own settings file (`<id>_settings.json`).
3. Shared helpers live in `core/geo_common.py`: area input, resumable downloads, the live progress table, and GDAL clipping, composites and indices.

There are two ways to add a provider.

---

## A) A STAC catalogue (the usual case, no UI code)

Most modern catalogues speak **STAC**, including Earth Search, Planetary Computer, CMR-STAC, CDSE STAC and Digital Earth Africa/Australia. For these, write one config file. The generic page (`providers/stac/page.py`) and engine (`providers/stac/engine.py`) then provide:

- search with paging
- the results table and previews
- *clip straight from the cloud* and full-file downloads
- TCC / FCC / SWIR / NDVI / NDSI / NDWI, radar dB and colour, DEM hillshade and slope

**1. Create `providers/<id>/__init__.py` (empty) and `providers/<id>/config.py`:**

```python
from providers.stac.engine import Auth, Collection, StacConfig

CONFIG = StacConfig(
    url="https://example.org/stac/v1",            # STAC API root
    auth=Auth(),                                   # public data: no login
    server_cloud_filter=True,                      # False if the API has no "query" extension
    collections=[
        Collection(
            "Sentinel-2 L2A (10 m)",               # label in the UI
            ("sentinel-2-l2a",),                   # collection id(s); later ones are fallbacks
            "optical",                             # "optical" | "sar" | "dem"
            # common band name -> asset key in the STAC items
            {"blue": "B02", "green": "B03", "red": "B04", "nir": "B08",
             "swir1": "B11", "swir2": "B12"},
            res=10,                                # output pixel size (m)
            start="2015-06-27",                    # earliest date in the date picker
            location=lambda props, item_id: f"Tile {props.get('s2:mgrs_tile', '-')}",
            scale=lambda item, band: (1e-4, 0.0),  # used only if assets lack raster:bands scale/offset
        ),
    ],
)
```

The common band names drive the products: TCC needs `red, green, blue`; FCC `nir, red, green`; SWIR `swir2, nir, red`; NDVI `nir, red`; NDSI `green, swir1`; NDWI `green, nir`. A product is offered only when its bands exist. Radar collections use `{"vv": ..., "vh": ...}` and DEMs `{"elevation": ...}` with `static=True`.

**2. If the provider needs a login**, subclass `Auth` (see `providers/nasa/config.py` for a token and `providers/planetary/config.py` for URL signing):

| Method | Used for |
|---|---|
| `sidebar(cfg)` | Draws the login form in the sidebar (`cfg` is the provider's settings) |
| `ready()` | `False` blocks downloads until logged in |
| `sign(href, collection)` | Rewrites a file link (e.g. appends a SAS token) |
| `headers(force=False)` | HTTP headers for downloads and previews |
| `gdal_headers()` | `"Header: value"` lines for GDAL's cloud reads |

Store secrets with `gc.secret_save()` / `gc.secret_load()` (Windows Credential Manager), never in files.

**3. Register it** in `core/registry.py`:

```python
Provider(
    id="example", name="Example Cloud", app_title="Example Downloader",
    tagline="What it offers, in one line", icon="🛰️", accent="#7A1FA2", monogram="EX",
    credit="Data: Example Org. Not affiliated with Example Org.",
    login="No login needed", stac="providers.example.config",
    data=("Sentinel-2 L2A",)),
```

That's all. Restart the app; the provider appears in the dropdown with its own title, colour and address `/example`.

---

## B) Any other API (custom page)

Write `providers/<id>/page.py` as a normal Streamlit page; see `providers/usgs/page.py` (about 300 lines) for a complete example. Keep the shared look by reusing:

- `gc.aoi_widget(id, cfg)` → **1. Area of interest**
- headers **2. Which data?**, **3. Results**, **4. Download & process**
- `gc.download_file(...)` for resumable downloads, and `gc.run_jobs(...)` for the live progress table
- `gc.process_bands(...)` for clipping, composites and indices

Rules:

- Don't call `st.set_page_config` or `st.title`; the shell does that from the registry.
- Prefix session-state and widget keys with your provider id.
- Keep the API code in `providers/<id>/api.py` so it can be tested without the UI.

Then add a `Provider(..., page="providers/<id>/page.py")` entry to the registry.

---

## Testing

Test against a simulated server rather than the real one, so the tests run anywhere. For a STAC provider: patch `requests.post` (search) and serve small Cloud-Optimised GeoTIFFs from a local range-capable HTTP server, then drive the app with `streamlit.testing.v1.AppTest`:

```python
at = AppTest.from_file("app.py").run()
at.sidebar.selectbox[0].set_value("example").run()
```

Check product values against hand-calculated ones (e.g. NDSI for known reflectances), not only that files exist.
