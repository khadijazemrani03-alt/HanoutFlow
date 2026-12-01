"""Identité visuelle de HanoutFlow : styles, couleurs et icônes."""

from __future__ import annotations

import streamlit as st

PRIMARY = "#0E6B4F"
PRIMARY_DARK = "#0A3D2E"
ACCENT = "#E9A23B"
TERRACOTTA = "#C4553B"
INK = "#14231F"
MUTED = "#6B7A75"
BG = "#F7F4EE"
SURFACE = "#FFFFFF"
BORDER = "#E7E1D7"

CHART_COLORS = ["#0E6B4F", "#E9A23B", "#C4553B", "#2A9D8F", "#8AB17D", "#D4A373", "#6C8EAD"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
  --hf-primary: #0E6B4F;
  --hf-primary-dark: #0A3D2E;
  --hf-primary-soft: #E7F2EC;
  --hf-accent: #E9A23B;
  --hf-accent-soft: #FCF2E1;
  --hf-terracotta: #C4553B;
  --hf-red-soft: #FBEAE6;
  --hf-ink: #14231F;
  --hf-muted: #6B7A75;
  --hf-bg: #F7F4EE;
  --hf-surface: #FFFFFF;
  --hf-border: #E7E1D7;
  --hf-radius: 16px;
  --hf-shadow: 0 1px 2px rgba(20,35,31,.04), 0 8px 24px -16px rgba(20,35,31,.18);
}

html, body, .stApp, [data-testid="stAppViewContainer"] {
  background: var(--hf-bg) !important;
  color: var(--hf-ink);
  font-family: 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}
[data-testid="stAppViewContainer"] > .main { background: var(--hf-bg); }
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stToolbar"] { right: 12px; }
#MainMenu, footer { visibility: hidden; }

.block-container {
  padding-top: 2.1rem !important;
  padding-bottom: 4rem !important;
  max-width: 1440px;
}
h1, h2, h3, h4 { color: var(--hf-ink); font-family: 'Manrope', sans-serif; letter-spacing: -.02em; }
p, span, label, div { font-family: 'Manrope', -apple-system, sans-serif; }
a { color: var(--hf-primary); }

/* ---------------------------------------------------------------- sidebar */
section[data-testid="stSidebar"] {
  background: linear-gradient(175deg, #0A2C23 0%, #0C3A2C 55%, #0A2E24 100%);
  border-right: 1px solid rgba(255,255,255,.06);
}
section[data-testid="stSidebar"] > div { padding-top: .4rem; }
section[data-testid="stSidebar"] .stButton > button {
  width: 100%;
  justify-content: flex-start;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  color: #BFD5CC;
  font-weight: 600;
  font-size: .92rem;
  padding: .55rem .8rem;
  min-height: 2.55rem;
  border-radius: .7rem;
  box-shadow: none;
  transition: background .15s ease, color .15s ease;
}
section[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(255,255,255,.07);
  color: #FFFFFF;
  border-color: rgba(255,255,255,.08);
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  background: linear-gradient(90deg, rgba(233,162,59,.20), rgba(233,162,59,.06));
  border-color: rgba(233,162,59,.30);
  color: #FFD79A;
}
section[data-testid="stSidebar"] .stButton > button p { font-weight: 600; }
section[data-testid="stSidebar"] .stButton > button > div {
  width: 100%; justify-content: flex-start !important;
}
section[data-testid="stSidebar"] .stButton > button > div > span {
  width: 100%; justify-content: flex-start !important; gap: 10px !important;
}
section[data-testid="stSidebar"] .stButton { margin-bottom: 2px; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #BFD5CC; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.09); margin: .7rem 0; }

/* ---------------------------------------------------------------- boutons */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
  border-radius: 10px;
  font-weight: 700;
  border: 1px solid var(--hf-border);
  background: #FFFFFF;
  color: var(--hf-ink);
  transition: all .15s ease;
  box-shadow: none;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #C9C1B4;
  background: #FCFAF6;
  color: var(--hf-primary);
}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
  background: var(--hf-primary);
  border-color: var(--hf-primary);
  color: #FFFFFF;
}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
  background: #0B5A42;
  border-color: #0B5A42;
  color: #FFFFFF;
  transform: translateY(-1px);
  box-shadow: 0 6px 16px -8px rgba(14,107,79,.6);
}
.stButton > button:disabled { opacity: .45; }

/* ---------------------------------------------------------------- formulaires */
[data-testid="stForm"] {
  background: transparent;
  border: none;
  border-radius: var(--hf-radius);
  padding: 0;
  box-shadow: none;
}
[data-testid="stDialog"] [data-testid="stForm"] {
  padding: .2rem 0 0;
}
.stTextInput input, .stNumberInput input, .stTextArea textarea,
.stDateInput input, .stTimeInput input {
  border-radius: 10px !important;
  border-color: var(--hf-border) !important;
  background: #FCFBF8 !important;
  color: var(--hf-ink) !important;
}
.stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus {
  border-color: var(--hf-primary) !important;
  box-shadow: 0 0 0 3px rgba(14,107,79,.12) !important;
}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] {
  border-radius: 10px !important;
  border-color: var(--hf-border) !important;
  background: #FCFBF8 !important;
}
[data-baseweb="select"] > div:focus-within { border-color: var(--hf-primary) !important; box-shadow: 0 0 0 3px rgba(14,107,79,.12) !important; }
label[data-testid="stWidgetLabel"] p {
  font-size: .82rem;
  font-weight: 600;
  color: #4C5B56;
}
[data-testid="stCaptionContainer"] { color: var(--hf-muted); }
[data-testid="stForm"] [data-testid="stHorizontalBlock"] { gap: .8rem; }

/* ---------------------------------------------------------------- navigation secondaire */
button[data-baseweb="tab"] {
  font-weight: 600;
  color: var(--hf-muted);
  padding-left: .2rem;
  padding-right: .2rem;
  margin-right: 1.1rem;
}
button[data-baseweb="tab"][aria-selected="true"] { color: var(--hf-primary); }
[data-baseweb="tab-highlight"] { background-color: var(--hf-primary); height: 2.5px; }
[data-baseweb="tab-border"] { background-color: var(--hf-border); }

[data-testid="stSegmentedControl"] button {
  font-weight: 600;
  color: var(--hf-muted);
  border-radius: 9px !important;
}
[data-testid="stSegmentedControl"] button[aria-checked="true"],
[data-testid="stSegmentedControl"] button[data-selected="true"] {
  color: var(--hf-primary);
  background-color: var(--hf-primary-soft);
}

/* ---------------------------------------------------------------- conteneurs */
[data-testid="stDataFrame"] {
  border: 1px solid var(--hf-border);
  border-radius: 14px;
  overflow: hidden;
  background: #FFFFFF;
  box-shadow: 0 1px 2px rgba(20,35,31,.03);
}
[data-testid="stExpander"] details {
  border: 1px solid var(--hf-border) !important;
  border-radius: 14px !important;
  background: #FFFFFF;
  box-shadow: none;
}
[data-testid="stExpander"] summary { font-weight: 600; }
[data-testid="stExpander"] summary:hover { color: var(--hf-primary); }

[data-testid="stDialog"] > div {
  border-radius: 20px;
  border: 1px solid var(--hf-border);
}
[data-testid="stDialog"] h2 { font-size: 1.25rem; }
[data-testid="stPopover"] > div { border-radius: 14px; }

[data-testid="stAlert"] { border-radius: 12px; border: none; }
[data-testid="stToast"] { border-radius: 12px; }

hr { border-color: var(--hf-border); margin: 1rem 0; }
[data-testid="stVerticalBlockBorderWrapper"] > div {
  border-radius: var(--hf-radius);
}

/* ---------------------------------------------------------------- composants HanoutFlow */
.hf-hero {
  position: relative;
  overflow: hidden;
  border-radius: 22px;
  padding: 26px 30px;
  background:
    radial-gradient(circle at 88% 12%, rgba(233,162,59,.26), transparent 38%),
    radial-gradient(circle at 52% 120%, rgba(42,157,143,.30), transparent 45%),
    linear-gradient(120deg, #0A2C23 0%, #0E4A38 70%, #0F5B44 100%);
  color: #F4FBF7;
  margin-bottom: 18px;
  box-shadow: 0 18px 40px -28px rgba(10,44,35,.8);
}
.hf-hero::after {
  content: "";
  position: absolute;
  right: -60px;
  top: -80px;
  width: 280px;
  height: 280px;
  border-radius: 50%;
  border: 1px solid rgba(255,255,255,.09);
  box-shadow: 0 0 0 28px rgba(255,255,255,.025), 0 0 0 56px rgba(255,255,255,.02);
}
.hf-hero-inner { position: relative; z-index: 1; display: flex; align-items: flex-end; justify-content: space-between; gap: 20px; flex-wrap: wrap; }
.hf-eyebrow { font-size: .76rem; text-transform: uppercase; letter-spacing: .14em; color: #9FC7B6; font-weight: 700; margin-bottom: 7px; }
.hf-hero h1 { color: #FFFFFF; font-size: 1.75rem; line-height: 1.2; margin: 0 0 6px; font-weight: 800; }
.hf-hero p { color: #C9E0D6; margin: 0; font-size: .95rem; }
.hf-hero-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.hf-chip {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 11px; border-radius: 999px;
  background: rgba(255,255,255,.09);
  border: 1px solid rgba(255,255,255,.12);
  color: #EAF6EF; font-size: .78rem; font-weight: 600;
}
.hf-chip b { color: #FFD79A; }

.hf-page-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; }
.hf-page-head h1 { font-size: 1.7rem; font-weight: 800; margin: 0 0 4px; }
.hf-page-head p { margin: 0; color: var(--hf-muted); font-size: .93rem; }
.hf-overline { font-size: .72rem; letter-spacing: .13em; text-transform: uppercase; color: var(--hf-primary); font-weight: 800; margin-bottom: 4px; }
.hf-head-right { color: var(--hf-muted); font-size: .82rem; text-align: right; }
[class*="st-key-cart_remove_"] button,
[class*="st-key-pur_remove_"] button {
  width: 2rem; min-width: 2rem; height: 2rem; min-height: 2rem;
  padding: 0; border-radius: .55rem;
  color: var(--hf-terracotta);
  background: var(--hf-red-soft);
  border: 1px solid rgba(196,85,59,.22);
  font-weight: 800;
}
[class*="st-key-cart_remove_"] button:hover,
[class*="st-key-pur_remove_"] button:hover {
  background: var(--hf-terracotta);
  color: #fff;
  border-color: var(--hf-terracotta);
}

.hf-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(215px, 1fr)); gap: 14px; margin-bottom: 18px; }
.hf-kpi {
  background: var(--hf-surface);
  border: 1px solid var(--hf-border);
  border-radius: var(--hf-radius);
  padding: 16px 18px 14px;
  box-shadow: var(--hf-shadow);
  position: relative;
  overflow: hidden;
  transition: transform .15s ease, box-shadow .15s ease;
}
.hf-kpi:hover { transform: translateY(-2px); box-shadow: 0 2px 4px rgba(20,35,31,.04), 0 14px 30px -18px rgba(20,35,31,.25); }
.hf-kpi::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 3px; background: var(--tone, var(--hf-primary)); opacity: .85; }
.hf-kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.hf-kpi-label { font-size: .78rem; font-weight: 700; color: var(--hf-muted); text-transform: uppercase; letter-spacing: .05em; }
.hf-kpi-icon { width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center; background: var(--tone-soft, var(--hf-primary-soft)); color: var(--tone, var(--hf-primary)); }
.hf-kpi-icon svg { width: 17px; height: 17px; }
.hf-kpi-value { font-size: 1.62rem; font-weight: 800; letter-spacing: -.03em; margin: 8px 0 4px; color: var(--hf-ink); white-space: nowrap; }
.hf-kpi-sub { font-size: .78rem; color: var(--hf-muted); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; min-height: 20px; }
.hf-delta { display: inline-flex; align-items: center; gap: 2px; padding: 2px 7px; border-radius: 999px; font-weight: 700; font-size: .72rem; }
.hf-delta.up { background: #E7F4EC; color: #0B6B45; }
.hf-delta.down { background: var(--hf-red-soft); color: #B23B22; }
.hf-delta.flat { background: #F1EEE8; color: #6B7A75; }
.hf-kpi.green { --tone: #0E6B4F; --tone-soft: #E7F2EC; }
.hf-kpi.gold { --tone: #C9821B; --tone-soft: #FCF2E1; }
.hf-kpi.red { --tone: #C4553B; --tone-soft: #FBEAE6; }
.hf-kpi.blue { --tone: #35708F; --tone-soft: #EAF2F6; }

.hf-section { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin: 6px 0 10px; }
.hf-section h3 { font-size: 1.06rem; font-weight: 800; margin: 0 0 2px; }
.hf-section p { margin: 0; color: var(--hf-muted); font-size: .82rem; }
.hf-section a { font-size: .82rem; font-weight: 700; text-decoration: none; }

.hf-card { background: var(--hf-surface); border: 1px solid var(--hf-border); border-radius: var(--hf-radius); padding: 18px 20px; box-shadow: var(--hf-shadow); margin-bottom: 14px; }
.hf-card-tight { padding: 14px 16px; }

.hf-badge { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 999px; font-size: .72rem; font-weight: 700; white-space: nowrap; }
.hf-badge.green { background: #E7F4EC; color: #0B6B45; }
.hf-badge.gold { background: #FCF2E1; color: #A66A13; }
.hf-badge.red { background: #FBEAE6; color: #B23B22; }
.hf-badge.blue { background: #EAF2F6; color: #2F6684; }
.hf-badge.grey { background: #F1EEE8; color: #6B7A75; }

.hf-insight {
  display: flex; gap: 14px; align-items: flex-start;
  background: linear-gradient(120deg, #FFF8EC 0%, #FDF2DE 100%);
  border: 1px solid #F0DFC0;
  border-radius: var(--hf-radius);
  padding: 16px 18px;
  margin-bottom: 16px;
}
.hf-insight-icon { width: 38px; height: 38px; border-radius: 11px; background: #FBE5BE; display: grid; place-items: center; font-size: 1.1rem; flex: 0 0 auto; }
.hf-insight h4 { margin: 0 0 3px; font-size: .95rem; font-weight: 800; color: #6E4A0C; }
.hf-insight p { margin: 0; font-size: .85rem; color: #7C6537; line-height: 1.45; }
.hf-insight .hf-link { display: inline-block; margin-top: 7px; font-size: .8rem; font-weight: 800; color: #8A5A0B; }

.hf-list { display: flex; flex-direction: column; }
.hf-list-row { display: flex; align-items: center; gap: 12px; padding: 11px 0; border-bottom: 1px solid #F1ECE3; }
.hf-list-row:last-child { border-bottom: none; }
.hf-list-row .hf-avatar { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; background: var(--hf-primary-soft); color: var(--hf-primary); font-weight: 800; font-size: .8rem; flex: 0 0 auto; }
.hf-list-row .hf-avatar.gold { background: var(--hf-accent-soft); color: #A66A13; }
.hf-list-row .hf-avatar.red { background: var(--hf-red-soft); color: #B23B22; }
.hf-list-main { flex: 1; min-width: 0; }
.hf-list-main b { display: block; font-size: .87rem; color: var(--hf-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hf-list-main span { font-size: .76rem; color: var(--hf-muted); }
.hf-list-value { text-align: right; font-weight: 800; font-size: .88rem; white-space: nowrap; }
.hf-list-value small { display: block; font-weight: 500; color: var(--hf-muted); font-size: .72rem; }

.hf-bar-row { display: flex; align-items: center; gap: 12px; padding: 9px 0; }
.hf-bar-name { width: 40%; min-width: 110px; font-size: .82rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hf-bar-track { flex: 1; height: 7px; background: #F0ECE4; border-radius: 999px; overflow: hidden; }
.hf-bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #0E6B4F, #2A9D8F); }
.hf-bar-fill.gold { background: linear-gradient(90deg, #D8922F, #E9A23B); }
.hf-bar-value { width: 82px; text-align: right; font-size: .78rem; font-weight: 700; }

.hf-empty { text-align: center; padding: 30px 18px; border: 1px dashed #DDD5C8; border-radius: 14px; background: #FCFAF6; }
.hf-empty .hf-empty-icon { font-size: 1.7rem; margin-bottom: 6px; }
.hf-empty b { display: block; margin-bottom: 3px; font-size: .92rem; }
.hf-empty p { margin: 0; color: var(--hf-muted); font-size: .82rem; }

.hf-ring { --p: 0; --size: 120px; width: var(--size); height: var(--size); border-radius: 50%; display: grid; place-items: center; background: conic-gradient(var(--ring-color, #0E6B4F) calc(var(--p) * 1%), #EDE8DF 0); position: relative; flex: 0 0 auto; }
.hf-ring::before { content: ""; position: absolute; inset: 10px; background: #FFFFFF; border-radius: 50%; }
.hf-ring-inner { position: relative; z-index: 1; text-align: center; }
.hf-ring-inner b { display: block; font-size: 1.7rem; font-weight: 800; line-height: 1; letter-spacing: -.04em; }
.hf-ring-inner span { font-size: .66rem; color: var(--hf-muted); font-weight: 700; text-transform: uppercase; letter-spacing: .06em; }

.hf-hero-ai { background: linear-gradient(125deg, #123B2E, #1A4D3B 60%, #255D47); }
.hf-hero-ai .hf-eyebrow { color: #E9C98B; }

.hf-score-card { display: flex; gap: 20px; align-items: center; background: white; border: 1px solid var(--hf-border); border-radius: var(--hf-radius); padding: 18px 20px; box-shadow: var(--hf-shadow); margin-bottom: 14px; flex-wrap: wrap; }
.hf-score-text { flex: 1; min-width: 200px; }
.hf-score-text h3 { margin: 0 0 3px; font-size: 1.05rem; }
.hf-score-text p { margin: 0; color: var(--hf-muted); font-size: .84rem; }

.hf-receipt { font-family: 'SFMono-Regular', Consolas, monospace; background: #FFFDF8; border: 1px dashed #D8CFC0; border-radius: 10px; padding: 16px; font-size: .8rem; line-height: 1.55; }
.hf-receipt table { width: 100%; border-collapse: collapse; }
.hf-receipt td { padding: 2px 0; vertical-align: top; }
.hf-receipt .r { text-align: right; }
.hf-receipt hr { border-top: 1px dashed #D8CFC0; margin: 8px 0; }

.hf-table { width: 100%; border-collapse: collapse; font-size: .84rem; }
.hf-table th { text-align: left; font-size: .72rem; text-transform: uppercase; letter-spacing: .05em; color: var(--hf-muted); padding: 8px 10px; border-bottom: 1px solid var(--hf-border); font-weight: 700; }
.hf-table td { padding: 10px; border-bottom: 1px solid #F3EEE6; vertical-align: top; }
.hf-table tr:last-child td { border-bottom: none; }
.hf-table td.r, .hf-table th.r { text-align: right; }

.hf-note { font-size: .78rem; color: var(--hf-muted); line-height: 1.5; }
.hf-strong { font-weight: 800; }
.hf-mono { font-variant-numeric: tabular-nums; }
.hf-muted { color: var(--hf-muted); }
.hf-divider { height: 1px; background: var(--hf-border); margin: 12px 0; }

.hf-ai-msg { background: #FFFFFF; border: 1px solid var(--hf-border); border-radius: 14px; padding: 4px 16px; }
[data-testid="stChatMessage"] { background: transparent; padding: .2rem 0; }
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] { border-radius: 14px; }
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) [data-testid="stChatMessageContent"] {
  background: #FFFFFF; border: 1px solid var(--hf-border);
}
[data-testid="stChatInput"] textarea { border-radius: 12px !important; }

/* ---------------------------------------------------------------- actions rapides */
.st-key-quick_actions [data-testid="stHorizontalBlock"] { gap: 8px; }
@media (max-width: 1050px) {
  .st-key-quick_actions [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
  .st-key-quick_actions [data-testid="stColumn"] {
    flex: 1 1 calc(50% - 4px) !important;
    width: calc(50% - 4px) !important;
    min-width: 0 !important;
  }
}

/* ---------------------------------------------------------------- caisse responsive */
@media (max-width: 1100px) {
  [data-testid="stHorizontalBlock"]:has(.st-key-pos_products_card) { flex-wrap: wrap; }
  [data-testid="stHorizontalBlock"]:has(.st-key-pos_products_card) > [data-testid="stColumn"] {
    flex: 1 1 100% !important;
    width: 100% !important;
    min-width: 0 !important;
  }
}

/* ---------------------------------------------------------------- responsive */
@media (max-width: 900px) {
  .block-container { padding-top: 1.4rem !important; padding-left: 1rem !important; padding-right: 1rem !important; }
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] >
  [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]:not(.st-key-quick_actions *) {
    flex-wrap: wrap !important;
    row-gap: .6rem !important;
  }
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] >
  [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]:not(.st-key-quick_actions *) >
  [data-testid="stColumn"] {
    flex: 1 1 100% !important;
    width: 100% !important;
    min-width: 100% !important;
  }
  [data-testid="stForm"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  [data-testid="stForm"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 100% !important;
    width: 100% !important;
    min-width: 100% !important;
  }
  .st-key-quick_actions [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 calc(50% - 6px) !important;
    width: calc(50% - 6px) !important;
    min-width: 0 !important;
  }
  .st-key-purchase_form [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap !important;
    row-gap: .6rem !important;
  }
  .st-key-purchase_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 100% !important;
    width: 100% !important;
    min-width: 100% !important;
  }
  .hf-hero { padding: 20px 20px; border-radius: 18px; }
  .hf-hero h1 { font-size: 1.45rem; }
  .hf-kpi-value { font-size: 1.38rem; }
  .hf-page-head h1 { font-size: 1.42rem; }
}
@media (max-width: 640px) {
  .block-container { padding-left: .7rem !important; padding-right: .7rem !important; }
  .hf-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .hf-kpi { padding: 13px 14px 12px; }
  .hf-kpi-value { font-size: 1.18rem; margin: 6px 0 3px; }
  .hf-kpi-label { font-size: .68rem; }
  .hf-kpi-icon { width: 30px; height: 30px; }
  .hf-kpi-icon svg { width: 15px; height: 15px; }
  .hf-hero-chips { display: none; }
  .hf-hero { padding: 18px; }
  .hf-hero h1 { font-size: 1.32rem; }
  .hf-section h3 { font-size: .98rem; }
  .hf-bar-name { width: 35%; min-width: 90px; }
  .hf-bar-value { width: 70px; }
  .hf-list-row { gap: 9px; }
  .hf-receipt { font-size: .72rem; }
  .hf-page-head { align-items: flex-start; }
  .hf-head-right { text-align: left; width: 100%; }
}
@media (max-width: 400px) {
  .hf-kpi-grid { grid-template-columns: 1fr; }
}
</style>
"""


def inject() -> None:
    st.markdown(CSS + SIDEBAR_CSS + CONTAINER_CSS, unsafe_allow_html=True)


ICONS = {
    "sales": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "wallet": '<path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v3"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/><path d="M21 12h-4a2 2 0 0 0 0 4h4"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M8 7h8"/><path d="M8 11h8"/><path d="M8 15h5"/>',
    "credit": '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
    "package": '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "sparkles": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/><path d="M5 3v4"/><path d="M19 17v4"/><path d="M3 5h4"/><path d="M17 19h4"/>',
    "store": '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "bag": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
    "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
    "trash": '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    "edit": '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "box": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
}


def icon(name: str, size: int = 18) -> str:
    path = ICONS.get(name, ICONS["info"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{path}</svg>'
    )


SIDEBAR_CSS = """
<style>
.hf-brand { display: flex; gap: 11px; align-items: center; padding: 4px 2px 16px; }
.hf-brand-mark {
  width: 42px; height: 42px; border-radius: 13px; display: grid; place-items: center;
  background: linear-gradient(140deg, #E9A23B, #F5C878); color: #0A2C23;
  box-shadow: 0 6px 18px -8px rgba(233,162,59,.65);
}
.hf-brand-mark svg { width: 22px; height: 22px; }
.hf-brand-text b { color: #FFFFFF; font-size: 1.14rem; font-weight: 800; display: block; letter-spacing: -.02em; line-height: 1.15; }
.hf-brand-text span { color: #8FB3A5; font-size: .63rem; letter-spacing: .09em; text-transform: uppercase; font-weight: 700; }
.hf-shop-card {
  display: flex; gap: 9px; align-items: center; background: rgba(255,255,255,.055);
  border: 1px solid rgba(255,255,255,.08); border-radius: 12px; padding: 10px 12px;
  margin: 0 0 6px;
}
.hf-shop-card b { color: #F2FBF6; font-size: .82rem; display: block; line-height: 1.25; }
.hf-shop-card span { color: #90B3A6; font-size: .68rem; }
.hf-shop-dot { width: 7px; height: 7px; border-radius: 50%; background: #57C79B; box-shadow: 0 0 0 3px rgba(87,199,155,.16); flex: 0 0 auto; }
.hf-menu-label { color: #6E9184; font-size: .64rem; font-weight: 800; letter-spacing: .17em; margin: 12px 6px 5px; }
.hf-side-foot { margin-top: 12px; padding: 12px 2px 0; border-top: 1px solid rgba(255,255,255,.08); color: #7FA294; font-size: .68rem; line-height: 1.6; }
.hf-side-foot b { color: #A9C8BB; font-weight: 700; }
.hf-side-ai {
  background: linear-gradient(135deg, rgba(233,162,59,.14), rgba(233,162,59,.04));
  border: 1px solid rgba(233,162,59,.22); border-radius: 12px; padding: 12px;
  margin: 8px 0;
}
.hf-side-ai b { color: #FFD79A; font-size: .82rem; display: block; margin-bottom: 3px; }
.hf-side-ai span { color: #C4B18E; font-size: .7rem; line-height: 1.45; display: block; }
</style>
"""

CONTAINER_CSS = """
<style>
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF;
  border: 1px solid var(--hf-border) !important;
  border-radius: var(--hf-radius) !important;
  box-shadow: var(--hf-shadow);
}
[data-testid="stVerticalBlockBorderWrapper"] > div { padding: .45rem .5rem; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  box-shadow: none;
}
</style>
"""
