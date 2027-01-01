"""
Design system Streamlit — « Light industriel », mode Operate.

Tokens (voir DESIGN.md) : fond clair lisible en entrepôt, bleu acier en
primaire, ambre réservé aux alertes, rouge/vert aux statuts uniquement.
Jamais de couleur seule pour un statut : pastille + libellé texte.
Pas de dégradés, rythmes d'espacement multiples de 4px, boutons >= 44px,
mouvement limité aux transitions d'état (150-250 ms), coupé si
prefers-reduced-motion.
"""
import streamlit as st

# --- Tokens -------------------------------------------------------------
PRIMARY = "#0F4C81"
PRIMARY_DARK = "#0B3A66"
TEXT = "#16202A"
MUTED = "#4A5A6A"
BG = "#F7F9FB"
SURFACE = "#FFFFFF"
SIDEBAR_BG = "#EDF1F5"
BORDER = "#C9D4DF"

FONT_STACK = "'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"

CSS = """
<style>
:root {
  --mak-primary: %(primary)s;
  --mak-primary-dark: %(primary_dark)s;
  --mak-text: %(text)s;
  --mak-muted: %(muted)s;
  --mak-bg: %(bg)s;
  --mak-surface: %(surface)s;
  --mak-border: %(border)s;
}
html, body, [class*="css"] { font-family: %(font)s; }
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--mak-surface);
  border: 1px solid var(--mak-border);
  border-radius: 12px;
}
[data-testid="stMetricLabel"] p { color: var(--mak-muted); font-weight: 600; }
[data-testid="stMetricValue"] {
  color: var(--mak-text); font-variant-numeric: tabular-nums; font-weight: 700;
}
[data-testid="stMetricDelta"] { font-variant-numeric: tabular-nums; }
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  min-height: 44px; border-radius: 8px; font-weight: 600;
  transition: background-color 180ms ease-out, border-color 180ms ease-out;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--mak-primary); color: var(--mak-primary-dark);
}
.stTextInput input, .stNumberInput input, .stSelectbox select, .stDateInput input {
  border-radius: 8px; min-height: 44px;
}
:focus-visible { outline: 3px solid var(--mak-primary); outline-offset: 2px; }
[data-testid="stDataFrame"] { font-variant-numeric: tabular-nums; }
.mak-title { font-size: 1.75rem; font-weight: 700; line-height: 1.2; margin: 0 0 4px 0; color: var(--mak-text); }
.mak-subtitle { color: var(--mak-muted); font-size: 1rem; margin: 0 0 16px 0; max-width: 75ch; }
.mak-h2 { font-size: 1.25rem; font-weight: 700; margin: 24px 0 8px 0; color: var(--mak-text); }
.mak-brand { font-size: 1.25rem; font-weight: 800; letter-spacing: 0.02em; color: var(--mak-primary-dark); }
.mak-brand-sub { color: var(--mak-muted); font-size: 0.85rem; margin-bottom: 12px; }
.mak-user { color: var(--mak-text); font-size: 0.9rem; padding: 8px 0; }
.mak-badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 2px 10px; border-radius: 999px; font-size: 0.82rem; font-weight: 700;
  border: 1px solid currentColor; white-space: nowrap;
}
.mak-badge::before { content: ""; width: 8px; height: 8px; border-radius: 50%%; background: currentColor; }
.mak-badge-rupture { color: #8F1D1D; background: #FDECEC; }
.mak-badge-faible { color: #6B3E00; background: #FEF3DF; }
.mak-badge-ok { color: #14532D; background: #E5F4EA; }
.mak-badge-info { color: #0B3A66; background: #E6EEF7; }
.mak-badge-neutre { color: #33475B; background: #EDF1F5; }
.mak-empty { text-align: center; color: var(--mak-muted); padding: 24px 16px; }
.mak-empty-title { color: var(--mak-text); font-weight: 700; font-size: 1.05rem; margin-bottom: 4px; }
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
</style>
""" % {
    "primary": PRIMARY, "primary_dark": PRIMARY_DARK, "text": TEXT, "muted": MUTED,
    "bg": BG, "surface": SURFACE, "sidebar_bg": SIDEBAR_BG, "border": BORDER, "font": FONT_STACK,
}


def inject_style():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title, subtitle=""):
    st.title(title)
    if subtitle:
        st.markdown(f'<p class="mak-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def section_title(text):
    st.markdown(f'<div class="mak-h2">{text}</div>', unsafe_allow_html=True)


def kpi_card(label, value, help_text=None, delta=None):
    with st.container(border=True):
        st.metric(label, value, delta=delta, help=help_text)


def badge(statut):
    """Pastille de statut : classe CSS selon le type, libellé toujours visible."""
    cle = str(statut).strip().lower()
    classes = {
        "rupture": "mak-badge-rupture", "faible": "mak-badge-faible",
        "stock faible": "mak-badge-faible", "ok": "mak-badge-ok",
        "livrée": "mak-badge-ok", "livree": "mak-badge-ok",
        "expédiée": "mak-badge-info", "expediee": "mak-badge-info",
        "en préparation": "mak-badge-neutre", "en_preparation": "mak-badge-neutre",
        "annulée": "mak-badge-rupture", "annulee": "mak-badge-rupture",
        "inconnu": "mak-badge-neutre",
    }
    cls = classes.get(cle, "mak-badge-info")
    label = str(statut).replace("_", " ").title() if "_" in str(statut) else str(statut)
    return f'<span class="mak-badge {cls}">{label}</span>'


def badge_type_alerte(type_):
    labels = {"RUPTURE": "Rupture", "FAIBLE": "Stock faible", "INCONNU": "Stock inconnu"}
    return badge(labels.get(type_, type_))


def statut_badge(text):
    """Badge natif st.badge (couleur + libellé, jamais la couleur seule)."""
    cle = str(text).strip().lower()
    couleurs = {
        "rupture": "red", "annulée": "red", "annulee": "red",
        "faible": "orange", "stock faible": "orange",
        "ok": "green", "livrée": "green", "livree": "green",
        "expédiée": "blue", "expediee": "blue",
        "inconnu": "gray", "stock inconnu": "gray",
        "en préparation": "gray", "en_preparation": "gray",
    }
    return st.badge(str(text), color=couleurs.get(cle, "blue"))


def empty_state(titre, hint=""):
    html = f'<div class="mak-empty"><div class="mak-empty-title">{titre}</div>'
    if hint:
        html += f"<div>{hint}</div>"
    html += "</div>"
    with st.container(border=True):
        st.markdown(html, unsafe_allow_html=True)


def brand_sidebar(utilisateur=None, role=None):
    with st.sidebar:
        st.markdown(
            '<div class="mak-brand">MAKLADA</div><div class="mak-brand-sub">Traçabilité par QR Code</div>',
            unsafe_allow_html=True,
        )
        if utilisateur:
            st.markdown(
                f'<div class="mak-user">Connecté : <strong>{utilisateur}</strong> ({role or "?"})</div>',
                unsafe_allow_html=True,
            )


def fmt_nombre(x):
    if x is None:
        return "—"
    try:
        if isinstance(x, float) and x != x:
            return "—"
    except Exception:
        pass
    if isinstance(x, str):
        return x
    return f"{float(x):,.0f}".replace(",", " ")


def fmt_qte(x, unite=""):
    base = fmt_nombre(x)
    return f"{base} {unite}".strip()
