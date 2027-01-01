"""Point d'entrée Maklada — navigation moderne st.navigation.

L'authentification et l'initialisation de la base se font ici, une seule
fois ; les pages de app_pages/ sont des scripts directs sans
st.set_page_config (titre/icône gérés par st.Page).
"""
import streamlit as st

import db as dbmod
from auth import exige_connexion

st.set_page_config(page_title="Maklada — Traçabilité QR", layout="wide")
exige_connexion()
dbmod.ensure_db()

accueil = st.Page("app_pages/1_accueil.py", title="Accueil", icon=":material/home:", url_path="accueil", default=True)
etiquette = st.Page("app_pages/2_etiquette_qr.py", title="Étiquette QR", icon=":material/qr_code_2:", url_path="etiquette-qr")
scanner = st.Page("app_pages/3_scanner.py", title="Scanner / Rechercher", icon=":material/photo_camera:", url_path="scanner")
masse = st.Page("app_pages/4_generation_en_masse.py", title="Génération en masse", icon=":material/folder_zip:", url_path="generation-masse")
pdf = st.Page("app_pages/5_planche_pdf.py", title="Planche PDF", icon=":material/picture_as_pdf:", url_path="planche-pdf")
matieres = st.Page("app_pages/6_matieres_premieres.py", title="Matières premières", icon=":material/inventory_2:", url_path="matieres-premieres")
alertes = st.Page("app_pages/7_alertes_stock.py", title="Alertes de stock", icon=":material/notifications_active:", url_path="alertes")
livraisons = st.Page("app_pages/8_livraisons.py", title="Livraisons", icon=":material/local_shipping:", url_path="livraisons")

pg = st.navigation(
    {
        "Stock": [accueil, etiquette, scanner, masse, pdf],
        "Entrepôt": [matieres, alertes],
        "Livraisons": [livraisons],
    },
    position="sidebar",
    expanded=True,
)
pg.run()
