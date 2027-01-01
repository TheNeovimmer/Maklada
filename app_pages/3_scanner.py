import os
import sys

import streamlit as st
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from config import STATUT_LIVRAISON_LABELS
from scan import classifier_qr, decoder_qr
from stock import charger_stock_effectif

df = charger_stock_effectif()

if "recherches_recentes" not in st.session_state:
    st.session_state["recherches_recentes"] = []

ui.page_header("Scanner / Rechercher", "Photographiez une étiquette QR — produit fini, matière première (FM/MC) ou bordereau de livraison — ou recherchez par article, désignation ou lot.")


def seuil_article(article):
    conn = dbmod.get_conn()
    try:
        return dbmod.seuil_pour(conn, str(article))
    finally:
        conn.close()


def afficher_fiche_produit(produit):
    eff = produit["Stock effectif"]
    seuil = seuil_article(produit["Numéro d'article"])
    if eff != eff:
        st.warning("Stock effectif inconnu (vide dans l'export).", title="Stock inconnu")
    elif eff <= 0:
        ui.statut_badge("Rupture")
    elif eff < seuil:
        ui.statut_badge("Stock faible")
        st.markdown(f"Stock faible : {ui.fmt_nombre(eff)} (seuil {ui.fmt_nombre(seuil)})")
    else:
        ui.statut_badge("OK")

    article = produit["Numéro d'article"]
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Article :** {article}")
        st.markdown(f"**Désignation :** {ui.fmt_nombre(produit['Nom du produit']) if not isinstance(produit['Nom du produit'], str) else produit['Nom du produit']}")
        st.markdown(f"**Lot :** {produit['Numéro du lot']}")
        st.markdown(f"**Emplacement :** {produit['Emplacement']}")
    with c2:
        st.markdown(f"**Entrepôt :** {produit['Entrepôt']}")
        st.markdown(f"**Site :** {produit['Site']}")
        st.markdown(f"**Stock physique (export) :** {ui.fmt_nombre(produit['Stock physique'])}")
        st.markdown(f"**Stock effectif :** {ui.fmt_nombre(eff)}")
        st.markdown(f"**ID ligne :** {produit['id']}")


def afficher_fiche_mp(mp):
    seuil = mp["seuil_min"] if mp.get("seuil_min") is not None else seuil_article(mp["article"])
    qte = float(mp["quantite"])
    if qte <= 0:
        ui.statut_badge("Rupture")
    elif qte < float(seuil):
        ui.statut_badge("Stock faible")
        st.markdown(f"Seuil : {ui.fmt_nombre(seuil)}")
    else:
        ui.statut_badge("OK")
    st.markdown("**Matière première — famille " + str(mp["famille"]) + "**")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Article :** {mp['article']}")
        st.markdown(f"**Désignation :** {mp['designation']}")
        st.markdown(f"**Lot :** {mp['lot']}")
        st.markdown(f"**Emplacement :** {mp['emplacement']}")
    with c2:
        st.markdown(f"**Entrepôt :** {mp['entrepot']}")
        st.markdown(f"**Site :** {mp['site']}")
        st.markdown(f"**Quantité :** {ui.fmt_qte(qte, mp['unite'])}")
        st.markdown(f"**ID MP :** {mp['id']}")


def afficher_fiche_livraison(liv):
    label = STATUT_LIVRAISON_LABELS.get(liv["statut"], liv["statut"])
    mapping = {"EN_PREPARATION": "En préparation", "EXPEDIEE": "Expédiée", "LIVREE": "Livrée", "ANNULEE": "Annulée"}
    ui.statut_badge(mapping.get(liv["statut"], label))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Bordereau :** {liv['code']}")
        st.markdown(f"**Client :** {liv['client']}")
    with c2:
        st.markdown(f"**Date :** {liv['date_livraison']}")
        st.markdown(f"**Créée par :** {liv['cree_par']}")
    if liv["lignes"]:
        st.dataframe(
            [{"Article": l["article"], "Lot": l["lot"], "Quantité": l["quantite"],
              "Emplacement": l["emplacement"], "Entrepôt": l["entrepot"]} for l in liv["lignes"]],
            width="stretch", hide_index=True,
            alt=f"Lignes du bordereau {liv['code']}",
        )


def traiter_contenu_qr(contenu):
    type_, ident = classifier_qr(contenu)
    if type_ == "INCONNU" or ident is None:
        st.warning(f"QR Code non reconnu (format inattendu) : `{contenu}`")
        return
    conn = dbmod.get_conn()
    try:
        if type_ == "STOCK":
            match = df[df["id"] == ident]
            if match.empty:
                st.error("QR produit fini reconnu mais ligne introuvable dans le stock.")
            else:
                st.success("Ligne de stock trouvée.")
                afficher_fiche_produit(match.iloc[0])
        elif type_ == "MP":
            mp = dbmod.get_matiere(conn, ident)
            if mp is None:
                st.error("QR matière première reconnu mais fiche introuvable.")
            else:
                st.success("Matière première trouvée.")
                afficher_fiche_mp(mp)
        elif type_ == "LIVRAISON":
            liv = dbmod.get_livraison(conn, ident)
            if liv is None:
                st.error("QR bordereau reconnu mais livraison introuvable.")
            else:
                st.success("Bordereau de livraison trouvé.")
                afficher_fiche_livraison(liv)
    finally:
        conn.close()


mode = st.segmented_control(
    "Mode", ["Scanner une étiquette", "Recherche manuelle"],
    default="Scanner une étiquette", key="scanner_mode",
)

if mode == "Scanner une étiquette":
    st.write("Prenez en photo ou importez l'étiquette contenant le QR Code.")
    photo = st.camera_input("Prendre une photo") or st.file_uploader(
        "Ou importer une image", type=["png", "jpg", "jpeg"]
    )
    if photo is not None:
        contenu = decoder_qr(Image.open(photo).convert("RGB"))
        if contenu:
            st.write(f"Contenu détecté : `{contenu}`")
            traiter_contenu_qr(contenu)
            st.toast("QR Code lu")
        else:
            st.error("Aucun QR Code détecté dans l'image. Réessayez avec une photo plus nette.",
                     title="QR non détecté")

if mode == "Recherche manuelle":
    if st.session_state["recherches_recentes"]:
        st.caption("Recherches récentes :")
        cols = st.columns(len(st.session_state["recherches_recentes"]))
        for c, terme in zip(cols, st.session_state["recherches_recentes"]):
            if c.button(terme, key=f"recent_{terme}"):
                st.session_state["recherche_input"] = terme

    recherche = st.text_input("Article, désignation ou lot", key="recherche_input")
    if recherche:
        resultats = df[
            df["Numéro d'article"].str.contains(recherche, case=False, na=False)
            | df["Nom du produit"].str.contains(recherche, case=False, na=False)
            | df["Numéro du lot"].astype(str).str.contains(recherche, case=False, na=False)
        ]
        conn = dbmod.get_conn()
        try:
            mps = dbmod.list_matieres(conn, recherche=recherche)
        finally:
            conn.close()

        if resultats.empty and not mps:
            ui.empty_state("Aucun résultat", "Vérifiez l'orthographe ou essayez le numéro de lot.")
        else:
            if not resultats.empty:
                st.session_state["recherches_recentes"] = (
                    [recherche] + [r for r in st.session_state["recherches_recentes"] if r != recherche]
                )[:8]
                st.caption(f"{len(resultats)} ligne(s) produit fini — 20 premières affichées")
                for _, produit in resultats.head(20).iterrows():
                    with st.container(border=True):
                        afficher_fiche_produit(produit)
            if mps:
                st.caption(f"{len(mps)} matière(s) première(s)")
                for mp in mps:
                    with st.container(border=True):
                        afficher_fiche_mp(mp)
