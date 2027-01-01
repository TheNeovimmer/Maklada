import io

import os
import sys

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import storage
import ui
from labels import generer_etiquette
from stock import stock_csv

df = stock_csv()

ui.page_header("Planche d'étiquettes PDF", "Générez un PDF prêt à imprimer avec plusieurs étiquettes par page (A4).")
mode = st.segmented_control("Filtrer par", ["Entrepôt", "Recherche texte"], default="Entrepôt", key="pdf_mode") or "Entrepôt"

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
if len(lignes) > 200:
    st.warning("Plus de 200 lignes — le PDF sera volumineux et long à générer.")

if lignes.empty:
    ui.empty_state("Aucune ligne", "Choisissez un entrepôt ou saisissez une recherche.")
elif st.button(f"Générer le PDF ({len(lignes):,} étiquette(s))".replace(",", " "), type="primary"):
    with st.spinner("Génération du PDF en cours..."):
        buf_pdf = io.BytesIO()
        c = canvas.Canvas(buf_pdf, pagesize=A4)
        page_w, page_h = A4
        marge = 10 * mm
        cols, rows = 2, 5
        etiquette_w = (page_w - 2 * marge) / cols
        etiquette_h = (page_h - 2 * marge) / rows

        barre = st.progress(0, text="Génération du PDF...")
        total = max(1, len(lignes))
        for idx, (_, produit) in enumerate(lignes.iterrows()):
            pos_sur_page = idx % (cols * rows)
            if pos_sur_page == 0 and idx != 0:
                c.showPage()
            col = pos_sur_page % cols
            row = pos_sur_page // cols
            x = marge + col * etiquette_w
            y = page_h - marge - (row + 1) * etiquette_h

            img = generer_etiquette(produit, label_w=520, label_h=260)
            img_buf = io.BytesIO()
            img.save(img_buf, format="PNG")
            img_buf.seek(0)
            from reportlab.lib.utils import ImageReader

            marge_interne = 3 * mm
            cell_w = etiquette_w - 2 * marge_interne
            cell_h = etiquette_h - 2 * marge_interne
            ratio = min(cell_w / 520, cell_h / 260)
            draw_w, draw_h = 520 * ratio, 260 * ratio

            c.rect(x, y, etiquette_w, etiquette_h)
            c.drawImage(ImageReader(img_buf), x + (etiquette_w - draw_w) / 2, y + (etiquette_h - draw_h) / 2,
                        width=draw_w, height=draw_h)
            barre.progress((idx + 1) / total, text=f"Étiquette {idx + 1}/{total}")
        barre.progress(1.0, text="Terminé")
        c.save()
        buf_pdf.seek(0)
        st.session_state["_pdf_planche"] = buf_pdf.getvalue()
        st.session_state.pop("_pdf_planche_lien", None)
        try:
            stocke = storage.deposer(buf_pdf.getvalue(), "planche_etiquettes_maklada.pdf", "application/pdf")
            if stocke:
                st.session_state["_pdf_planche_lien"] = storage.lien_telechargement(*stocke)
        except Exception as e:
            st.warning(f"Stockage Neon indisponible : le PDF reste téléchargeable ci-dessous ({e}).")
        st.success(f"PDF généré : {len(lignes):,} étiquette(s).".replace(",", " "))

if st.session_state.get("_pdf_planche"):
    st.download_button(
        "Télécharger le PDF",
        data=st.session_state["_pdf_planche"],
        file_name="planche_etiquettes_maklada.pdf",
        mime="application/pdf",
        type="primary",
    )
if st.session_state.get("_pdf_planche_lien"):
    st.link_button("Ouvrir le lien de téléchargement (Neon Object Storage)", st.session_state["_pdf_planche_lien"])
