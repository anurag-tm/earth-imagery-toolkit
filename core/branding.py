"""
Per-provider branding: window title, tab icon, header (badge, title, tagline) and accent
colour. Badges are neutral monograms drawn here, not the providers' trademarked logos.
"""
import html

import streamlit as st

APP_NAME = "Satellite Data Downloader"
APP_VERSION = "2.0.0"
REPO_URL = "https://github.com/anurag-tm/Bhoonidhi-Downloader"


def badge_svg(p, size=52):
    text = html.escape(p.monogram)
    fs = 20 if len(p.monogram) <= 2 else (15 if len(p.monogram) == 3 else 12)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 52 52" '
            f'role="img" aria-label="{html.escape(p.name)}">'
            f'<rect width="52" height="52" rx="12" fill="{p.accent}"/>'
            f'<circle cx="41" cy="11" r="3" fill="#fff" opacity=".85"/>'
            f'<path d="M30 15 Q41 11 44 22" stroke="#fff" stroke-width="1.6" fill="none" opacity=".7"/>'
            f'<text x="26" y="{31 + fs * 0.12:.1f}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" '
            f'font-weight="700" font-size="{fs}" fill="#fff">{text}</text></svg>')


def page_config(p):
    """Window title + tab icon of the selected provider. Must run before other output."""
    st.set_page_config(page_title=p.app_title, page_icon=p.icon, layout="wide")


def header(p):
    """Branded header and accent colour for the selected provider."""
    a = p.accent
    st.markdown(
        f"""<style>
:root {{ --brand: {a}; }}
.sd-head {{ display:flex; gap:14px; align-items:center; padding:12px 16px; margin:-8px 0 14px 0;
           border-radius:12px; border:1px solid {a}55;
           background: linear-gradient(90deg, {a}26, {a}08 70%); }}
.sd-head h1 {{ font-size:1.65rem; line-height:1.2; margin:0; padding:0; }}
.sd-head .sd-tag {{ margin:2px 0 0 0; opacity:.85; font-size:.95rem; }}
.sd-head .sd-credit {{ margin:4px 0 0 0; opacity:.6; font-size:.75rem; }}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"] {{ background:{a}; border-color:{a}; color:#fff; }}
div.stButton > button[kind="primary"]:hover {{ filter:brightness(1.1); border-color:{a}; color:#fff; }}
div[data-testid="stProgress"] div[role="progressbar"] > div > div {{ background-color:{a}; }}
section[data-testid="stSidebar"] {{ border-right:3px solid {a}55; }}
</style>
<div class="sd-head">{badge_svg(p)}<div>
<h1>{html.escape(p.app_title)}</h1>
<p class="sd-tag">{html.escape(p.tagline)}</p>
<p class="sd-credit">{html.escape(p.credit)}</p></div></div>""",
        unsafe_allow_html=True)


def footer_caption(p):
    return (f"{APP_NAME} v{APP_VERSION} · [Help & updates]({REPO_URL}) · "
            f"Login: {p.login}")
