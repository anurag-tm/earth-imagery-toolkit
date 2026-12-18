"""
NASA Earthdata - Harmonized Landsat Sentinel-2 (HLS) via CMR-STAC (LP DAAC).
Searching is open; reading/downloading files needs a free Earthdata Login token.
Docs: https://www.earthdata.nasa.gov/data/earthdata-login
"""
import re
import threading

import requests

from core import geo_common as gc
from providers.stac.engine import Auth, Collection, StacConfig

URS = "https://urs.earthdata.nasa.gov"


class EarthdataAuth(Auth):
    needs_login_for_download = True

    def __init__(self):
        self.lock = threading.Lock()
        self.token = None
        self.user = None
        self.tried = False

    def ready(self):
        return bool(self.token)

    def headers(self, force=False):
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def gdal_headers(self):
        return f"Authorization: Bearer {self.token}" if self.token else ""

    def login_password(self, user, pwd):
        """Get (or create) an Earthdata token with username + password."""
        try:
            r = requests.post(f"{URS}/api/users/find_or_create_token", auth=(user, pwd), timeout=60)
        except requests.RequestException as e:
            return f"Could not reach Earthdata Login: {e}"
        if r.status_code != 200:
            return f"Earthdata Login refused (HTTP {r.status_code}). Check username/password."
        tok = (r.json() or {}).get("access_token")
        if not tok:
            return "Earthdata Login gave no token."
        self.token, self.user = tok, user
        return None

    def sidebar(self, cfg):
        import streamlit as st
        if not self.tried:
            self.tried = True
            if cfg.get("remember"):
                self.token = gc.secret_load("earthdata:token") or None
                self.user = cfg.get("remember_user")
        st.markdown("**Earthdata login** — needed to read or download files (searching is open)")
        if self.token:
            st.success(f"Logged in{(' as ' + self.user) if self.user else ''} (token active)")
            if st.button("Log out", key="nasa_logout"):
                self.token = None
                st.rerun()
            if cfg.get("remember") and st.button("Log out and forget me", key="nasa_forget"):
                gc.secret_delete("earthdata:token")
                cfg.set(remember=False, remember_user=None)
                self.token = None
                st.rerun()
            return
        with st.expander("First time? (free, 2 minutes)"):
            st.markdown("1. Register at [urs.earthdata.nasa.gov](https://urs.earthdata.nasa.gov/users/new).\n"
                        "2. Log in below with your username and password, **or** create a token "
                        "under *Generate Token* in your Earthdata profile and paste it.")
        how = st.radio("Log in with", ["Username + password", "Token"], horizontal=True, key="nasa_how")
        with st.form("nasa_login"):
            if how == "Token":
                tok = st.text_input("Earthdata token", type="password")
            else:
                u = st.text_input("Earthdata username", value=cfg.get("remember_user") or "")
                p = st.text_input("Password", type="password")
            rem = st.checkbox("Remember me on this PC", disabled=not gc.has_keyring(),
                              help="The token is saved in Windows Credential Manager.")
            if st.form_submit_button("Log in"):
                if how == "Token":
                    err = None if tok.strip() else "Paste a token."
                    if not err:
                        self.token, self.user = tok.strip(), None
                else:
                    err = self.login_password(u.strip(), p)
                if err:
                    st.error(err)
                else:
                    if rem and gc.secret_save("earthdata:token", self.token):
                        cfg.set(remember=True, remember_user=self.user)
                    st.rerun()


def _tile(props, item_id):
    m = re.search(r"\.T(\d{2}[A-Z]{3})\.", item_id)
    return f"Tile {m.group(1)}" if m else "-"


def _hls_scale(item, band):
    return 1e-4, 0.0              # HLS surface reflectance scale factor


CONFIG = StacConfig(
    url="https://cmr.earthdata.nasa.gov/stac/LPCLOUD",
    auth=EarthdataAuth(),
    server_cloud_filter=False,       # CMR-STAC has no "query" extension: filtered here
    collections=[
        Collection("HLS Sentinel-2 (S30) – 30 m, 2015–today", ("HLSS30_2.0", "HLSS30.v2.0"), "optical",
                   {"blue": "B02", "green": "B03", "red": "B04", "nir": "B08", "nir08": "B8A",
                    "swir1": "B11", "swir2": "B12", "fmask": "Fmask"},
                   res=30, start="2015-11-28", location=_tile, scale=_hls_scale,
                   preview=("browse", "thumbnail"),
                   note="Sentinel-2 adjusted to match Landsat: same 30 m grid and reflectance scale."),
        Collection("HLS Landsat (L30) – 30 m, 2013–today", ("HLSL30_2.0", "HLSL30.v2.0"), "optical",
                   {"blue": "B02", "green": "B03", "red": "B04", "nir": "B05",
                    "swir1": "B06", "swir2": "B07", "fmask": "Fmask"},
                   res=30, start="2013-04-11", location=_tile, scale=_hls_scale,
                   preview=("browse", "thumbnail"),
                   note="Landsat 8-9 on the same grid as HLS Sentinel-2: easy to combine for dense time series."),
    ],
    help="NASA LP DAAC Harmonized Landsat-Sentinel. Free Earthdata account needed for files.",
)
