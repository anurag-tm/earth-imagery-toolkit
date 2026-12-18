"""
Provider registry: the ONE place that lists the satellite data providers.

Each provider is independent: it brings its own page (or STAC config), its own login and
its own settings file. The app shell (app.py) only reads this list to build the
provider dropdown, the navigation and the branding.

Adding a provider
-----------------
* A STAC-based service (most modern catalogues): write providers/<name>/config.py with a
  `CONFIG = StacConfig(...)` (see providers/aws/config.py) and add one Provider(...)
  entry below with stac="providers.<name>.config".  No UI code needed.
* Anything else: write providers/<name>/page.py (a normal Streamlit page) and add a
  Provider(...) entry with page="providers/<name>/page.py".
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Provider:
    id: str                 # short id, also the URL path (e.g. "aws")
    name: str               # label in the provider dropdown
    app_title: str          # window / tab title and big header
    tagline: str            # one line under the header
    icon: str               # emoji used as tab icon and in the dropdown
    accent: str             # brand colour (hex) for header, buttons, badge
    monogram: str           # 2-4 letters drawn in the header badge
    credit: str             # data credit / non-affiliation note
    login: str              # what the user needs ("No login needed", "Free account", ...)
    page: str = ""          # custom page script, relative to the app folder
    stac: str = ""          # module with CONFIG for the generic STAC page
    data: tuple = field(default_factory=tuple)   # headline datasets (for the dropdown help)


PROVIDERS = [
    Provider(
        id="bhoonidhi", name="ISRO Bhoonidhi", app_title="Bhoonidhi Downloader",
        tagline="Resourcesat LISS-IV, LISS-III and AWiFS from NRSC Bhoonidhi",
        icon="🛰️", accent="#E8731C", monogram="BH",
        credit="Data © NRSC / ISRO via Bhoonidhi. Not affiliated with NRSC or ISRO.",
        login="Free Bhoonidhi account", page="providers/bhoonidhi/page.py",
        data=("Resourcesat-2/2A LISS-IV 5.8 m", "LISS-III", "AWiFS")),
    Provider(
        id="copernicus", name="Copernicus (CDSE)", app_title="Copernicus Downloader",
        tagline="Sentinel-1/2/3/5P and Copernicus DEM – ready-made for your area or full products",
        icon="🌍", accent="#1F6FB2", monogram="CDSE",
        credit="Contains modified Copernicus Sentinel data. Not affiliated with ESA or the EU.",
        login="Free account (+ API client for ready-made data)", page="providers/copernicus/page.py",
        data=("Sentinel-2", "Sentinel-1", "Sentinel-3/5P", "Copernicus DEM")),
    Provider(
        id="usgs", name="USGS EarthExplorer", app_title="USGS Downloader",
        tagline="Landsat 1–9 since 1972 and every other USGS EarthExplorer dataset",
        icon="🗺️", accent="#2E7D32", monogram="USGS",
        credit="Data courtesy of the U.S. Geological Survey. Not affiliated with USGS.",
        login="Free ERS account + M2M access token", page="providers/usgs/page.py",
        data=("Landsat 1-9", "ASTER", "SRTM", "declassified imagery")),
    Provider(
        id="aws", name="AWS Open Data", app_title="AWS Satellite Downloader",
        tagline="Sentinel-2 and Copernicus DEM from the AWS Registry of Open Data – clip straight from the cloud",
        icon="☁️", accent="#D97706", monogram="AWS",
        credit="Catalogue: Earth Search by Element 84. Data: AWS Registry of Open Data. "
               "Not affiliated with Amazon.",
        login="No login needed", stac="providers.aws.config",
        data=("Sentinel-2 L2A (Collection 1)", "Copernicus DEM 30/90 m")),
    Provider(
        id="planetary", name="MS Planetary Computer", app_title="Planetary Computer Downloader",
        tagline="Sentinel-2, Landsat 4-9, Sentinel-1 RTC and Copernicus DEM – clip straight from the cloud",
        icon="🪐", accent="#5B5FC7", monogram="MPC",
        credit="Data: Microsoft Planetary Computer and the original data providers. "
               "Not affiliated with Microsoft.",
        login="No login needed (optional key)", stac="providers.planetary.config",
        data=("Sentinel-2 L2A", "Landsat C2 L2", "Sentinel-1 RTC", "Copernicus DEM")),
    Provider(
        id="nasa", name="NASA Earthdata (HLS)", app_title="NASA Earthdata Downloader",
        tagline="Harmonized Landsat-Sentinel (HLS) 30 m surface reflectance from NASA LP DAAC",
        icon="🚀", accent="#0B3D91", monogram="NASA",
        credit="Data: NASA LP DAAC (HLS). Not affiliated with NASA.",
        login="Free Earthdata login", stac="providers.nasa.config",
        data=("HLS Landsat 30 m", "HLS Sentinel-2 30 m")),
]

_BY_ID = {p.id: p for p in PROVIDERS}


def get(pid):
    return _BY_ID[pid]


def ids():
    return [p.id for p in PROVIDERS]
