import io
import zipfile

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui
from labels import generer_etiquette, nom_fichier_etiquette
from stock import stock_csv

df = stock_csv()

ui.page_header("Génération en masse", "Générez toutes les étiquettes d'un entrepôt (ou d'une recherche) en un seul ZIP.")
mode = st.segmented_control("Filtrer par", ["Entrepôt", "Recherche texte"], default="Entrepôt", key="masse_mode") or "Entrepôt"

if mode == "Entrepôt":
    entrepot = st.selectbox("Entrepôt", sorted(df["Entrepôt"].dropna().unique().tolist()))
    lignes = df[df["Entrepôt"] == entrepot]
else:
    terme = st.text_input("Recherche (article, désignation ou lot)")
    if terme:
        lignes = df[
            df["Numéro d'article"].str.contains(terme, case=False, na=False)
            | df["Nom du produit"].str.contains(terme, case=False, na=False)
            | df["Numéro du lot"].astype(str).str.contains(terme, case=False, na=False)
        ]
    else:
        lignes = df.head(0)

st.write(f"**{len(lignes):,}** ligne(s) correspondante(s).".replace(",", " "))
if len(lignes) > 300:
    st.warning("Plus de 300 lignes sélectionnées — la génération peut prendre du temps.")

if lignes.empty:
    ui.empty_state("Aucune ligne", "Choisissez un entrepôt ou saisissez une recherche.")
else:
    st.dataframe(
        lignes[["Numéro d'article", "Nom du produit", "Numéro du lot", "Emplacement", "Entrepôt"]].head(50),
        width="stretch", hide_index=True,
        alt="Aperçu des lignes dont l'étiquette sera générée dans le ZIP",
    )
    if len(lignes) > 50:
        st.caption(f"Aperçu limité à 50 lignes — les {len(lignes):,} étiquettes seront générées dans le ZIP.".replace(",", " "))

    if st.button(f"Générer {len(lignes):,} étiquette(s) (ZIP)".replace(",", " "), type="primary"):
        with st.spinner("Génération en cours..."):
            barre = st.progress(0, text="Génération des étiquettes...")
            buf_zip = io.BytesIO()
            total = max(1, len(lignes))
            with zipfile.ZipFile(buf_zip, "w", zipfile.ZIP_DEFLATED) as zf:
                noms_utilises = set()
                for rang, (_, produit) in enumerate(lignes.iterrows(), start=1):
                    label = generer_etiquette(produit)
                    nom = nom_fichier_etiquette(produit)
                    base_nom = nom
                    compteur = 1
                    while nom in noms_utilises:
                        nom = base_nom.replace(".png", f"_{compteur}.png")
                        compteur += 1
                    noms_utilises.add(nom)
                    img_buf = io.BytesIO()
                    label.save(img_buf, format="PNG")
                    zf.writestr(nom, img_buf.getvalue())
                    barre.progress(rang / total, text=f"Étiquette {rang}/{total}")
            barre.progress(1.0, text="Terminé")
            st.session_state["_zip_masse"] = buf_zip.getvalue()
            st.success(f"{len(lignes):,} étiquette(s) générée(s).".replace(",", " "))

    if st.session_state.get("_zip_masse"):
        st.download_button(
            "Télécharger le ZIP",
            data=st.session_state["_zip_masse"],
            file_name="etiquettes_maklada.zip",
            mime="application/zip",
            type="primary",
        )
