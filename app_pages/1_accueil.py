import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from alertes import calculer_alertes
from config import SEUIL_STOCK_FAIBLE
from stock import avec_stock_effectif, stock_csv

ui.page_header("Maklada — Traçabilité par QR Code", "Données issues de l'export Dynamics AX, corrigées par les mouvements enregistrés dans l'application (livraisons, matières premières).")

seuil = st.sidebar.number_input(
    "Seuil de stock faible (repli global)", min_value=0, value=SEUIL_STOCK_FAIBLE, step=10
)


@st.cache_data(show_spinner=False, ttl=10)
def charger_alertes(seuil_global):
    conn = dbmod.get_conn()
    try:
        df = avec_stock_effectif(stock_csv(), dbmod.mouvements_par_ligne(conn))
        seuils = dbmod.get_seuils(conn)
        if seuil_global != SEUIL_STOCK_FAIBLE:
            tous = {a: seuil_global for a in df["Numéro d'article"].dropna().unique()}
            seuils = {**tous, **seuils}
        matieres = dbmod.list_matieres(conn)
        alertes, resume = calculer_alertes(df, matieres, seuils)
        return df, seuils, alertes, resume
    finally:
        conn.close()


@st.fragment(parallel=True)
def section_kpis():
    df, _seuils, _alertes, resume = charger_alertes(int(seuil))
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi_card("Ruptures", resume["ruptures"], "Articles à stock effectif nul (page Alertes pour le détail)")
    with c2:
        ui.kpi_card("Stock faible", resume["faibles"], "Articles sous leur seuil minimum")
    with c3:
        ui.kpi_card("Stock inconnu", resume["inconnus"], "Articles sans quantité dans l'export")
    with c4:
        ui.kpi_card("Alertes totales", resume["total"])
    c5, c6, c7, c8 = st.columns(4)
    nb_articles = int(df["Numéro d'article"].nunique())
    nb_entrepots = int(df["Entrepôt"].nunique())
    with c5:
        ui.kpi_card("Lignes de stock", f"{len(df):,}".replace(",", " "),
                    f"{nb_articles} articles · {nb_entrepots} entrepôts")
    with c6:
        ui.kpi_card("Articles distincts", nb_articles)
    with c7:
        ui.kpi_card("Entrepôts", int(df["Entrepôt"].nunique()))
    with c8:
        total = df["Stock effectif"].sum(min_count=1)
        ui.kpi_card("Stock effectif total", ui.fmt_nombre(total) if total == total else "—")
    if resume["ruptures"]:
        st.error(f"{resume['ruptures']} article(s) en rupture. Ouvrez la page « Alertes » pour la liste complète.",
                 title="Ruptures détectées")


@st.fragment(parallel=True)
def section_graphiques():
    df, _seuils, _alertes, resume = charger_alertes(int(seuil))
    agg = (
        df.groupby("Entrepôt")["Stock effectif"].sum(min_count=1)
        .fillna(0).reset_index()
        .sort_values("Stock effectif", ascending=False)
    )
    source = [
        {"Entrepôt": str(r["Entrepôt"]), "Stock": float(r["Stock effectif"])}
        for _, r in agg.iterrows()
    ]
    opt_stock = {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 8, "right": 8, "top": 40, "bottom": 8, "containLabel": True},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value"},
        "dataset": {"dimensions": ["Entrepôt", "Stock"], "source": source},
        "series": [{
            "type": "bar", "encode": {"x": "Entrepôt", "y": "Stock"},
            "itemStyle": {"color": "#0F4C81", "borderRadius": [4, 4, 0, 0]},
        }],
    }
    opt_alertes = {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 8, "right": 8, "top": 40, "bottom": 8, "containLabel": True},
        "xAxis": {"type": "category", "data": ["Ruptures", "Stocks faibles", "Stocks inconnus"]},
        "yAxis": {"type": "value"},
        "series": [{
            "type": "bar",
            "data": [
                {"value": resume["ruptures"], "itemStyle": {"color": "#B42318", "borderRadius": [4, 4, 0, 0]}},
                {"value": resume["faibles"], "itemStyle": {"color": "#DC6803", "borderRadius": [4, 4, 0, 0]}},
                {"value": resume["inconnus"], "itemStyle": {"color": "#667085", "borderRadius": [4, 4, 0, 0]}},
            ],
        }],
    }
    col_g, col_a = st.columns(2)
    with col_g:
        with st.card(label="Stock effectif par entrepôt", height="stretch"):
            st.echarts_chart(opt_stock, key="accueil_stock_entrepôts",
                             alt="Graphique : stock effectif total par entrepôt")
    with col_a:
        with st.card(label="Alertes par type", height="stretch"):
            st.echarts_chart(opt_alertes, key="accueil_alertes_types",
                             alt="Graphique : nombre d'alertes par type (ruptures, stocks faibles, stocks inconnus)")


with st.skeleton(height=260):
    section_kpis()

with st.skeleton(height=340):
    section_graphiques()

st.divider()

df, _seuils, alertes, _resume = charger_alertes(int(seuil))
vue = st.segmented_control(
    "Vue", ["Tout le stock", "Alertes (aperçu)"], default="Tout le stock", key="accueil_vue"
)

if vue != "Alertes (aperçu)":
    entrepot_filtre = st.selectbox(
        "Filtrer par entrepôt", ["Tous"] + sorted(df["Entrepôt"].dropna().unique().tolist())
    )
    df_affiche = df if entrepot_filtre == "Tous" else df[df["Entrepôt"] == entrepot_filtre]
    st.dataframe(
        df_affiche[["id", "Numéro d'article", "Nom du produit", "Numéro du lot", "Emplacement",
                    "Site", "Entrepôt", "Stock physique", "Stock effectif"]].head(200),
        width="stretch", hide_index=True,
        alt="Lignes de stock avec stock physique (export) et stock effectif",
        column_config={
            "Stock effectif": st.column_config.ProgressColumn(
                "Stock effectif", min_value=0,
                max_value=max(100.0, float(df["Stock effectif"].max() or 0)),
                format="%d",
            ),
        },
    )
    st.caption(f"{len(df_affiche):,} lignes correspondantes (200 premières affichées)".replace(",", " "))
else:
    if not alertes:
        ui.empty_state("Aucune alerte", "Aucun article en rupture ou sous son seuil minimum.")
    else:
        _r = charger_alertes(int(seuil))[3]
        st.warning(f"{_r['total']} alerte(s) au total — détail et export CSV dans la page « Alertes ».",
                   title="Aperçu des alertes")
        apercu = [
            {"Type": a["type"], "Portée": a["portee"], "Article": a["article"],
             "Désignation": a["designation"], "Stock": a["stock"], "Seuil": a["seuil"]}
            for a in alertes[:50]
        ]
        st.dataframe(apercu, width="stretch", hide_index=True,
                     alt="Aperçu des alertes de stock (50 premières)")

st.divider()
st.info(
    "**Étiquette QR** : créer une étiquette imprimable pour une ligne de stock.\n\n"
    "**Scanner** : photographier une étiquette (produit fini, matière première ou bordereau) pour retrouver sa fiche.\n\n"
    "**Matières premières** : suivi FM / MC avec QR.\n\n"
    "**Livraisons** : produits finis, décrément du stock et bordereau QR.",
    title="Pages de l'application",
)
