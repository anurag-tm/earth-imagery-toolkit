"""
Microsoft Planetary Computer (STAC).  Public data; file links need a short-lived SAS token
that anyone can get (an optional subscription key raises the rate limits).
Docs: https://planetarycomputer.microsoft.com/docs/concepts/sas
"""
import threading
import time
from datetime import datetime

import requests

from core import geo_common as gc
from providers.stac.engine import Auth, Collection, StacConfig

TOKEN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}"
BLOB_HOSTS = (".blob.core.windows.net",)     # links that need a SAS token


class PlanetaryAuth(Auth):
    """Adds a SAS token to Azure Blob links; tokens are cached per collection."""

    def __init__(self):
        self.lock = threading.Lock()
        self.key = None
        self.tokens = {}          # collection -> (token, expiry epoch)

    def sidebar(self, cfg):
        import streamlit as st
        st.success("No login needed – Planetary Computer data are open.")
        if self.key is None and cfg.get("remember_key"):
            self.key = gc.secret_load("planetary:key") or None
        with st.expander("Optional: subscription key (higher speed limits)"):
            st.caption("Not needed for normal use. If you have a Planetary Computer subscription "
                       "key, paste it here.")
            k = st.text_input("Subscription key", type="password", value="", key="pc_key")
            c1, c2 = st.columns(2)
            if c1.button("Save key", disabled=not k):
                self.key, self.tokens = k.strip(), {}
                if gc.secret_save("planetary:key", self.key):
                    cfg.set(remember_key=True)
                st.rerun()
            if self.key and c2.button("Remove key"):
                gc.secret_delete("planetary:key")
                cfg.set(remember_key=False)
                self.key, self.tokens = None, {}
                st.rerun()
            if self.key:
                st.caption("🔑 Key active.")

    def token(self, collection):
        with self.lock:
            tok, exp = self.tokens.get(collection, (None, 0))
            if tok and time.time() < exp - 300:
                return tok
            hdr = {"Ocp-Apim-Subscription-Key": self.key} if self.key else {}
            r = requests.get(TOKEN_URL.format(collection=collection), headers=hdr, timeout=30)
            if r.status_code != 200:
                raise RuntimeError(f"Planetary Computer token refused (HTTP {r.status_code}): {r.text[:150]}")
            js = r.json()
            tok = js["token"]
            try:
                exp = datetime.fromisoformat(js.get("msft:expiry", "").replace("Z", "+00:00")).timestamp()
            except ValueError:
                exp = time.time() + 1800
            self.tokens[collection] = (tok, exp)
            return tok

    def sign(self, href, collection_id):
        if href and any(h in href for h in BLOB_HOSTS) and "sig=" not in href:
            return href + ("&" if "?" in href else "?") + self.token(collection_id)
        return href


def _s2_tile(props, item_id):
    t = props.get("s2:mgrs_tile")
    return f"Tile {t}" if t else "-"


def _s2_scale(item, band):
    try:
        base = float(item["props"].get("s2:processing_baseline", "0"))
    except (TypeError, ValueError):
        base = 0
    return 1e-4, (-0.1 if base >= 4 else 0.0)


def _wrs(props, item_id):
    p, r = props.get("landsat:wrs_path"), props.get("landsat:wrs_row")
    return f"Path {p} / Row {r}" if p and r else "-"


def _landsat_scale(item, band):
    return 2.75e-5, -0.2          # Collection 2 Level-2 surface reflectance


def _orbit(props, item_id):
    o, d = props.get("sat:relative_orbit"), str(props.get("sat:orbit_state", ""))[:3].title()
    return f"Orbit {o} {d}".strip() if o else "-"


def _dem_tile(props, item_id):
    import re
    m = re.search(r"([NS]\d{2})_\d{2}_([EW]\d{3})", item_id)
    return f"{m.group(1)} {m.group(2)}" if m else "-"


CONFIG = StacConfig(
    url="https://planetarycomputer.microsoft.com/api/stac/v1",
    auth=PlanetaryAuth(),
    collections=[
        Collection("Sentinel-2 L2A (10 m, 2015–today)", ("sentinel-2-l2a",), "optical",
                   {"blue": "B02", "green": "B03", "red": "B04", "nir": "B08", "nir08": "B8A",
                    "swir1": "B11", "swir2": "B12", "scl": "SCL"},
                   res=10, start="2015-06-27", location=_s2_tile, scale=_s2_scale,
                   preview=("rendered_preview", "preview", "thumbnail")),
        Collection("Landsat 4–9 Collection 2 Level-2 (30 m, 1982–today)", ("landsat-c2-l2",), "optical",
                   {"blue": "blue", "green": "green", "red": "red", "nir": "nir08",
                    "swir1": "swir16", "swir2": "swir22", "qa": "qa_pixel"},
                   res=30, start="1982-08-22", location=_wrs, scale=_landsat_scale,
                   preview=("rendered_preview", "thumbnail"),
                   note="Landsat 4-9 in one collection: band names are harmonised, so TCC/FCC/NDSI "
                        "work the same for every sensor."),
        Collection("Sentinel-1 RTC – radar, terrain corrected (10 m)", ("sentinel-1-rtc",), "sar",
                   {"vv": "vv", "vh": "vh"}, res=10, cloud_prop=None, start="2014-10-10",
                   location=_orbit, preview=("rendered_preview", "thumbnail"),
                   note="Radiometrically terrain-corrected gamma0 (linear). Good for glaciers and slopes."),
        Collection("Copernicus DEM 30 m – elevation", ("cop-dem-glo-30",), "dem",
                   {"elevation": "data"}, res=30, cloud_prop=None, static=True, location=_dem_tile),
    ],
    help="Open data on Azure, with free short-lived access tokens.",
)
