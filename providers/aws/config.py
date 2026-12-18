"""
AWS Open Data via Element 84 Earth Search (STAC).  Public data, no login.

Only collections whose files are free over HTTPS are listed. Requester-pays data on AWS
(Landsat, Sentinel-1 GRD, Sentinel-2 L1C) needs a paid AWS account and is left out;
use the USGS or Copernicus provider for those.
Docs: https://github.com/Element84/earth-search
"""
import re

from providers.stac.engine import Auth, Collection, StacConfig


def _tile(props, item_id):
    code = props.get("grid:code") or ""
    if code.startswith("MGRS-"):
        return f"Tile {code[5:]}"
    if props.get("s2:mgrs_tile"):
        return f"Tile {props['s2:mgrs_tile']}"
    m = re.search(r"_T?(\d{2}[A-Z]{3})_", item_id)
    return f"Tile {m.group(1)}" if m else "-"


def _s2_scale(item, band):
    """Fallback when the item has no raster:bands scale: baseline 04.00+ adds +1000."""
    try:
        base = float(item["props"].get("s2:processing_baseline", "0"))
    except (TypeError, ValueError):
        base = 0
    return 1e-4, (-0.1 if base >= 4 else 0.0)


S2_BANDS = {"blue": "blue", "green": "green", "red": "red", "nir": "nir", "nir08": "nir08",
            "swir1": "swir16", "swir2": "swir22", "scl": "scl"}


def _dem_tile(props, item_id):
    m = re.search(r"([NS]\d{2})_\d{2}_([EW]\d{3})", item_id)
    return f"{m.group(1)} {m.group(2)}" if m else "-"


CONFIG = StacConfig(
    url="https://earth-search.aws.element84.com/v1",
    auth=Auth(),
    collections=[
        Collection("Sentinel-2 L2A – Collection 1 (10 m, 2015–today)", ("sentinel-2-c1-l2a",), "optical",
                   S2_BANDS, res=10, start="2015-06-27", location=_tile, scale=_s2_scale,
                   note="Re-processed, consistent Sentinel-2 archive. Recommended."),
        Collection("Sentinel-2 L2A – original catalogue (10 m)", ("sentinel-2-l2a",), "optical",
                   S2_BANDS, res=10, start="2015-06-27", location=_tile, scale=_s2_scale),
        Collection("Copernicus DEM 30 m – elevation", ("cop-dem-glo-30",), "dem",
                   {"elevation": "data"}, res=30, cloud_prop=None, static=True, location=_dem_tile),
        Collection("Copernicus DEM 90 m – elevation", ("cop-dem-glo-90",), "dem",
                   {"elevation": "data"}, res=90, cloud_prop=None, static=True, location=_dem_tile),
    ],
    help="Open data on Amazon S3, indexed by Earth Search. No account needed.",
)
