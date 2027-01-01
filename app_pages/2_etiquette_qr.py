import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from labels import generer_etiquette, image_png_bytes, nom_fichier_etiquette
from stock import charger_stock_effectif

df = charger_stock_effectif()

ui.page_header("Étiquette QR", "Recherchez une ligne de stock (produit fini) pour générer son étiquette imprimable.")
recherche = st.text_input("Rechercher", placeholder="ex : AAB-BC, ACIER, OF26-0101")

if recherche:
    resultats = df[
        df["Numéro d'article"].str.contains(recherche, case=False, na=False)
        | df["Nom du produit"].str.contains(recherche, case=False, na=False)
        | df["Numéro du lot"].astype(str).str.contains(recherche, case=False, na=False)
    ]
else:
    resultats = df.head(50)

if resultats.empty:
    ui.empty_state("Aucun résultat", "Essayez un numéro d'article, une désignation ou un lot.")
    st.stop()


def format_choix(i):
    ligne = df.loc[df["id"] == i].iloc[0]
    article = ligne["Numéro d'article"]
    return (
        f"{article} | Lot {ligne['Numéro du lot']} | "
        f"Emp. {ligne['Emplacement']} | {ligne['Entrepôt']} | "
        f"Effectif {ui.fmt_nombre(ligne['Stock effectif'])}"
    )


choix = st.selectbox("Choisir la ligne de stock", resultats["id"], format_func=format_choix)
produit = df[df["id"] == choix].iloc[0]

conn = dbmod.get_conn()
try:
    seuil = dbmod.seuil_pour(conn, str(produit["Numéro d'article"]))
finally:
    conn.close()

eff = produit["Stock effectif"]
if eff != eff:  # NaN
    st.warning("Stock effectif inconnu (quantité vide dans l'export Dynamics).", title="Stock inconnu")
elif eff <= 0:
    ui.statut_badge("Rupture")
    st.markdown("Stock effectif nul pour cette ligne.")
elif eff < seuil:
    ui.statut_badge("Stock faible")
    st.markdown(f"Stock faible : {ui.fmt_nombre(eff)} unités (seuil {ui.fmt_nombre(seuil)}).")

# L'étiquette imprimée reflète le stock effectif courant.
produit_label = produit.to_dict()
produit_label["Stock physique"] = eff if eff == eff else produit["Stock physique"]
label = generer_etiquette(produit_label)
article_p = produit_label["Numéro d'article"]
lot_p = produit_label["Numéro du lot"]
st.image(label, caption="Aperçu de l'étiquette", width="content",
         alt=f"Étiquette QR — article {article_p}, lot {lot_p}")

st.download_button(
    "Télécharger l'étiquette (PNG)",
    data=image_png_bytes(label),
    file_name=nom_fichier_etiquette(produit_label),
    mime="image/png",
    type="primary",
)

with st.expander("Détails complets de la ligne"):
    st.json({k: (None if isinstance(v, float) and v != v else v) for k, v in produit.to_dict().items()})
