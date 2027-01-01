import io

import pandas as pd
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from alertes import calculer_alertes
from auth import est_responsable_ou_admin
from stock import avec_stock_effectif, stock_csv


@st.cache_data(show_spinner=False, ttl=10)
def charger_donnees():
    conn = dbmod.get_conn()
    try:
        df = avec_stock_effectif(stock_csv(), dbmod.mouvements_par_ligne(conn))
        seuils = dbmod.get_seuils(conn)
        matieres = dbmod.list_matieres(conn)
        alertes, resume = calculer_alertes(df, matieres, seuils)
        return df, seuils, alertes, resume
    finally:
        conn.close()


df, seuils, alertes, resume = charger_donnees()

ui.page_header("Alertes de stock", "Ruptures et stocks faibles, calculés par article (produits finis et matières premières FM/MC) sur le stock effectif.")

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui.kpi_card("Ruptures", resume["ruptures"])
with c2:
    ui.kpi_card("Stocks faibles", resume["faibles"])
with c3:
    ui.kpi_card("Stocks inconnus", resume["inconnus"], "Quantité vide dans l'export Dynamics")
with c4:
    ui.kpi_card("Alertes totales", resume["total"])

f1, f2, f3 = st.columns(3)
with f1:
    type_label = st.pills(
        "Type d'alerte", ["Toutes", "Rupture", "Stock faible", "Stock inconnu"],
        selection_mode="single", default="Toutes", required=False, key="alertes_type",
    ) or "Toutes"
    type_filtre = {"Toutes": "Toutes", "Rupture": "RUPTURE", "Stock faible": "FAIBLE", "Stock inconnu": "INCONNU"}[type_label]
with f2:
    portee_filtre = st.segmented_control(
        "Portée", ["Toutes", "Produit fini", "Matière première"],
        default="Toutes", key="alertes_portee",
    ) or "Toutes"
with f3:
    fam_filtre = st.segmented_control(
        "Famille MP", ["Toutes", "FM", "MC"], default="Toutes", key="alertes_famille",
    ) or "Toutes"

filtrees = [
    a for a in alertes
    if (type_filtre == "Toutes" or a["type"] == type_filtre)
    and (portee_filtre == "Toutes" or a["portee"] == portee_filtre)
    and (fam_filtre == "Toutes" or a.get("famille") == fam_filtre)
]

if not filtrees:
    ui.empty_state("Aucune alerte", "Aucun article en rupture ou sous son seuil avec ces filtres.")
else:
    lignes = []
    for a in filtrees:
        lignes.append({
            "Type": {"RUPTURE": "Rupture", "FAIBLE": "Stock faible", "INCONNU": "Stock inconnu"}[a["type"]],
            "Portée": a["portee"] + (f" ({a['famille']})" if a.get("famille") else ""),
            "Article": a["article"], "Désignation": a["designation"],
            "Lot": a["lot"], "Emplacement": a["emplacement"], "Entrepôt": a["entrepot"],
            "Stock": a["stock"], "Seuil": a["seuil"], "Lignes": a["nb_lignes"],
        })
    st.dataframe(lignes, width="stretch", hide_index=True,
                 alt="Alertes de stock filtrées (ruptures, stocks faibles, stocks inconnus)")
    buf = io.BytesIO()
    pd.DataFrame(lignes).to_csv(buf, index=False)
    st.download_button(
        "Exporter les alertes (CSV)", data=buf.getvalue(),
        file_name="alertes_stock.csv", mime="text/csv", type="primary",
    )

st.divider()
ui.section_title("Seuils minimums par article")
st.caption("Le seuil d'un article s'applique au total de son stock effectif. Sans seuil propre, le seuil global de `config.py` s'applique.")

conn = dbmod.get_conn()
try:
    articles_connus = sorted(df["Numéro d'article"].dropna().unique().tolist())
    mps_connues = sorted({m["article"] for m in dbmod.list_matieres(conn)})
finally:
    conn.close()
articles_connus = sorted(set(articles_connus) | set(mps_connues))

if seuils and est_responsable_ou_admin():
    with st.form("seuils_editor_form"):
        edites = st.data_editor(
            pd.DataFrame([{"Article": a, "Seuil minimum": s} for a, s in sorted(seuils.items())]),
            num_rows="fixed", disabled=["Article"], width="stretch", hide_index=True,
            key="seuils_editor",
            column_config={"Seuil minimum": st.column_config.NumberColumn("Seuil minimum", min_value=0, step=1)},
        )
        if st.form_submit_button("Enregistrer les seuils modifiés", type="primary"):
            conn = dbmod.get_conn()
            try:
                for _, r in edites.iterrows():
                    if float(r["Seuil minimum"]) != float(seuils.get(str(r["Article"]), -1)):
                        dbmod.set_seuil(conn, str(r["Article"]), float(r["Seuil minimum"]))
                charger_donnees.clear()
                st.toast("Seuils mis à jour")
                st.rerun()
            finally:
                conn.close()
elif seuils:
    st.dataframe(
        [{"Article": a, "Seuil minimum": s} for a, s in sorted(seuils.items())],
        width="stretch", hide_index=True,
        alt="Seuils minimums personnalisés par article",
    )
else:
    st.info("Aucun seuil personnalisé pour le moment : le seuil global s'applique partout.")

if est_responsable_ou_admin():
    with st.container(border=True):
        with st.form("nouveau_seuil"):
            c1, c2 = st.columns([2, 1])
            with c1:
                art = st.selectbox("Article", articles_connus)
            with c2:
                val = st.number_input("Seuil minimum", min_value=0.0, step=1.0, value=50.0)
            ok = st.form_submit_button("Enregistrer le seuil", type="primary")
        if ok:
            conn = dbmod.get_conn()
            try:
                dbmod.set_seuil(conn, art, val)
                charger_donnees.clear()
                st.toast(f"Seuil enregistré pour {art}")
                st.rerun()
            finally:
                conn.close()
else:
    st.caption("Seuls les rôles admin et responsable peuvent modifier les seuils.")
