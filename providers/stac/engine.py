"""
Generic STAC engine used by every STAC-based provider (AWS Earth Search, Microsoft
Planetary Computer, NASA CMR-STAC, ...).

A provider only describes itself with a StacConfig (catalogue URL, collections, band
names, login).  This module does the rest:
  * search (paging, cloud filter, AOI filter)
  * previews
  * "clip from the cloud": read only the AOI out of Cloud-Optimised GeoTIFFs (GDAL /vsicurl/)
  * full-file downloads (resumable)
  * products: TCC / FCC / SWIR / NDVI / NDSI / NDWI, SAR dB + colour, DEM hillshade / slope
"""
import json
import math
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import requests

from core import geo_common as gc

# GDAL settings for fast, robust reading of remote Cloud-Optimised GeoTIFFs
_GDAL_OPTS = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "GDAL_HTTP_MAX_RETRY": "5",
    "GDAL_HTTP_RETRY_DELAY": "3",
    "GDAL_HTTP_MERGE_CONSECUTIVE_RANGES": "YES",
    "GDAL_HTTP_MULTIPLEX": "YES",
    "VSI_CACHE": "TRUE",
    "GDAL_CACHEMAX": "512",
}


def _gdal():
    from osgeo import gdal
    gdal.UseExceptions()
    for k, v in _GDAL_OPTS.items():
        if gdal.GetConfigOption(k) is None:
            gdal.SetConfigOption(k, v)
    return gdal


# ============================================================ configuration objects
@dataclass
class Collection:
    """One dataset of a STAC provider, described with common band names."""
    label: str                      # shown in the UI
    ids: tuple                      # STAC collection id(s); later ones are fallbacks
    kind: str                       # "optical" | "sar" | "dem"
    bands: dict                     # common name -> asset key, e.g. {"red": "B04"}
    res: float                      # output pixel size in metres for "clip from cloud"
    cloud_prop: Optional[str] = "eo:cloud_cover"
    start: str = "1982-01-01"       # earliest date offered in the UI
    location: Optional[Callable] = None   # props -> "Tile 43SFT" etc.
    scale: Optional[Callable] = None      # (item, band) -> (gain, offset) fallback
    preview: tuple = ("thumbnail", "rendered_preview", "preview", "browse")
    static: bool = False            # True for DEMs: no dates, all tiles merged
    note: str = ""


@dataclass
class StacConfig:
    url: str                        # STAC API root (…/v1)
    collections: list
    auth: object                    # an Auth instance (see below)
    page_size: int = 100
    server_cloud_filter: bool = True   # STAC "query" extension supported
    max_parallel: int = 8
    help: str = ""


# ============================================================ logins
class Auth:
    """No login (public data). Providers override what they need."""
    needs_login_for_download = False

    def sidebar(self, cfg):           # Streamlit widgets in the sidebar
        import streamlit as st
        st.success("No login needed – these data are open.")

    def ready(self):
        return True

    def sign(self, href, collection_id):   # e.g. add a SAS token
        return s3_to_https(href)

    def headers(self, force=False):     # for requests (downloads, previews)
        return {}

    def gdal_headers(self):             # "Header: value" lines for GDAL /vsicurl/
        return ""


def s3_to_https(href):
    """s3://bucket/key -> https://bucket.s3.amazonaws.com/key (public buckets)."""
    if href and href.startswith("s3://"):
        b, _, k = href[5:].partition("/")
        return f"https://{b}.s3.amazonaws.com/{k}"
    return href


# ============================================================ search
def _simplify(geom, max_pts=150):
    from shapely.geometry import mapping, shape
    g = shape(geom)
    if g.geom_type == "MultiPolygon":
        g = g.convex_hull
    tol = 0.0005
    while g.geom_type == "Polygon" and len(g.exterior.coords) > max_pts and tol < 0.5:
        g = g.simplify(tol, preserve_topology=True)
        tol *= 2
    return json.loads(json.dumps(mapping(g)))


def search(cfg, col, geom, start, end, max_cloud=None, max_items=2000, progress=None, session=None):
    """Search one collection. Returns normalised items (newest first)."""
    http = session or requests
    body = {"intersects": _simplify(geom), "limit": cfg.page_size}
    if not col.static:
        body["datetime"] = f"{start:%Y-%m-%d}T00:00:00Z/{end:%Y-%m-%d}T23:59:59Z"
    if max_cloud is not None and col.cloud_prop and cfg.server_cloud_filter:
        body["query"] = {col.cloud_prop: {"lte": float(max_cloud)}}
    last_err = None
    for cid in col.ids:
        out, seen = [], set()
        req = dict(body, collections=[cid])
        url, method = cfg.url.rstrip("/") + "/search", "POST"
        try:
            while url and len(out) < max_items:
                hdr = {"Accept": "application/geo+json"}
                hdr.update(cfg.auth.headers() if getattr(cfg.auth, "search_with_token", False) else {})
                r = (http.post(url, json=req, headers=hdr, timeout=120) if method == "POST"
                     else http.get(url, headers=hdr, timeout=120))
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                js = r.json()
                for f in js.get("features", []):
                    if f.get("id") not in seen:
                        seen.add(f.get("id"))
                        out.append(normalise(f, col, cid))
                if progress:
                    progress(len(out), (js.get("context") or {}).get("matched") or js.get("numberMatched"))
                nxt = next((l for l in js.get("links", []) if l.get("rel") == "next"), None)
                if not nxt or not js.get("features"):
                    break
                url = nxt.get("href")
                method = (nxt.get("method") or "GET").upper()
                if method == "POST":
                    nb = nxt.get("body")
                    req = ({**req, **nb} if nxt.get("merge") else nb) if nb else req
                time.sleep(0.15)
        except (RuntimeError, requests.RequestException, ValueError) as e:
            last_err = e
            if out:
                break
            continue          # try the next collection id
        if out or cid == col.ids[-1]:
            break
    else:
        out = []
    if not out and last_err:
        raise RuntimeError(f"Search failed - {last_err}")
    # client-side filters (some catalogues ignore "query")
    if max_cloud is not None and col.cloud_prop:
        out = [i for i in out if i["cloud"] is None or i["cloud"] <= max_cloud]
    out.sort(key=lambda i: i["datetime"], reverse=True)
    return out


def normalise(f, col, cid):
    p = f.get("properties") or {}
    dt = p.get("datetime") or p.get("start_datetime") or ""
    try:
        cloud = float(p.get(col.cloud_prop)) if col.cloud_prop and p.get(col.cloud_prop) is not None else None
    except (TypeError, ValueError):
        cloud = None
    assets = {}
    for k, a in (f.get("assets") or {}).items():
        rb = (a.get("raster:bands") or [{}])[0] if isinstance(a.get("raster:bands"), list) else {}
        assets[k] = {"href": a.get("href"), "type": a.get("type", ""),
                     "scale": a.get("raster:scale", rb.get("scale")),
                     "offset": a.get("raster:offset", rb.get("offset"))}
    loc = "-"
    try:
        loc = col.location(p, f.get("id", "")) if col.location else "-"
    except Exception:
        pass
    return {"id": f.get("id"), "collection": f.get("collection") or cid, "datetime": dt,
            "date": dt[:10], "cloud": cloud, "footprint": f.get("geometry"), "props": p,
            "assets": assets, "location": loc or "-",
            "platform": str(p.get("platform") or p.get("constellation") or "")}


def preview_url(item, col):
    for k in col.preview:
        a = item["assets"].get(k)
        if a and a.get("href"):
            return a["href"]
    return None


def fetch_preview(cfg, item, col):
    url = preview_url(item, col)
    if not url:
        return None
    url = cfg.auth.sign(url, item["collection"])
    for hdr in ({}, cfg.auth.headers()):
        try:
            r = requests.get(url, headers=hdr, timeout=40)
            if r.status_code == 200 and r.content[:3] in (b"\xff\xd8\xff", b"\x89PN"):
                return r.content
        except requests.RequestException:
            pass
    return None


def group_by_date(items, col):
    """Images taken on the same day (and pass, for radar) are joined into one output."""
    groups = {}
    for it in items:
        key = "all" if col.static else it["date"]
        if col.kind == "sar":
            key += "_" + str(it["props"].get("sat:orbit_state", ""))[:3].lower()
        groups.setdefault(key, []).append(it)
    return groups


# ============================================================ scaling
def band_scale(item, col, band):
    """(gain, offset) to turn stored numbers into reflectance."""
    a = item["assets"].get(col.bands.get(band, ""), {})
    if a.get("scale") is not None:
        return float(a["scale"]), float(a.get("offset") or 0.0)
    if col.scale:
        return col.scale(item, band)
    return 1.0, 0.0


# ============================================================ products
OPTICAL_PRODUCTS = {
    "TCC – true colour": ("rgb", ("red", "green", "blue")),
    "FCC – false colour (NIR-Red-Green)": ("rgb", ("nir", "red", "green")),
    "SWIR – snow/ice & geology": ("rgb", ("swir2", "nir", "red")),
    "NDVI – vegetation": ("nd", ("nir", "red")),
    "NDSI – snow & glaciers": ("nd", ("green", "swir1")),
    "NDWI – water & glacial lakes": ("nd", ("green", "nir")),
}
SAR_PRODUCTS = {
    "Backscatter in dB (each polarisation)": ("db", ()),
    "SAR colour composite (co-pol, cross-pol, ratio)": ("sarrgb", ()),
}
DEM_PRODUCTS = {
    "Hillshade": ("hillshade", ()),
    "Slope (degrees)": ("slope", ()),
}


def products_for(col):
    if col.kind == "sar":
        return SAR_PRODUCTS
    if col.kind == "dem":
        return DEM_PRODUCTS
    return {k: v for k, v in OPTICAL_PRODUCTS.items() if all(b in col.bands for b in v[1])}


def needed_bands(col, products):
    need = set()
    for p in products:
        kind, args = products_for(col)[p]
        need.update(args)
    if col.kind in ("sar", "dem"):
        need.update(col.bands)
    return [b for b in col.bands if b in need]


def short_name(text):
    return gc.safe_name(text.split("–")[0].split("(")[0])


def make_products(bands, col, products, out_dir, base, scale):
    """bands = {common name: local GeoTIFF}. Returns report lines."""
    import numpy as np
    gdal = _gdal()
    rep = []
    recipes = {short_name(k): v for k, v in OPTICAL_PRODUCTS.items()}
    for p in products:
        kind, args = products_for(col)[p]
        tag = short_name(p)
        out = os.path.join(out_dir, f"{base}_{tag}.tif")
        try:
            if kind in ("rgb", "nd"):
                rep += gc.process_bands(bands, base, out_dir, None, False, [tag],
                                        {tag: recipes[tag]}, scale=scale)
            elif kind == "db":
                for b, path in bands.items():
                    o = os.path.join(out_dir, f"{base}_{b.upper()}_dB.tif")
                    _db(path, o)
                    rep.append(f"{b.upper()} dB: {os.path.basename(o)}")
            elif kind == "sarrgb":
                pols = [b for b in bands]
                if len(pols) < 2:
                    rep.append("SAR colour needs two polarisations")
                    continue
                _sar_rgb(bands[pols[0]], bands[pols[1]], out)
                rep.append(f"SAR colour: {os.path.basename(out)}")
            elif kind in ("hillshade", "slope"):
                src = next(iter(bands.values()))
                opts = (dict(zFactor=1, azimuth=315, altitude=45, computeEdges=True)
                        if kind == "hillshade" else dict(computeEdges=True))
                gdal.DEMProcessing(out, src, kind, creationOptions=["COMPRESS=DEFLATE", "TILED=YES"], **opts)
                rep.append(f"{tag}: {os.path.basename(out)}")
        except Exception as e:
            rep.append(f"{tag} failed: {e}")
    return rep


def _db(src, out, block_rows=1024):
    import numpy as np
    gdal = _gdal()
    ds = gdal.Open(src)
    xs, ys = ds.RasterXSize, ds.RasterYSize
    o = gdal.GetDriverByName("GTiff").Create(out, xs, ys, 1, gdal.GDT_Float32,
                                             ["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES", "BIGTIFF=IF_SAFER"])
    o.SetGeoTransform(ds.GetGeoTransform()); o.SetProjection(ds.GetProjection())
    o.GetRasterBand(1).SetNoDataValue(-9999)
    for y in range(0, ys, block_rows):
        rows = min(block_rows, ys - y)
        a = ds.GetRasterBand(1).ReadAsArray(0, y, xs, rows).astype("float32")
        with np.errstate(divide="ignore", invalid="ignore"):
            d = 10 * np.log10(a)
        d[~np.isfinite(d) | (a <= 0)] = -9999
        o.GetRasterBand(1).WriteArray(d, 0, y)
    o = None


def _sar_rgb(co, cross, out, block_rows=1024):
    import numpy as np
    gdal = _gdal()
    a_ds, b_ds = gdal.Open(co), gdal.Open(cross)
    xs, ys = a_ds.RasterXSize, a_ds.RasterYSize
    o = gdal.GetDriverByName("GTiff").Create(out, xs, ys, 3, gdal.GDT_Byte,
                                             ["COMPRESS=DEFLATE", "TILED=YES", "PHOTOMETRIC=RGB", "BIGTIFF=IF_SAFER"])
    o.SetGeoTransform(a_ds.GetGeoTransform()); o.SetProjection(a_ds.GetProjection())
    for i in range(3):
        o.GetRasterBand(i + 1).SetNoDataValue(0)

    def sc(v, lo, hi):
        return np.clip((v - lo) / (hi - lo) * 254 + 1, 1, 255)
    for y in range(0, ys, block_rows):
        rows = min(block_rows, ys - y)
        a = a_ds.GetRasterBand(1).ReadAsArray(0, y, xs, rows).astype("float32")
        b = b_ds.GetRasterBand(1).ReadAsArray(0, y, xs, rows).astype("float32")
        valid = (a > 0) & (b > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            da, db = 10 * np.log10(np.where(valid, a, 1)), 10 * np.log10(np.where(valid, b, 1))
        for i, ch in enumerate((sc(da, -25, 0), sc(db, -32, -5), sc(da - db, 0, 15))):
            ch[~valid] = 0
            o.GetRasterBand(i + 1).WriteArray(ch.astype("uint8"), 0, y)
    o = None


# ============================================================ clip from the cloud
def clip_from_cloud(cfg, col, items, bands, aoi_geom, out_dir, base, sink=None):
    """Read only the AOI from the remote COGs of one date (all its tiles), one file per
    band, in the local UTM zone. Returns ({band: path}, report)."""
    from shapely.geometry import shape
    gdal = _gdal()
    os.makedirs(out_dir, exist_ok=True)
    g = shape(aoi_geom)
    epsg = gc.utm_epsg(g.centroid.x, g.centroid.y)
    cut = gc.write_aoi(aoi_geom, out_dir)
    hdrs = cfg.auth.gdal_headers()
    gdal.SetThreadLocalConfigOption("GDAL_HTTP_HEADERS", hdrs or None)
    out, rep = {}, []
    nodata = -32767 if col.kind == "dem" else 0
    try:
        for k, b in enumerate(bands, 1):
            srcs = []
            for it in items:
                a = it["assets"].get(col.bands[b])
                if a and a.get("href"):
                    srcs.append("/vsicurl/" + cfg.auth.sign(a["href"], it["collection"]))
            if not srcs:
                rep.append(f"{b}: not in this product")
                continue
            if sink:
                sink.write(f"reading {b} for your area ({k}/{len(bands)}) from the cloud...")
            dst = os.path.join(out_dir, f"{base}_{b}.tif")
            ds = gdal.Warp(dst, srcs, dstSRS=f"EPSG:{epsg}", xRes=col.res, yRes=col.res,
                           targetAlignedPixels=True, cutlineDSName=cut, cropToCutline=True,
                           dstNodata=nodata, srcNodata=None,
                           resampleAlg="bilinear" if col.kind != "optical" else "near",
                           multithread=True, warpOptions=["NUM_THREADS=2"],
                           creationOptions=["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=IF_SAFER"])
            ds = None
            out[b] = dst
            if sink:
                sink.progress(k / (len(bands) + 1))
    finally:
        gdal.SetThreadLocalConfigOption("GDAL_HTTP_HEADERS", None)
    return out, rep


# ============================================================ full files
def full_download(cfg, col, item, bands, out_dir, sink=None):
    """Download whole band files of one item. Returns ({band: path}, report)."""
    folder = os.path.join(out_dir, gc.safe_name(item["id"], 120))
    got, rep = {}, []
    for k, b in enumerate(bands, 1):
        a = item["assets"].get(col.bands[b])
        if not a or not a.get("href"):
            rep.append(f"{b}: not in this product")
            continue
        url = cfg.auth.sign(a["href"], item["collection"])
        name = os.path.basename(url.split("?")[0]) or f"{b}.tif"
        if os.path.exists(os.path.join(folder, name)):
            got[b] = os.path.join(folder, name)
            continue
        if sink:
            sink.write(f"file {k}/{len(bands)}: {name}")
        ok, msg, path = gc.download_file(url, folder, name, headers_fn=cfg.auth.headers if cfg.auth.headers() else None,
                                         sink=sink, follow_auth=False)
        if not ok:
            return got, rep + [f"{name}: {msg}"]
        got[b] = path
    return got, rep
