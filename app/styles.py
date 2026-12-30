"""
app/styles.py
─────────────
Master stylesheet for FlixJournal — "neon-forest Gen Z" aesthetic.
Hero color: Neon Lime (#b6ff3b), deep green-black canvas (#060d0a),
mint (#34f5a5), emerald (#10b981), lavender (#a78bfa), hot pink (#ff5ca8).
Pre-rendered animated mesh blobs drifting slowly with transform/scale/opacity.
"""

import streamlit as st

def load_css(show_intro: bool = False) -> None:
    """Injects the neon-forest Gen Z stylesheet, meta tags, and animated mesh backdrop."""
    st.markdown('<meta name="referrer" content="no-referrer">', unsafe_allow_html=True)
    st.markdown(_CSS_BLOCK, unsafe_allow_html=True)
    st.markdown(_BG_MESH_HTML, unsafe_allow_html=True)


_BG_MESH_HTML = (
    '<div class="mrs-mesh-container" aria-hidden="true">'
    '<div class="mrs-blob mrs-blob-1"></div>'
    '<div class="mrs-blob mrs-blob-2"></div>'
    '<div class="mrs-blob mrs-blob-3"></div>'
    '<div class="mrs-blob mrs-blob-4"></div>'
    '<div class="mrs-noise"></div>'
    '</div>'
)

_CSS_BLOCK = """<style>
/* ── 0. GOOGLE FONTS ────────────────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=Inter:wght@400;500;600;700&family=Space+Mono:ital,wght@0,400;0,700;1,400&display=swap');

/* ── 1. DESIGN TOKENS ───────────────────────────────────────────────────────── */
:root {
    /* Palette */
    --bg:             #060d0a;
    --bg-surface:     rgba(14, 25, 19, 0.72);
    --bg-card:        rgba(18, 32, 24, 0.65);
    --border:         rgba(182, 255, 59, 0.16);
    --border-hover:   rgba(182, 255, 59, 0.45);
    --border-glow:    rgba(182, 255, 59, 0.85);

    /* Neon Hero & Accents */
    --lime:           #b6ff3b;
    --lime-hover:     #c9ff5c;
    --lime-dim:       rgba(182, 255, 59, 0.12);
    --mint:           #34f5a5;
    --emerald:        #10b981;
    --lavender:       #a78bfa;
    --pink:           #ff5ca8;
    --cyan:           #38bdf8;
    --gold:           #b6ff3b; /* alias for gold elements to maintain lime consistency */

    /* Typography */
    --text:           #f3f7f2;
    --text-muted:     #9fb3a6;
    --text-dark:      #060d0a;

    --font-display:   'Bricolage Grotesque', -apple-system, sans-serif;
    --font-sans:      'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    --font-mono:      'Space Mono', monospace;

    /* Geometry */
    --radius:         20px;
    --radius-sm:      12px;
    --radius-pill:    9999px;

    /* Shadows & Glow */
    --shadow-card:    0 10px 32px rgba(0,0,0,0.55), 0 0 1px rgba(182,255,59,0.2);
    --shadow-hover:   0 18px 44px rgba(0,0,0,0.7), 0 0 24px rgba(182,255,59,0.25);
    --shadow-glow:    0 0 25px rgba(182,255,59,0.35);

    /* Motion */
    --ease:           cubic-bezier(0.16, 1, 0.3, 1);
    --dur:            220ms;
}

/* ── 2. GLOBAL RESET & BASE ─────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [data-testid="stAppViewContainer"], .stApp {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--font-sans);
    -webkit-font-smoothing: antialiased;
    overflow-x: hidden;
}

.stApp > .main { position: relative; z-index: 2; }
[data-testid="stSidebar"] { position: relative; z-index: 10; }

/* ── 3. HIDE STREAMLIT CHROME (preserve sidebar expand button) ──────────────── */
#MainMenu,
footer,
.stDecoration,
[data-testid="stStatusWidget"],
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"] {
    display: none !important;
}
header[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background: transparent !important;
    pointer-events: none !important;
}
[data-testid="stExpandSidebarButton"],
[data-testid="stHeaderLogo"] {
    pointer-events: auto !important;
}
[data-testid="stExpandSidebarButton"] {
    background: rgba(14, 25, 19, 0.92) !important;
    border: 1px solid rgba(182, 255, 59, 0.45) !important;
    border-radius: 10px !important;
    color: var(--lime) !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45) !important;
    margin: 4px 0 0 4px !important;
}
[data-testid="stExpandSidebarButton"]:hover {
    background: rgba(182, 255, 59, 0.16) !important;
    border-color: var(--lime) !important;
}
[data-testid="stExpandSidebarButton"] span,
[data-testid="stExpandSidebarButton"] svg {
    color: var(--lime) !important;
    fill: var(--lime) !important;
}

/* ── 4. SUPPRESS STALE DIMMING ───────────────────────────────────────────────── */
[data-stale],
[data-stale="true"],
.stApp[data-stale] {
    opacity: 1 !important;
    transition: none !important;
}

/* ── 5. CONTAINER PADDING ────────────────────────────────────────────────────── */
.block-container {
    padding-top: 2rem !important;
    padding-bottom: 5rem !important;
    max-width: 1280px !important;
}

/* ── 6. ANIMATED MESH-GRADIENT BACKGROUND ────────────────────────────────────── */
.mrs-mesh-container {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
    background: #060d0a;
}
.mrs-blob {
    position: absolute;
    border-radius: 50%;
    filter: blur(80px);
    will-change: transform, opacity;
}
.mrs-blob-1 {
    width: 650px;
    height: 650px;
    top: -150px;
    left: -100px;
    background: radial-gradient(circle, rgba(182,255,59,0.22) 0%, rgba(182,255,59,0.02) 65%, transparent 75%);
    animation: driftBlob1 28s ease-in-out infinite alternate;
}
.mrs-blob-2 {
    width: 750px;
    height: 750px;
    bottom: -200px;
    right: -150px;
    background: radial-gradient(circle, rgba(52,245,165,0.18) 0%, rgba(16,185,129,0.03) 65%, transparent 75%);
    animation: driftBlob2 32s ease-in-out infinite alternate;
}
.mrs-blob-3 {
    width: 500px;
    height: 500px;
    top: 35%;
    right: 5%;
    background: radial-gradient(circle, rgba(167,139,250,0.12) 0%, rgba(167,139,250,0.01) 65%, transparent 75%);
    animation: driftBlob3 24s ease-in-out infinite alternate;
}
.mrs-blob-4 {
    width: 550px;
    height: 550px;
    bottom: 10%;
    left: 15%;
    background: radial-gradient(circle, rgba(255,92,168,0.11) 0%, rgba(255,92,168,0.01) 65%, transparent 75%);
    animation: driftBlob4 26s ease-in-out infinite alternate;
}
.mrs-noise {
    position: absolute;
    inset: 0;
    opacity: 0.035;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E");
    pointer-events: none;
}

@keyframes driftBlob1 {
    0%   { transform: translate(0px, 0px) scale(1); opacity: 0.8; }
    50%  { transform: translate(120px, 80px) scale(1.15); opacity: 0.95; }
    100% { transform: translate(-60px, 140px) scale(0.92); opacity: 0.75; }
}
@keyframes driftBlob2 {
    0%   { transform: translate(0px, 0px) scale(1); opacity: 0.75; }
    50%  { transform: translate(-100px, -90px) scale(1.18); opacity: 0.9; }
    100% { transform: translate(70px, -60px) scale(0.95); opacity: 0.7; }
}
@keyframes driftBlob3 {
    0%   { transform: translate(0px, 0px) scale(1); opacity: 0.6; }
    50%  { transform: translate(80px, 60px) scale(1.12); opacity: 0.8; }
    100% { transform: translate(-50px, -70px) scale(0.9); opacity: 0.55; }
}
@keyframes driftBlob4 {
    0%   { transform: translate(0px, 0px) scale(1); opacity: 0.55; }
    50%  { transform: translate(-80px, -60px) scale(1.2); opacity: 0.75; }
    100% { transform: translate(60px, 50px) scale(0.95); opacity: 0.5; }
}

@media (prefers-reduced-motion: reduce) {
    .mrs-blob { animation: none !important; }
}

/* ── 7. SIDEBAR ──────────────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: rgba(8, 16, 12, 0.88) !important;
    backdrop-filter: blur(20px) saturate(130%);
    -webkit-backdrop-filter: blur(20px) saturate(130%);
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: var(--lime-dim) !important;
    border-left: 3px solid var(--lime) !important;
    color: var(--lime) !important;
    font-weight: 700 !important;
}
[data-testid="stSidebarNavLink"] {
    border-left: 3px solid transparent;
    border-radius: 10px;
    font-family: var(--font-sans);
    font-size: 0.88rem;
    font-weight: 500;
    transition: all var(--dur) var(--ease);
    color: var(--text-muted) !important;
}
[data-testid="stSidebarNavLink"]:hover {
    background: rgba(182, 255, 59, 0.08) !important;
    color: var(--lime) !important;
    transform: translateX(3px);
}

/* ── 8. BUTTONS ──────────────────────────────────────────────────────────────── */
.stButton > button {
    font-family: var(--font-sans);
    font-size: 0.88rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    border-radius: var(--radius-sm) !important;
    border: 1px solid var(--border) !important;
    background: rgba(255, 255, 255, 0.04) !important;
    color: var(--text) !important;
    padding: 0.6rem 1.3rem !important;
    transition: all var(--dur) var(--ease);
    will-change: transform;
}
.stButton > button:hover {
    border-color: var(--lime) !important;
    box-shadow: 0 4px 20px rgba(182, 255, 59, 0.25) !important;
    transform: translateY(-2px) scale(1.02);
    color: var(--lime) !important;
    background: rgba(182, 255, 59, 0.08) !important;
}
.stButton > button:active {
    transform: translateY(0) scale(0.99);
}

/* PRIMARY BUTTON: Bold Neon Lime with pitch-dark text */
.stButton > button[kind="primary"] {
    background: var(--lime) !important;
    border: 1px solid var(--lime) !important;
    color: var(--text-dark) !important;
    font-family: var(--font-display) !important;
    font-weight: 800 !important;
    font-size: 1.02rem !important;
    letter-spacing: 0.02em !important;
    box-shadow: 0 6px 24px rgba(182, 255, 59, 0.4) !important;
}
.stButton > button[kind="primary"]:hover {
    background: var(--lime-hover) !important;
    border-color: var(--lime-hover) !important;
    color: var(--text-dark) !important;
    box-shadow: 0 10px 36px rgba(182, 255, 59, 0.6) !important;
    transform: translateY(-3px) scale(1.03) !important;
}
.stButton > button[kind="primary"]:active {
    transform: translateY(0) scale(0.98) !important;
}

/* ── 9. INPUTS & SELECTS ─────────────────────────────────────────────────────── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: rgba(10, 20, 14, 0.85) !important;
    border: 1px solid rgba(182, 255, 59, 0.2) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text) !important;
    font-family: var(--font-sans);
    font-size: 0.95rem;
    padding: 12px 16px !important;
    transition: all var(--dur) var(--ease);
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--lime) !important;
    box-shadow: 0 0 16px rgba(182, 255, 59, 0.35) !important;
    outline: none !important;
}
.stSelectbox > div > div,
.stMultiSelect > div > div {
    background: rgba(10, 20, 14, 0.85) !important;
    border: 1px solid rgba(182, 255, 59, 0.2) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text) !important;
    font-family: var(--font-sans);
}

/* ── 10. SLIDERS ─────────────────────────────────────────────────────────────── */
.stSlider [data-baseweb="slider"] [role="slider"] {
    background: var(--lime) !important;
    border: 2px solid #060d0a !important;
    box-shadow: 0 0 12px rgba(182, 255, 59, 0.8) !important;
}
.stSlider [data-baseweb="slider"] [role="progressbar"] {
    background: linear-gradient(90deg, var(--lime), var(--mint)) !important;
}

/* ── 11. TABS: PILL CONTAINER ────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(12, 24, 17, 0.7) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-pill) !important;
    padding: 5px !important;
    gap: 4px;
    width: fit-content;
    margin-bottom: 18px !important;
}
.stTabs [data-baseweb="tab"] {
    font-family: var(--font-display);
    font-size: 0.88rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--text-muted) !important;
    background: transparent !important;
    border: none !important;
    border-radius: var(--radius-pill) !important;
    padding: 8px 22px !important;
    transition: all var(--dur) var(--ease);
}
.stTabs [aria-selected="true"] {
    color: var(--text-dark) !important;
    background: var(--lime) !important;
    box-shadow: 0 2px 14px rgba(182, 255, 59, 0.5) !important;
}

/* ── 12. STAR FEEDBACK WIDGET ────────────────────────────────────────────────── */
[data-testid="stFeedback"] {
    justify-content: center;
    margin-top: 6px;
    margin-bottom: 8px;
}
[data-testid="stFeedback"] button {
    font-size: 1.45rem !important;
    padding: 3px 6px !important;
    transition: transform var(--dur) var(--ease);
    color: var(--lime) !important;
}
[data-testid="stFeedback"] button:hover {
    transform: scale(1.35) rotate(-6deg);
}

/* ── 13. METRICS ─────────────────────────────────────────────────────────────── */
[data-testid="stMetric"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    padding: 18px 22px !important;
    box-shadow: var(--shadow-card);
    transition: border-color var(--dur) var(--ease),
                box-shadow var(--dur) var(--ease),
                transform var(--dur) var(--ease);
    will-change: transform;
}
[data-testid="stMetric"]:hover {
    border-color: var(--border-hover) !important;
    box-shadow: var(--shadow-hover) !important;
    transform: translateY(-3px) scale(1.02);
}
[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
    font-family: var(--font-mono) !important;
    font-size: 0.72rem !important;
    text-transform: uppercase;
    letter-spacing: 0.12em;
}
[data-testid="stMetricValue"] {
    color: var(--lime) !important;
    font-family: var(--font-display) !important;
    font-size: 1.85rem !important;
    font-weight: 800;
}

/* ── 14. EXPANDERS ───────────────────────────────────────────────────────────── */
.stExpander {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
}

/* ── 15. PROGRESS BAR ────────────────────────────────────────────────────────── */
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, var(--lime), var(--mint)) !important;
    border-radius: var(--radius-pill) !important;
    box-shadow: 0 0 12px rgba(182, 255, 59, 0.5);
}
.stProgress > div > div {
    background: rgba(255, 255, 255, 0.08) !important;
    border-radius: var(--radius-pill) !important;
}

/* ── 16. DIVIDERS ────────────────────────────────────────────────────────────── */
hr {
    border: none !important;
    border-top: 1px dashed var(--border) !important;
    margin: 22px 0 !important;
}

/* ── 17. REUSABLE GEN Z COMPONENT CLASSES ────────────────────────────────────── */

/* Typography */
.mrs-title {
    font-family: var(--font-display);
    font-size: 2.3rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--text);
    margin-bottom: 4px;
    line-height: 1.15;
}
.mrs-title span {
    color: var(--lime);
}
.mrs-title::after {
    content: '';
    display: block;
    height: 3px;
    width: 60px;
    background: var(--lime);
    border-radius: var(--radius-pill);
    margin-top: 10px;
    box-shadow: 0 0 12px var(--lime);
}

.mrs-subtitle {
    font-size: 0.92rem;
    color: var(--text-muted);
    letter-spacing: 0.02em;
    margin-bottom: 24px;
    line-height: 1.5;
}

/* Glass Card */
.mrs-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
    box-shadow: var(--shadow-card);
    transition: all var(--dur) var(--ease);
    will-change: transform;
}
.mrs-card:hover {
    border-color: var(--border-hover);
    box-shadow: var(--shadow-hover);
    transform: translateY(-3px) scale(1.01);
}

/* Hero Banner */
.mrs-hero {
    background: linear-gradient(135deg, rgba(16,32,24,0.85) 0%, rgba(10,20,15,0.7) 100%);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 38px 42px;
    margin-bottom: 24px;
    box-shadow: var(--shadow-card);
    position: relative;
    overflow: hidden;
}
.mrs-hero::before {
    content: '';
    position: absolute;
    top: 0;
    right: 0;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(182,255,59,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.mrs-hero-eyebrow {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--lime);
    margin-bottom: 10px;
}
.mrs-hero-title {
    font-family: var(--font-display);
    font-size: clamp(1.8rem, 3.5vw, 2.7rem);
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--text);
    line-height: 1.15;
    margin-bottom: 10px;
}
.mrs-hero-sub {
    font-size: 0.95rem;
    color: var(--text-muted);
    max-width: 580px;
    line-height: 1.6;
}

/* KPI Card */
.mrs-kpi {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 22px 24px;
    text-align: center;
    box-shadow: var(--shadow-card);
    transition: all var(--dur) var(--ease);
    will-change: transform;
}
.mrs-kpi:hover {
    border-color: var(--lime);
    box-shadow: var(--shadow-hover);
    transform: translateY(-3px) scale(1.02);
}
.mrs-kpi-val {
    font-family: var(--font-display);
    font-size: 2.2rem;
    font-weight: 800;
    color: var(--lime);
    line-height: 1;
    margin-bottom: 8px;
}
.mrs-kpi-label {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--text-muted);
}

/* Marquee Ticker */
.mrs-marquee {
    overflow: hidden;
    white-space: nowrap;
    display: flex;
    user-select: none;
    border-top: 1px dashed rgba(182, 255, 59, 0.25);
    border-bottom: 1px dashed rgba(182, 255, 59, 0.25);
    padding: 11px 0;
    margin: 20px 0;
    background: rgba(182, 255, 59, 0.035);
}
.mrs-marquee-content {
    display: flex;
    gap: 32px;
    animation: marqueeScroll 30s linear infinite;
    will-change: transform;
}
.mrs-marquee-item {
    font-family: var(--font-mono);
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--lime);
    display: inline-flex;
    align-items: center;
    gap: 12px;
}
@keyframes marqueeScroll {
    0% { transform: translateX(0); }
    100% { transform: translateX(-50%); }
}

/* Playful Sticker Badges */
.mrs-sticker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--font-mono);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 12px;
    border-radius: var(--radius-pill);
    box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    transform-origin: center;
    transition: transform var(--dur) var(--ease);
    margin-right: 6px;
    margin-bottom: 8px;
}
.mrs-sticker:hover {
    transform: scale(1.1) rotate(0deg) !important;
}
.sticker-lime {
    background: var(--lime);
    color: #060d0a;
    border: 1px solid #060d0a;
    transform: rotate(-2.5deg);
}
.sticker-pink {
    background: var(--pink);
    color: #060d0a;
    border: 1px solid #060d0a;
    transform: rotate(2.5deg);
}
.sticker-lavender {
    background: var(--lavender);
    color: #060d0a;
    border: 1px solid #060d0a;
    transform: rotate(-1.5deg);
}
.sticker-mint {
    background: var(--mint);
    color: #060d0a;
    border: 1px solid #060d0a;
    transform: rotate(2deg);
}

/* Genre Pills */
.mrs-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: var(--radius-pill);
    font-family: var(--font-mono);
    font-size: 0.64rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    color: var(--text-muted);
    margin: 1px 4px 3px 0;
    transition: all var(--dur) var(--ease);
}
.mrs-pill:hover {
    transform: scale(1.05);
}

/* Sidebar Branding */
.mrs-sb-logo {
    text-align: center;
    padding: 16px 0 20px;
}
.mrs-sb-name {
    font-family: var(--font-display);
    font-size: 1.65rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--text);
    display: block;
}
.mrs-sb-name em {
    color: var(--lime);
    font-style: normal;
}
.mrs-sb-sub {
    font-family: var(--font-mono);
    font-size: 0.65rem;
    color: var(--text-muted);
    letter-spacing: 0.14em;
    text-transform: uppercase;
    display: block;
    margin-top: 3px;
}
.mrs-sb-user {
    background: rgba(182, 255, 59, 0.06);
    border: 1px solid rgba(182, 255, 59, 0.2);
    border-radius: 12px;
    padding: 11px 14px;
    margin-bottom: 14px;
}
.mrs-sb-user-name {
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 0.98rem;
    color: var(--text);
}
.mrs-sb-user-role {
    font-family: var(--font-mono);
    font-size: 0.66rem;
    color: var(--lime);
    letter-spacing: 0.08em;
    text-transform: uppercase;
}

/* Movie Poster Card */
.mrs-poster {
    border-radius: var(--radius);
    overflow: hidden;
    position: relative;
    aspect-ratio: 2/3;
    border: 1px solid var(--border);
    background: #08120c;
    box-shadow: var(--shadow-card);
    transition: border-color var(--dur) var(--ease),
                box-shadow var(--dur) var(--ease),
                transform var(--dur) var(--ease);
    will-change: transform;
    min-height: 220px;
}
.mrs-poster:hover {
    border-color: var(--lime);
    box-shadow: 0 16px 36px rgba(0,0,0,0.8), 0 0 22px rgba(182,255,59,0.35);
    transform: translateY(-5px) scale(1.03);
}
.mrs-poster-img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center;
    transition: transform 0.4s var(--ease);
    z-index: 1;
}
.mrs-poster-img[src=""],
.mrs-poster-img:not([src]) {
    display: none !important;
}
.mrs-poster:hover .mrs-poster-img {
    transform: scale(1.06);
}
.mrs-poster-fallback {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 0;
}
.mrs-poster-emoji {
    font-size: 3.5rem;
    opacity: 0.28;
    pointer-events: none;
}
.mrs-poster-scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(
        to top,
        rgba(6,13,10,0.96) 0%,
        rgba(6,13,10,0.65) 45%,
        rgba(6,13,10,0.1) 80%,
        transparent 100%
    );
    pointer-events: none;
    z-index: 2;
}
.mrs-poster-body {
    position: relative;
    z-index: 3;
    padding: 14px 14px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    height: 100%;
}
.mrs-poster-title {
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 1.02rem;
    color: var(--text);
    line-height: 1.25;
    margin-bottom: 2px;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    text-shadow: 0 1px 3px rgba(0,0,0,0.9);
}
.mrs-poster-year {
    font-family: var(--font-mono);
    font-size: 0.7rem;
    color: var(--text-muted);
    margin-bottom: 4px;
    font-weight: 700;
}
.mrs-poster-stars {
    font-size: 0.8rem;
    color: var(--lime);
}
.mrs-poster-count {
    font-family: var(--font-mono);
    font-size: 0.66rem;
    color: var(--text-muted);
}

/* Recommendation Row Card */
.mrs-rec-row {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 14px 20px;
    margin-bottom: 10px;
    display: flex;
    gap: 18px;
    align-items: center;
    box-shadow: var(--shadow-card);
    transition: all var(--dur) var(--ease);
    will-change: transform;
}
.mrs-rec-row:hover {
    border-color: var(--lime);
    box-shadow: var(--shadow-hover);
    transform: translateX(4px) scale(1.01);
}
.mrs-rec-thumb {
    flex-shrink: 0;
    width: 52px;
    height: 76px;
    border-radius: 8px;
    overflow: hidden;
    position: relative;
    border: 1px solid var(--border);
    background: #08120c;
}
.mrs-rec-thumb img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center;
}
.mrs-ring {
    flex-shrink: 0;
    width: 66px;
    height: 66px;
    border-radius: 50%;
    border: 2px solid var(--lime);
    background: rgba(182, 255, 59, 0.08);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    box-shadow: 0 0 16px rgba(182, 255, 59, 0.25);
}
.mrs-ring-val {
    font-family: var(--font-display);
    font-size: 1.15rem;
    font-weight: 800;
    color: var(--lime);
    line-height: 1;
}
.mrs-ring-sub {
    font-family: var(--font-mono);
    font-size: 0.52rem;
    color: var(--text-muted);
    letter-spacing: 0.08em;
    margin-top: 2px;
}
.mrs-rank {
    flex-shrink: 0;
    font-family: var(--font-display);
    font-size: 2rem;
    font-weight: 800;
    color: var(--lime);
    opacity: 0.5;
    width: 34px;
    text-align: right;
    line-height: 1;
}

/* Skeleton Loading Shimmer */
.mrs-skeleton {
    background: linear-gradient(
        90deg,
        rgba(182, 255, 59, 0.03) 25%,
        rgba(182, 255, 59, 0.12) 50%,
        rgba(182, 255, 59, 0.03) 75%
    );
    background-size: 200% 100%;
    animation: shimmer 1.6s infinite;
    border-radius: var(--radius-sm);
}
@keyframes shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}

/* Gradient Text Highlight */
.mrs-gradient-text {
    background: linear-gradient(90deg, var(--lime), var(--mint));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
</style>
"""
