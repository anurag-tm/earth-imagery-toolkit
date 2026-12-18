"""
Satellite Data Downloader - one app for several satellite data providers.

Pick the provider (server) in the sidebar dropdown; the title, icon, colours and login
change with it, while the steps stay the same:
    1. Area of interest  2. Which data  3. Results / previews  4. Download & process

Providers: ISRO Bhoonidhi, Copernicus Data Space, USGS EarthExplorer, AWS Open Data,
Microsoft Planetary Computer and NASA Earthdata. The list lives in core/registry.py.

Run:  streamlit run app.py      (or double-click run_windows.bat)
Repo: https://github.com/anurag-tm/Bhoonidhi-Downloader     License: MIT
Not affiliated with any of the data providers.
"""
import importlib
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import branding, registry  # noqa: E402
from core.geo_common import Settings  # noqa: E402

APP = Settings("app")          # remembers the last provider (app_settings.json)


def _stac_runner(pid):
    """Page function for a STAC-based provider (shared generic page)."""
    def run():
        try:
            mod = importlib.import_module("providers.stac.page")
            importlib.import_module(registry.get(pid).stac)        # load only this provider
        except Exception as e:                                       # a broken provider stays
            st.error(f"This provider could not be loaded: {e}")       # on its own page
            st.caption("The other providers are not affected - choose one in the sidebar.")
            return
        mod.render(pid)
    run.__name__ = f"stac_{pid}"
    return run


last = APP.get("provider")
if last not in registry.ids():
    last = registry.PROVIDERS[0].id

pages = {}
for p in registry.PROVIDERS:
    target = p.page if p.page else _stac_runner(p.id)
    pages[p.id] = st.Page(target, title=p.app_title, icon=p.icon, url_path=p.id)


def _start():
    """Start page ("/"): forwards to the provider used last time, so every provider keeps
    its own stable address (e.g. /aws) for bookmarks."""
    st.switch_page(pages[last])


start = st.Page(_start, title="Satellite Data Downloader", url_path="start", default=True)
current = st.navigation([start] + list(pages.values()), position="hidden")
if current is start:
    st.switch_page(pages[last])
pid = next((k for k, v in pages.items() if v.url_path == current.url_path), last)
prov = registry.get(pid)

branding.page_config(prov)

# ---- provider picker: always the first thing in the sidebar
with st.sidebar:
    ids = registry.ids()
    choice = st.selectbox(
        "🛰️ Satellite data provider", ids, index=ids.index(pid),
        format_func=lambda i: f"{registry.get(i).icon}  {registry.get(i).name}",
        help="Choose where to search and download data. Each provider has its own login "
             "and settings; the steps are the same everywhere.")
    st.caption(f"**Data:** {', '.join(prov.data)}  \n**Login:** {prov.login}")
    st.divider()
if choice != pid:
    APP.set(provider=choice)
    st.switch_page(pages[choice])
APP.set(provider=pid)

branding.header(prov)
current.run()

with st.sidebar:
    st.divider()
    st.caption(branding.footer_caption(prov))
