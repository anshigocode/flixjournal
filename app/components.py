"""
app/components.py
─────────────────
Shared HTML rendering helpers — "neon-forest Gen Z" aesthetic.
All functions return HTML strings for st.markdown(unsafe_allow_html=True).
Zero business logic. Zero state mutation.
"""

import hashlib
from typing import Optional
import pandas as pd

# ── Genre themes & vibrant Gen Z pill palette ──────────────────────────────────
_GENRE_THEMES: dict[str, tuple[str, str]] = {
    "Action":      ("linear-gradient(160deg,#200713,#450a22,#060d0a)", "⚡"),
    "Adventure":   ("linear-gradient(160deg,#061a1f,#0c3540,#060d0a)", "◈"),
    "Animation":   ("linear-gradient(160deg,#180b2b,#301358,#060d0a)", "✦"),
    "Children's":  ("linear-gradient(160deg,#072018,#0f4232,#060d0a)", "❧"),
    "Comedy":      ("linear-gradient(160deg,#1e2604,#3c4c08,#060d0a)", "◉"),
    "Crime":       ("linear-gradient(160deg,#0c1318,#16232e,#060d0a)", "◆"),
    "Documentary": ("linear-gradient(160deg,#051c18,#0c3b32,#060d0a)", "▣"),
    "Drama":       ("linear-gradient(160deg,#0b1528,#152952,#060d0a)", "✦"),
    "Fantasy":     ("linear-gradient(160deg,#1b0d29,#341a4e,#060d0a)", "◇"),
    "Film-Noir":   ("linear-gradient(160deg,#090f0c,#121d17,#060d0a)", "●"),
    "Horror":      ("linear-gradient(160deg,#26080e,#4a0f1b,#060d0a)", "◾"),
    "Musical":     ("linear-gradient(160deg,#240b28,#46164e,#060d0a)", "♪"),
    "Mystery":     ("linear-gradient(160deg,#081324,#0f2444,#060d0a)", "◎"),
    "Romance":     ("linear-gradient(160deg,#28081a,#521034,#060d0a)", "♡"),
    "Sci-Fi":      ("linear-gradient(160deg,#061924,#0c3046,#060d0a)", "◈"),
    "Thriller":    ("linear-gradient(160deg,#241406,#46270b,#060d0a)", "◊"),
    "War":         ("linear-gradient(160deg,#121714,#202923,#060d0a)", "▪"),
    "Western":     ("linear-gradient(160deg,#221a08,#423310,#060d0a)", "◦"),
    "Unknown":     ("linear-gradient(160deg,#0d1812,#182a20,#060d0a)", "◌"),
}

_GENRE_PILL_COLORS: dict[str, str] = {
    "Action":      "#ff5ca8", # hot pink
    "Adventure":   "#38bdf8", # cyan
    "Animation":   "#a78bfa", # lavender
    "Children's":  "#34f5a5", # mint
    "Comedy":      "#b6ff3b", # neon lime
    "Crime":       "#94a3b8", # slate
    "Documentary": "#2dd4bf", # teal
    "Drama":       "#818cf8", # indigo
    "Fantasy":     "#c084fc", # purple
    "Film-Noir":   "#64748b",
    "Horror":      "#f43f5e", # rose
    "Musical":     "#e879f9", # fuchsia
    "Mystery":     "#60a5fa", # blue
    "Romance":     "#ff5ca8", # hot pink
    "Sci-Fi":      "#38bdf8", # cyan
    "Thriller":    "#fb923c", # orange
    "War":         "#9ca3af",
    "Western":     "#facc15", # amber
    "Unknown":     "#6b7280",
}


def _primary_genre(genres_str: str) -> str:
    if not genres_str:
        return "Unknown"
    for g in genres_str.split("|"):
        g = g.strip()
        if g and g not in ("Unknown", "unknown"):
            return g
    return "Unknown"


def _deterministic_theme(genres_str: str, movie_id: int = 0) -> tuple[str, str]:
    genre = _primary_genre(genres_str)
    if genre in _GENRE_THEMES:
        return _GENRE_THEMES[genre]
    choices = list(_GENRE_THEMES.values())
    idx = int(hashlib.md5(str(movie_id).encode()).hexdigest(), 16) % len(choices)
    return choices[idx]


def stars(rating: float) -> str:
    """Converts 1–5 rating to ★/☆ symbols."""
    n = max(0, min(5, int(round(float(rating)))))
    return "★" * n + "☆" * (5 - n)


def genre_pills(genres_str: str) -> str:
    """Returns HTML pill badges for pipe-separated genres."""
    if not genres_str:
        return ""
    bits = []
    for g in genres_str.split("|"):
        g = g.strip()
        if g and g not in ("Unknown", "unknown"):
            color = _GENRE_PILL_COLORS.get(g, "#34f5a5")
            bits.append(
                f'<span class="mrs-pill" style="border-color:{color}44;color:{color};">{g}</span>'
            )
    return "".join(bits)


def render_sticker(text: str, variant: str = "lime") -> str:
    """Renders a playfully angled Gen Z sticker badge."""
    v = variant if variant in ("lime", "pink", "lavender", "mint") else "lime"
    return f'<span class="mrs-sticker sticker-{v}">{text}</span>'


def render_marquee(phrases: Optional[list[str]] = None) -> str:
    """Renders a continuous scrolling ticker marquee."""
    if not phrases:
        phrases = [
            "CINEMA REVOLUTION ✦",
            "AI TASTE ENGINE ✦",
            "RATE 5 FILMS ✦",
            "NO BORING MOVIES ✦",
            "COLLABORATIVE FILTERING ✦",
            "FLIXJOURNAL ✦",
            "YOUR TASTE DNA ✦",
            "DEEP LATENT MATRIX ✦",
        ]
    content = " ".join(f'<span class="mrs-marquee-item">{p}</span>' for p in phrases)
    # Duplicate for smooth infinite loop
    return (
        f'<div class="mrs-marquee">'
        f'<div class="mrs-marquee-content">{content}{content}</div>'
        f'</div>'
    )


def render_movie_card(
    movie_row,
    user_rating: Optional[float] = None,
    poster_url: Optional[str] = None,
    rank: Optional[int] = None,
) -> str:
    """
    Gen Z poster tile with vibrant hover effects and robust image fallback.
    """
    mid   = int(movie_row.get("movie_id", 0))
    title = str(movie_row.get("title", "Untitled"))
    genres= str(movie_row.get("genres", "Unknown"))
    year  = int(movie_row.get("release_year", 0))
    avg_r = float(movie_row.get("avg_rating", 0.0))
    count = int(movie_row.get("rating_count", 0))

    raw_purl = poster_url or movie_row.get("poster_url")
    p_url = str(raw_purl).strip() if (pd.notna(raw_purl) and str(raw_purl).strip() and str(raw_purl).strip() != "nan") else None

    gradient, symbol = _deterministic_theme(genres, mid)
    pills = genre_pills(genres)

    rated_badge = (
        f'<div style="margin-top:4px;font-size:0.75rem;color:var(--lime);font-weight:700;font-family:var(--font-mono);">'
        f'★ {user_rating:.1f} <span style="color:var(--text-muted);font-weight:400;">YOU</span></div>'
    ) if user_rating else ""

    if p_url:
        visual_html = (
            f'<div class="mrs-poster-fallback" style="background:{gradient};">'
            f'<div class="mrs-poster-emoji">{symbol}</div></div>'
            f'<img src="{p_url}" alt="{title}" class="mrs-poster-img" loading="lazy" referrerpolicy="no-referrer" '
            f'onerror="this.remove();" />'
        )
    else:
        visual_html = (
            f'<div class="mrs-poster-fallback" style="background:{gradient};">'
            f'<div class="mrs-poster-emoji">{symbol}</div></div>'
        )

    avg_display = f"{stars(avg_r)} <span class='mrs-poster-count'>({count})</span>" if count else "—"

    return (
        f'<div class="mrs-poster">'
        f'{visual_html}'
        f'<div class="mrs-poster-scrim"></div>'
        f'<div class="mrs-poster-body">'
        f'<div class="mrs-poster-title" title="{title}">{title}</div>'
        f'<div class="mrs-poster-year">{year if year else ""}</div>'
        f'<div style="margin-bottom:6px;">{pills}</div>'
        f'<div class="mrs-poster-stars">{avg_display}</div>'
        f'{rated_badge}'
        f'</div></div>'
    )


def render_rec_card(
    rank: int,
    movie_row,
    is_fallback: bool = False,
    model_name: str = "svd",
) -> str:
    """Horizontal recommendation row with poster thumbnail and neon score ring."""
    mid   = int(movie_row.get("movie_id", 0))
    title = str(movie_row.get("title", "Untitled"))
    genres= str(movie_row.get("genres", "Unknown"))
    year  = int(movie_row.get("release_year", 0))
    pred  = float(movie_row.get("predicted_rating", 0.0))

    raw_purl = movie_row.get("poster_url")
    p_url = str(raw_purl).strip() if (pd.notna(raw_purl) and str(raw_purl).strip() and str(raw_purl).strip() != "nan") else None

    gradient, symbol = _deterministic_theme(genres, mid)
    pills = genre_pills(genres)
    match_pct = int(round(pred / 5.0 * 100))

    if is_fallback:
        tag = '<span class="mrs-sticker sticker-lime" style="font-size:0.6rem;padding:2px 8px;">POPULAR PICK 🔥</span>'
    elif "item" in model_name.lower():
        tag = '<span class="mrs-sticker sticker-pink" style="font-size:0.6rem;padding:2px 8px;">ITEM SIMILARITY ⚡</span>'
    elif "user" in model_name.lower():
        tag = '<span class="mrs-sticker sticker-lavender" style="font-size:0.6rem;padding:2px 8px;">TASTE CLUSTER 👥</span>'
    else:
        tag = '<span class="mrs-sticker sticker-mint" style="font-size:0.6rem;padding:2px 8px;">SVD LATENT 🎯</span>'

    if p_url:
        thumb_html = (
            f'<div class="mrs-rec-thumb" style="background:{gradient};">'
            f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:1.4rem;opacity:0.4;">{symbol}</div>'
            f'<img src="{p_url}" alt="{title}" loading="lazy" referrerpolicy="no-referrer" '
            f'onerror="this.remove();" />'
            f'</div>'
        )
    else:
        thumb_html = (
            f'<div class="mrs-rec-thumb" style="background:{gradient};display:flex;align-items:center;justify-content:center;">'
            f'<div style="font-size:1.4rem;opacity:0.4;">{symbol}</div>'
            f'</div>'
        )

    return (
        f'<div class="mrs-rec-row">'
        f'<div class="mrs-rank">{rank:02d}</div>'
        f'{thumb_html}'
        f'<div style="flex:1;min-width:0;">'
        f'<div style="font-family:var(--font-display);font-weight:700;font-size:1.08rem;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="{title}">{title}</div>'
        f'<div style="font-family:var(--font-mono);font-size:0.72rem;color:var(--text-muted);margin:3px 0;">{year if year else ""}</div>'
        f'<div style="margin-bottom:6px;">{pills}</div>'
        f'{tag}'
        f'</div>'
        f'<div class="mrs-ring">'
        f'<span class="mrs-ring-val">{pred:.1f}</span>'
        f'<span class="mrs-ring-sub">{match_pct}% MATCH</span>'
        f'</div></div>'
    )


def render_kpi_card(label: str, value: str, sub: str = "", accent: str = "var(--lime)") -> str:
    """Gen Z metric tile with glowing value."""
    sub_html = f'<div style="font-family:var(--font-mono);font-size:0.7rem;color:var(--text-muted);margin-top:4px;">{sub}</div>' if sub else ""
    return (
        f'<div class="mrs-kpi">'
        f'<div class="mrs-kpi-val" style="color:{accent};">{value}</div>'
        f'<div class="mrs-kpi-label">{label}</div>'
        f'{sub_html}'
        f'</div>'
    )


def render_hero(title: str, eyebrow: str = "", subtitle: str = "") -> str:
    """Neon-forest hero banner."""
    ey = f'<div class="mrs-hero-eyebrow">{eyebrow}</div>' if eyebrow else ""
    sub = f'<div class="mrs-hero-sub">{subtitle}</div>' if subtitle else ""
    return (
        f'<div class="mrs-hero">'
        f'{ey}'
        f'<div class="mrs-hero-title">{title}</div>'
        f'{sub}'
        f'</div>'
    )


def render_page_title(text: str, subtitle: str = "") -> str:
    """Expressive page title."""
    sub = f'<div class="mrs-subtitle">{subtitle}</div>' if subtitle else ""
    return f'<div class="mrs-title">{text}</div>{sub}'


def skeleton(height: str = "72px", opacity: float = 1.0) -> str:
    """Shimmer skeleton placeholder block."""
    return f'<div class="mrs-skeleton" style="height:{height};margin-bottom:10px;opacity:{opacity};"></div>'
