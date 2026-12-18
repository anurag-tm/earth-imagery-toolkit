"""
Generic page for STAC-based providers (AWS, Planetary Computer, NASA, ...).
Same steps as the other pages:
  1. Area of interest  2. Which data  3. Results  4. Download & process
"""
import importlib
import os
import time
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core import geo_common as gc
from core import registry
from providers.stac import engine as eng

CLIP_MODE = "Only my area – clipped straight from the cloud (fast, small files)"
FULL_MODE = "Full files – whole scenes (selected bands)"


def render(pid):
    prov = registry.get(pid)
    cfg = importlib.import_module(prov.stac).CONFIG
    CFG = gc.Settings(pid)
    ss = st.session_state
    K = f"{pid}_"
    last_file = os.path.join(gc.APP_DIR, f"{pid}_last_search.json")

    # ------------------------------------------------ sidebar: login
    with st.sidebar:
        st.header("Login")
        cfg.auth.sidebar(CFG)

    # ------------------------------------------------ 1. area
    aoi_geom, aoi_bounds = gc.aoi_widget(pid, CFG)

    # ------------------------------------------------ 2. data
    st.subheader("2. Which data?")
    labels = [c.label for c in cfg.collections]
    c1, c2 = st.columns([2, 1])
    lab = c1.selectbox("Dataset", labels, key=K + "col",
                       index=labels.index(CFG.get("col")) if CFG.get("col") in labels else 0)
    CFG.set(col=lab)
    col = cfg.collections[labels.index(lab)]
    if col.note:
        c2.caption(col.note)
    max_cloud = None
    d0 = d1 = None
    if col.static:
        st.caption("Elevation data have no dates: all tiles covering your area are joined into one file.")
        d0, d1 = date(2000, 1, 1), date.today()
    else:
        c1, c2, c3 = st.columns(3)
        first = date.fromisoformat(col.start)
        try:
            s0 = date.fromisoformat(CFG.get("start", (date.today() - timedelta(days=90)).isoformat()))
            s1 = date.fromisoformat(CFG.get("end", date.today().isoformat()))
        except ValueError:
            s0, s1 = date.today() - timedelta(days=90), date.today()
        s0, s1 = min(max(s0, first), date.today()), min(max(s1, first), date.today())
        d0 = c1.date_input("Start date", s0, min_value=first, max_value=date.today(),
                           format="DD/MM/YYYY", key=K + "d0")
        d1 = c2.date_input("End date", s1, min_value=first, max_value=date.today(),
                           format="DD/MM/YYYY", key=K + "d1")
        CFG.set(start=d0.isoformat(), end=d1.isoformat())
        if col.cloud_prop:
            max_cloud = c3.slider("Max cloud cover (%)", 0, 100, int(CFG.get("cloud", 30)), key=K + "cloud")
            CFG.set(cloud=max_cloud)
        if d0 > d1:
            st.error("Start date must be before the end date.")

    if st.button("🔍 Search", type="primary", disabled=not (aoi_geom and (col.static or d0 <= d1)), key=K + "search"):
        prog = st.progress(0.0, text="Searching the catalogue...")
        try:
            found = eng.search(cfg, col, aoi_geom, d0, d1, max_cloud,
                               progress=lambda n, tot: prog.progress(
                                   min(n / tot, 1.0) if tot else 0.5, text=f"Found {n}" + (f" of {tot}" if tot else "") + "..."))
            for it in found:
                it["cover"] = gc.cover_pct(it["footprint"], aoi_geom) if it["footprint"] else None
            found = [it for it in found if it["cover"] is None or it["cover"] > 0]
            ss[K + "found"] = {"col": lab, "items": found}
            gc.save_json(last_file, {"time": time.strftime("%d/%m/%Y %H:%M"), "col": lab, "items": found})
        except Exception as e:
            st.error(str(e))
            ss[K + "found"] = {"col": lab, "items": []}
        prog.empty()
    if K + "found" not in ss:
        last = gc.load_json(last_file)
        if last and last.get("items") and last.get("col") == lab:
            ss[K + "found"] = {"col": lab, "items": last["items"]}
            st.caption(f"↩️ Showing your last search from {last.get('time')}. Click Search to refresh.")

    res = ss.get(K + "found")
    if not res or res["col"] != lab:
        return
    items = res["items"]
    if not items:
        st.info("Nothing found. Try a longer period, a higher cloud limit or a bigger area.")
        return

    # ------------------------------------------------ 3. results
    st.subheader(f"3. Results – {len(items)} {'tiles' if col.static else 'scenes'}")
    rows = [{"Select": bool(col.static), "Date": it["date"], "Location": it["location"],
             "AOI covered %": it.get("cover"),
             "Cloud %": round(it["cloud"]) if it["cloud"] is not None else None,
             "Platform": it["platform"], "ID": it["id"]} for it in items]
    df = pd.DataFrame(rows)
    if col.static:
        df = df.drop(columns=["Date", "Cloud %"])
    c1, c2 = st.columns([2, 1])
    locs = sorted(df["Location"].unique())
    pick = c1.multiselect("Show only these locations (same tile / path-row / orbit = same area)", locs,
                          key=K + "locs")
    if pick:
        df = df[df["Location"].isin(pick)]
    if c2.checkbox("Select all shown", value=bool(col.static), key=K + "all"):
        df["Select"] = True
    ed = st.data_editor(df, hide_index=True, width="stretch",
                        disabled=[c for c in df.columns if c != "Select"], key=K + "tbl")
    chosen_ids = list(ed[ed["Select"]]["ID"])
    by_id = {it["id"]: it for it in items}
    chosen = [by_id[i] for i in chosen_ids]
    if chosen and not col.static and st.toggle("Show previews of ticked scenes", key=K + "prev"):
        with st.spinner("Loading previews..."):
            gc.quicklook_grid([(f"{it['date']} · {it['location']}", eng.fetch_preview(cfg, it, col))
                               for it in chosen[:8]])
        st.caption("Previews show the whole scene, not only your area.")

    # ------------------------------------------------ 4. download & process
    st.subheader("4. Download & process")
    if not gc.gdal_ok():
        st.error("This step needs GDAL: run install_windows.bat again (or conda install -c conda-forge gdal).")
        return
    modes = [CLIP_MODE, FULL_MODE]
    mode = st.radio("How?", modes, key=K + "mode",
                    index=1 if CFG.get("mode") == "full" else 0,
                    captions=["Reads only your area out of the cloud files. Tiles from the same day "
                              "are joined into one image. Recommended.",
                              "Downloads the complete band files of each scene; then optional clip "
                              "and products on your PC."])
    CFG.set(mode="full" if mode == FULL_MODE else "clip")
    prods_all = eng.products_for(col)
    saved_p = [p for p in CFG.get(f"prods_{lab}", list(prods_all)[:1]) if p in prods_all]
    c1, c2 = st.columns(2)
    prods = c1.multiselect("Make these products", list(prods_all), default=saved_p, key=K + "prods",
                           help="Colour images are 8-bit RGB GeoTIFFs; indices are Float32 (-9999 = no data). "
                                "Values are converted to reflectance first.")
    need = eng.needed_bands(col, prods)
    all_b = list(col.bands)
    saved_b = [b for b in CFG.get(f"bands_{lab}", []) if b in all_b]
    extra = c2.multiselect("Also save these bands", all_b, default=saved_b, key=K + "bands",
                           help="Bands needed for the products are always included.")
    bands = [b for b in all_b if b in set(need) | set(extra)]
    CFG.set(**{f"prods_{lab}": prods, f"bands_{lab}": extra})
    c1, c2 = st.columns(2)
    out_dir = c1.text_input("Save to folder", value=CFG.get("out_dir", os.path.join(os.getcwd(), f"{pid}_downloads")),
                            key=K + "out")
    n_par = c2.number_input("Jobs at the same time", 1, cfg.max_parallel, int(CFG.get("parallel", 4)), 1,
                            key=K + "par")
    CFG.set(out_dir=out_dir, parallel=int(n_par))
    clip_full = True
    if mode == FULL_MODE:
        clip_full = st.checkbox("After download: clip to my area (products are made from the clipped bands)",
                                value=CFG.get("clip_full", True), key=K + "clipfull")
        CFG.set(clip_full=clip_full)
    st.caption(f"Bands: {', '.join(bands) if bands else '—'}")

    groups = eng.group_by_date(chosen, col)
    n_out = len(groups) if mode == CLIP_MODE else len(chosen)
    label = (f"⬇️ Get {n_out} image{'s' if n_out != 1 else ''} for my area" if mode == CLIP_MODE
             else f"⬇️ Download {len(chosen)} scene(s)")
    if not st.button(label, type="primary", disabled=not (chosen and bands), key=K + "go"):
        return
    if not cfg.auth.ready():
        st.error("Log in from the sidebar first - this provider needs a login to read files.")
        return
    os.makedirs(out_dir, exist_ok=True)
    cshort = gc.safe_name(lab.split(" – ")[0].split("(")[0])

    if mode == CLIP_MODE:
        jobs = []
        for gkey, its in sorted(groups.items(), reverse=True):
            base = f"{gkey if not col.static else 'DEM'}_{cshort}"
            od = os.path.join(out_dir, base)

            def fn(sink, its=its, base=base, od=od):
                paths, rep = eng.clip_from_cloud(cfg, col, its, bands, aoi_geom, od, base, sink)
                if not paths:
                    return False, "; ".join(rep) or "Nothing read"
                scale = {b: eng.band_scale(its[0], col, b) for b in paths}
                if prods:
                    sink.write("making products...")
                    rep += eng.make_products(paths, col, prods, od, base, scale)
                return True, f"{len(paths)} band(s) -> {od}" + ("; " + "; ".join(rep) if rep else "")
            jobs.append((base, fn))
        res_ = gc.run_jobs(jobs, int(n_par), "Reading your area from the cloud")
    else:
        got = {}
        jobs = []
        for it in chosen:
            def fn(sink, it=it):
                paths, rep = eng.full_download(cfg, col, it, bands, out_dir, sink)
                if len(paths) < len(bands):
                    return False, "; ".join(rep) or "Download failed"
                got[it["id"]] = paths
                return True, f"{len(paths)} file(s) saved"
            jobs.append((it["id"][:70], fn))
        st.markdown("**Step 1 - downloading**")
        res_ = gc.run_jobs(jobs, int(n_par), "Downloading")
        if got and (clip_full or prods):
            st.markdown("**Step 2 - clip / products**")
            pjobs = []
            for iid, paths in got.items():
                it = by_id[iid]

                def pfn(sink, it=it, paths=paths):
                    base = f"{it['date']}_{gc.safe_name(it['location'])}_{cshort}"
                    od = os.path.join(out_dir, base + ("_clip" if clip_full else "_products"))
                    rep = []
                    work = paths
                    if clip_full:
                        sink.write("clipping...")
                        rep += gc.process_bands(paths, base, od, aoi_geom, True, [], {})
                        work = {b: os.path.join(od, f"{base}_{b}_clip.tif") for b in paths
                                if os.path.exists(os.path.join(od, f"{base}_{b}_clip.tif"))}
                    if prods and work:
                        os.makedirs(od, exist_ok=True)
                        sink.write("making products...")
                        rep += eng.make_products(work, col, prods, od, base + ("_clip" if clip_full else ""),
                                                 {b: eng.band_scale(it, col, b) for b in work})
                    return True, "; ".join(rep) or "done"
                pjobs.append((iid[:70], pfn))
            gc.run_jobs(pjobs, 2, "Processing")
    n_ok = sum(ok for ok, _ in res_.values())
    (st.success if n_ok == len(res_) else st.warning)(
        f"{n_ok} of {len(res_)} finished – files in {out_dir}"
        + ("" if n_ok == len(res_) else ". Click the button again to retry the others."))
