# 🌍 Earth Imagery Toolkit

**One app to search, preview, download and clip satellite data from six providers**, no coding needed. Pick the provider in a dropdown; the steps are the same everywhere.

*Includes Bhoonidhi, Copernicus, USGS, AWS Open Data, Microsoft Planetary Computer, and NASA Earthdata workflows.*

![App screenshot](docs/screenshot.png)

| Provider | Main data | Login | Special |
|---|---|---|---|
| 🛰️ **ISRO Bhoonidhi** | Resourcesat-2/2A LISS-IV (5.8 m), LISS-III, AWiFS | Free Bhoonidhi account | Compare window, processing of old ZIPs |
| 🌍 **Copernicus (CDSE)** | Sentinel-1/2/3/5P, Copernicus DEM | Free account (+ free API client) | Ready-made products made on Copernicus servers |
| 🗺️ **USGS EarthExplorer** | Landsat 1–9 since 1972, ASTER, SRTM, declassified … | Free ERS account + M2M token | Single-band downloads |
| ☁️ **AWS Open Data** | Sentinel-2 L2A (Collection 1), Copernicus DEM 30/90 m | **None** | Clip straight from the cloud |
| 🪐 **MS Planetary Computer** | Sentinel-2 L2A, Landsat 4–9 C2 L2, Sentinel-1 RTC, Copernicus DEM | **None** | Clip straight from the cloud, radar dB, DEM hillshade/slope |
| 🚀 **NASA Earthdata (HLS)** | Harmonized Landsat-Sentinel 30 m | Free Earthdata login | Landsat + Sentinel-2 on one grid |

> Not affiliated with NRSC/ISRO, ESA/EU, USGS, Amazon, Microsoft or NASA. Each provider's own terms of use apply. Badges in the app are simple monograms, not the providers' logos.

---

## What it can do

**Everywhere**

- **Provider dropdown** at the top of the sidebar. The window title, icon, colours, header and login panel change with it. The app opens with the provider you used last, and each provider has its own address (e.g. `/aws`) that you can bookmark.
- **Area of interest:** a point with a radius (circle) or size (square) in km, a bounding box, or your own shapefile / GeoJSON / GeoPackage in any projection. Your last file is remembered.
- **Results table** with date, location (tile, path/row or orbit), % of your area covered and cloud %, plus previews before downloading.
- **Products:** TCC (true colour), FCC (false colour), SWIR (snow/ice), NDVI, NDSI (snow & glaciers) and NDWI (water & glacial lakes). Values are converted to reflectance first, using each provider's scale and offset.
- **Parallel, resumable downloads** with live progress. Click again after an interruption: finished files are skipped.
- **Remembers everything:** settings, last area and last results per provider, and optional "Remember me" logins stored in Windows Credential Manager.

**Per provider**

- **Bhoonidhi:** cloud cover from the metadata file or estimated from the quick-look, any date range (split into yearly searches), a compare window, and processing of old ZIPs. See [ISRO Bhoonidhi](#isro-bhoonidhi).
- **AWS / Planetary Computer / NASA:** *clip straight from the cloud*. The app reads only your area out of Cloud-Optimised GeoTIFFs, so 20 km around a glacier is a few MB, not a 1 GB scene. Tiles from the same day are joined into one image. Radar gets dB and colour composites; DEMs get hillshade and slope.
- **Copernicus:** ready-made images processed on Copernicus servers, or full SAFE products.
- **USGS:** full product bundles or only the bands you need.

---

## 1. Before you start

1. **An account for the providers you want** (all free; AWS and Planetary Computer need none). See each provider's guide below: [Bhoonidhi](#isro-bhoonidhi) · [Copernicus](#copernicus) · [USGS](#usgs-earthexplorer) · [AWS](#aws-open-data) · [Planetary Computer](#microsoft-planetary-computer) · [NASA](#nasa-earthdata-hls).
2. **Miniconda (free) or Anaconda.** If you don't have either, install Miniconda: <https://docs.conda.io/en/latest/miniconda.html>. The default options are fine.

---

## 2. Install (Windows, the easy way)

1. On this page click the green **`Code`** button → **`Download ZIP`**, then unzip it (for example to `C:\Users\<you>\earth-imagery-toolkit`).
2. Open the folder and **double-click `install_windows.bat`**.
   The first install takes 5–15 minutes. Wait until it says *"Install finished"*.
3. **Double-click `run_windows.bat`.** The app opens in your web browser.
   Keep the black window open while you use the app; close it to stop the app.

That's it. From now on you only need **`run_windows.bat`**.

> 💡 Right-click `run_windows.bat` → *Send to* → *Desktop (create shortcut)* to get a desktop icon.

<details>
<summary><b>Install using Anaconda Prompt instead (if the .bat files don't work)</b></summary>

Open **Anaconda Prompt** and run:

```bat
cd C:\Users\<you>\earth-imagery-toolkit
conda env create -f environment.yml
conda activate bhoonidhi
streamlit run app.py
```

Next time:

```bat
conda activate bhoonidhi
cd C:\Users\<you>\earth-imagery-toolkit
streamlit run app.py
```

If Streamlit asks for an email, just press **Enter**.
</details>

<details>
<summary><b>Linux / macOS</b></summary>

```bash
git clone https://github.com/anurag-tm/earth-imagery-toolkit.git
cd earth-imagery-toolkit
./install.sh     # one time
./run.sh         # every time
```
</details>

<details>
<summary><b>Using pip instead of conda</b></summary>

```bash
pip install -r requirements.txt
streamlit run app.py
```

GDAL is not installed this way, so **"Unzip and clip"** stays off. Everything else works. To enable clipping, install GDAL (easiest: `conda install -c conda-forge gdal`).
</details>

### Optional: check your Bhoonidhi account first

```bat
conda activate bhoonidhi
python test_connection.py
```

It logs in, lists a few scenes and logs out. If you see *"Everything works"*, the app will work too.

---

## 3. How to use

1. **Choose the provider** in the dropdown at the top of the sidebar.
2. **Log in** in the sidebar if that provider needs it.
3. Follow the numbered steps on the page: **1. Area of interest → 2. Which data → 3. Results → 4. Download & process.**

The details for each provider follow.

---

## Provider guides

### ISRO Bhoonidhi

Register at <https://bhoonidhi.nrsc.gov.in>; the app uses the same user ID and password.

| Step | What to do |
|---|---|
| **Login** (left sidebar) | Enter your Bhoonidhi user ID and password. Keep *"Log in again automatically"* ticked. Tick *"Remember me on this PC"* if you want automatic login next time. |
| **1. Area of interest** | *Point + size*: enter `latitude, longitude`, choose **Circle** (radius) or **Square** (side length) in km. Or enter a *Bounding box*, or upload a *Shapefile* (`.zip`, or `.shp` + `.shx` + `.dbf` + `.prj` together). |
| **2. Filters** | Pick **Start date** and **End date**, the collections (LISS-IV by default) and the **max cloud cover %**. Click **🔍 Search**. |
| **3. Results** | Each scene shows its **Location** (path / row / subscene), **AOI covered %** and **Cloud %**. Choose scenes with **100 % AOI covered**, and tick the ones you want. |
| **4. Compare** *(optional)* | Pick a **Location**, then 2–4 dates. Choose *Quick-look* to preview before downloading, and turn on **Open comparison viewer**. Pan or zoom one window and the others follow. |
| **5. Download & process** | Check the **download folder** and **Parallel downloads** (1–5). Under **After download** choose: *Unzip* (off = ZIP only), *Clip to my AOI* (off = full scene), *Stack bands*, *Make FCC*, *Make TCC*, *Keep / Delete* the ZIP, and *Keep the unzipped full scene*. Click **⬇️ Download**. Step 1 downloads everything; step 2 does the processing. |
| **6. Process ZIP files already on your PC** *(optional)* | Enter the folder with your ZIPs, choose the same options, and click **⚙️ Process ZIP files**. No login needed. |
| **Finish** | Click **Logout** in the sidebar, then close the black window. |

#### Where your files go

```
liss4_downloads/
├── <scene>.zip                  full scene as downloaded (removed if "Delete" is chosen)
├── <scene>/                     unzipped full scene
├── <scene>_FCC.tif              full-scene composites (when "Clip" is off)
├── <scene>_TCC.tif
└── <scene>_clip/                (when "Clip" is on)
    ├── BAND2_clip.tif           each band clipped to your area
    ├── BAND3_clip.tif
    ├── BAND4_clip.tif
    ├── <scene>_stack_clip.tif   all bands in one file (if "Stack" is ticked)
    ├── <scene>_FCC_clip.tif     clipped false colour
    └── <scene>_TCC_clip.tif     clipped true colour
```

Composites are 8-bit RGB GeoTIFFs (2–98 % stretch, 0 = no data, with overviews), ready for QGIS or ArcGIS.

#### FCC and TCC for LISS-IV: how they are made

LISS-IV has three bands: **B2 Green, B3 Red, B4 NIR**. There is **no blue band**.

| Composite | Red | Green | Blue |
|---|---|---|---|
| **FCC** (standard false colour) | NIR (B4) | Red (B3) | Green (B2) |
| **TCC** (simulated true colour) | Red (B3) | (3·Green + NIR) / 4 | (3·Green − NIR) / 4 |

Because the blue band is missing, the TCC is a *simulated* natural colour. It uses the band combination long used for SPOT, which has the same three bands ([CRISP, NUS: Interpretation of optical images](https://crisp.nus.edu.sg/~research/tutorial/opt_int.htm)). Vegetation looks green and water blue, but colours are approximate. More advanced methods predict the blue band with a regression model ([ISPRS Archives XLII-5, 2018](https://isprs-archives.copernicus.org/articles/XLII-5/643/2018/)).

#### Good to know (Bhoonidhi)

- **Only "online" scenes can be downloaded through the API.** Offline scenes must be ordered on the Bhoonidhi website.
- **The API gives only full scenes.** The app downloads the full scene, then clips it on your PC.
- **Cloud % estimated from quick-looks counts snow and glaciers as cloud.** In winter or over glaciers, set the cloud limit higher and check scenes in the Compare window.
- **Quick-looks are low-resolution** and placed approximately on the map. Downloaded and clipped images are placed exactly, shown as false colour (NIR-Red-Green).
- **Bhoonidhi's limits:** max 5 downloads at once and about 20 logins per hour. Log out when you're done.
- **If downloading stops** (internet cut, PC sleep), click **Download** again: finished scenes are skipped and half-done ones resume.

### Copernicus

Choose **🌍 Copernicus (CDSE)** in the provider dropdown.

#### One-time setup (free)

1. **Account.** Register at <https://dataspace.copernicus.eu>. Log in on the Copernicus page sidebar (*1 · Your account*). This is needed for **full product downloads**.
2. **API client**, for *ready-made* data. In the [Copernicus dashboard](https://shapps.dataspace.copernicus.eu/dashboard/) go to **User settings → OAuth clients → + Create**, then copy the **Client ID** and **Client secret** into the sidebar (*2 · API client*). The secret is shown only once.

Tick *Remember me* to save both in Windows Credential Manager.

#### Two ways to get data

| | **Ready-made for my area** | **Full original products** |
|---|---|---|
| What you get | Only your area, already processed, as GeoTIFF | The complete scene (SAFE/ZIP, often 1 GB+) |
| Processing | Done on Copernicus servers | On your PC (unzip, clip, composites for Sentinel-2) |
| Needs | API client | Account (or API client) |
| Best for | Quick maps, time series, large date ranges | Your own processing in SNAP, QGIS, Python |

**Ready-made products**

| Data | Products |
|---|---|
| Sentinel-2 L2A / L1C (10 m) | True colour, False colour (NIR-Red-Green), SWIR snow/ice (B12-B8A-B4), NDVI, NDSI (snow & glaciers), NDWI (water & glacial lakes), all bands as reflectance, Scene classification (L2A) |
| Sentinel-1 GRD (10 m) | Backscatter in dB (VV+VH or HH+HV), SAR colour composite. Terrain-flattened γ⁰ (best for mountains) or σ⁰, optional speckle filter, ascending/descending pass |
| Copernicus DEM (30 m) | Elevation in metres |

Choose **one image per date** (search, tick dates, preview) or **one mosaic of the whole period**. For Sentinel-2 the mosaic uses the least-cloudy image first, a quick way to get a cloud-free picture of a glacier.

Large areas are split into several requests automatically and joined into one file. Bigger pixels (20–100 m) use less of your free monthly processing allowance; check what's left on the dashboard.

**Full products:** Sentinel-2 L2A/L1C, Sentinel-1 GRD/SLC/RTC, Sentinel-3 OLCI/SLSTR, Sentinel-5P, Copernicus DEM, the Landsat copies on CDSE, global mosaics, or any other CDSE collection (*Other collection…*). Up to 4 downloads at once, with resume. For Sentinel-2 the app can unzip, clip to your area and make TCC, FCC, SWIR, NDVI, NDSI and NDWI. Reflectance offsets for processing baseline 04.00+ (2022 onward) are handled. Other products are unzipped only; for example, SAR GRD/SLC needs SNAP for calibration and terrain correction.

#### Output files

- Colour images: 8-bit RGB GeoTIFF, 0 = no data.
- Indices, bands, SAR dB, DEM: Float32 GeoTIFF, -9999 = no data.
- All files are in the local UTM zone and open directly in QGIS / ArcGIS.

### USGS EarthExplorer

Choose **🗺️ USGS EarthExplorer** in the provider dropdown.

#### One-time setup (free)

1. Create a USGS account at <https://ers.cr.usgs.gov/register>.
2. In your ERS profile, open **Access Request** and ask for **Machine-to-Machine (M2M)** access. Approval can take a few days.
3. Create an **Application Token** in your ERS profile ([USGS guide](https://www.usgs.gov/media/files/m2m-application-token-documentation)).
4. On the USGS page sidebar, enter your **username** and the **token** (not your password). Tick *Remember me* to save it in Windows Credential Manager.

#### How to use

| Step | What to do |
|---|---|
| **1. Area** | Point + radius/square, bounding box, or shapefile (your last file is remembered). |
| **2. Data** | Pick a Landsat dataset: 8–9 OLI/TIRS, 7 ETM+, 4–5 TM (Level-1 or Level-2), or 1–5 MSS. Or choose **Other USGS dataset…**, type a word (e.g. *aster*, *srtm*, *declass*) and pick from the list. Set dates (from 1972) and max cloud cover, then **Search**. |
| **3. Results** | Each scene shows date, **WRS path/row**, % of your area covered and cloud %. Filter by path/row, tick scenes, and optionally show previews. |
| **4. Download & process** | Choose **Full product** (one .tar with all bands) or **Only the bands I choose** (smaller and faster; the default is exactly the bands the products need). Then: unpack, clip to your area, make **TCC, FCC, SWIR, NDVI, NDSI, NDWI**, optional band stack, keep/delete the archive. Up to 6 downloads at once, with resume. |

Notes:

- Level-2 values are converted to **surface reflectance** (DN × 0.0000275 − 0.2) before NDVI / NDSI / NDWI.
- Band combinations are chosen automatically per sensor (OLI vs TM/ETM+ vs MSS).
- If USGS needs time to prepare a file, the app waits and continues by itself.
- Non-Landsat datasets are unpacked and clipped; products like TCC/NDVI are for Landsat.

### AWS Open Data, Planetary Computer and NASA: common steps

These three use the same page because their catalogues follow the same standard (STAC).

| Step | What to do |
|---|---|
| **1. Area** | As everywhere. |
| **2. Which data?** | Pick the dataset, dates and max cloud cover, then **🔍 Search**. DEMs have no dates; all tiles over your area are used. |
| **3. Results** | Tick scenes. Filter by location (same tile / path-row / orbit = same area). Previews are optional. |
| **4. Download & process** | **Only my area – clipped straight from the cloud** (recommended): reads just your area; tiles from the same day become one image in the local UTM zone. Or **Full files – whole scenes**: downloads complete band files, then optional clip and products on your PC. Choose **products** and any **extra bands** to save, then click the button. |

Output: `<folder>/<date>_<dataset>/` with one GeoTIFF per band plus the products. Colour images are 8-bit (0 = no data); indices, radar dB and DEM files are Float32 (−9999 = no data).

### AWS Open Data

![AWS provider](docs/screenshot-aws.png)

- **No login.** Data come from the AWS Registry of Open Data, found through Element 84's *Earth Search* catalogue.
- **Datasets:** Sentinel-2 L2A Collection 1 (recommended; the consistently re-processed archive), Sentinel-2 L2A original catalogue, and Copernicus DEM 30 m / 90 m (with hillshade and slope).
- Data that AWS charges for ("requester pays": Landsat, Sentinel-1 GRD, Sentinel-2 L1C on AWS) are not included. Get Landsat from **USGS** or **Planetary Computer**, and Sentinel-1 from **Copernicus** or **Planetary Computer**.

### Microsoft Planetary Computer

- **No login.** The app fetches the free short-lived access tokens itself. An optional subscription key (sidebar) only raises the speed limits.
- **Datasets:**
  - Sentinel-2 L2A
  - Landsat 4–9 Collection 2 Level-2 (1982–today, one collection with harmonised band names, so TCC / NDSI work the same for every sensor: ideal for long glacier records)
  - Sentinel-1 RTC (radiometrically terrain-corrected radar: dB per polarisation and a colour composite)
  - Copernicus DEM 30 m (with hillshade and slope)

### NASA Earthdata (HLS)

- **Free Earthdata login** needed to read files (searching is open). Register at <https://urs.earthdata.nasa.gov>. In the sidebar, log in with **username + password** (the app gets a token for you), or paste a token from *Generate Token* in your Earthdata profile.
- **Datasets:** HLS Sentinel-2 (S30) and HLS Landsat (L30). Both are 30 m surface reflectance on the **same grid and scale**, so Landsat 8/9 and Sentinel-2 together give an image every 2–3 days.
- Cloud filtering is done by the app, because NASA's catalogue doesn't support it.

---

## 4. Problems?

| Message / problem | What to do |
|---|---|
| `401` Session expired | The app logs in again by itself. If it keeps happening, log out and log in. |
| `403` Max sessions | Too many open sessions. Log out on the Bhoonidhi website and wait a few minutes. |
| `404` / *No scenes found* | Widen the dates or the area, or untick *"Online scenes only"*. |
| `412` Too many downloads | Lower *Parallel downloads* to 3 or less. |
| *FCC/TCC skipped: bands 2, 3 and 4 not all found* | The ZIP is not a LISS-IV multispectral product (e.g. LISS-III has B5 too, which is fine; PAN has one band). |
| `429` Rate limit | Wait ~1 hour (too many logins or searches). |
| *Clipping needs GDAL* | Run `install_windows.bat` again, or `conda install -c conda-forge gdal`. |
| Copernicus: *cannot read Sentinel-2 JPEG2000 bands* | Run `install_windows.bat` again (adds `libgdal-jp2openjpeg`). |
| Copernicus: *needs an API client* | Create one in the Copernicus dashboard (see [Copernicus page](#copernicus)). |
| USGS: *AUTH_INVALID* or *AUTH_UNAUTHORIZED* | Use the **application token**, not your password, and check that M2M access is approved in your ERS profile. |
| AWS / Planetary / NASA: *HTTP 403* while reading | Planetary: wait a minute and retry (token renewed automatically). NASA: log in again; Earthdata tokens expire after 60 days. |
| NASA: *Earthdata Login refused* | Check username/password at <https://urs.earthdata.nasa.gov>, or use the *Token* option. |
| *This provider could not be loaded* | Only that provider is affected; the others keep working. Update the app or open an issue. |
| *Remember me* is greyed out | `conda install -c conda-forge keyring`, then restart the app. |
| Streamlit asks for an email | Press **Enter** (leave it blank). |
| Logged out after a reload | Update to the latest version. Login now survives page reloads. |
| Page reset, shapefile gone | Update to the latest version and start the app with `run_windows.bat` (or from the app folder). Your last area and results now come back by themselves. |

Still stuck? Open an issue: <https://github.com/anurag-tm/earth-imagery-toolkit/issues>

---

## 5. Update to a new version

Download the new ZIP (or run `git pull`), replace the old files, then run `install_windows.bat` once more. Your settings and downloads are kept.

---

## Privacy

- Passwords and tokens are kept only in the app's memory while it runs. Each provider has its own login.
- With *"Remember me on this PC"* they are saved in **Windows Credential Manager** (or the macOS Keychain), never in a text file. *"Log out and forget me"* removes them.
- Per provider, `<provider>_settings.json` (options), `<provider>_last_aoi.json` (your last uploaded area) and `<provider>_last_search.json` (last results) are saved in the app folder on your PC. They never contain passwords and are never uploaded. Delete them to start fresh.
- The app talks only to the provider you are using (and loads a basemap for Bhoonidhi's Compare window).

---

---

## For developers: how the app is built

```
app.py                    shell: provider dropdown, navigation, branding
core/registry.py          the list of providers (name, title, colour, login, page)
core/branding.py          title, tab icon, header badge and accent colour
core/geo_common.py        shared: area input, resumable downloads, progress table, GDAL tools
providers/bhoonidhi/      page.py                (the original app, unchanged logic)
providers/copernicus/     page.py + api.py
providers/usgs/           page.py + api.py
providers/stac/           engine.py + page.py    generic STAC search, cloud clipping, products
providers/aws/            config.py              datasets + (no) login
providers/planetary/      config.py              datasets + SAS-token login
providers/nasa/           config.py              datasets + Earthdata login
```

Each provider is independent: its own code, login and settings file. STAC providers are loaded only when opened, so a broken provider cannot break the others. **Adding a provider** usually means one config file and one registry entry; see [docs/ADDING_A_PROVIDER.md](docs/ADDING_A_PROVIDER.md).

---

## License

[MIT](LICENSE) © 2026 Anurag Sharma, Glaciology Lab, Department of Remote Sensing & GIS, University of Jammu.

Data © NRSC / ISRO, provided through Bhoonidhi.
