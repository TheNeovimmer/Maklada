import datetime

import os
import sys

import streamlit as st
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from auth import est_responsable_ou_admin
from config import STATUTS_LIVRAISON, STATUT_LIVRAISON_LABELS
from labels import generer_bordereau_livraison, image_png_bytes, nom_fichier_bordereau
from scan import classifier_qr, decoder_qr
from stock import charger_stock_effectif, stock_effectif_ligne

utilisateur = st.session_state.get("utilisateur", "")

df = charger_stock_effectif()


def dispo_ligne(ligne_id):
    return stock_effectif_ligne(df, ligne_id)


def afficher_bordereau(liv):
    bordereau = generer_bordereau_livraison(liv)
    st.image(bordereau, caption=f"Bordereau {liv['code']} (QR à imprimer / joindre à l'envoi)", width="content",
             alt=f"Bordereau de livraison {liv['code']} — client {liv['client']}")
    st.download_button(
        "Télécharger le bordereau (PNG)", data=image_png_bytes(bordereau),
        file_name=nom_fichier_bordereau(liv), mime="image/png", type="primary",
        key=f"dl_bord_{liv['id']}",
    )


vue = st.segmented_control(
    "Vue", ["Nouvelle livraison", "Historique"], default="Nouvelle livraison", key="liv_vue",
) or "Nouvelle livraison"

if vue == "Nouvelle livraison":
    ui.section_title("Produit fini — par sélection ou par scan QR (obligatoire)")
    mode = st.segmented_control(
        "Choisir le produit par", ["Sélection manuelle", "Scan QR"],
        default="Sélection manuelle", key="liv_mode",
    ) or "Sélection manuelle"

    ligne_choisie = None
    if mode == "Scan QR":
        st.write("Photographiez l'étiquette du produit fini à livrer : le QR détermine la ligne de stock et le lot.")
        photo = st.camera_input("Prendre une photo de l'étiquette") or st.file_uploader(
            "Ou importer une image", type=["png", "jpg", "jpeg"], key="liv_scan"
        )
        if photo is not None:
            contenu = decoder_qr(Image.open(photo).convert("RGB"))
            if not contenu:
                st.error("Aucun QR Code détecté. Réessayez avec une photo plus nette ou passez en sélection manuelle.")
            else:
                type_, ident = classifier_qr(contenu)
                if type_ != "STOCK" or ident is None:
                    st.error(f"QR lu ({contenu}) : ce n'est pas une étiquette de produit fini — livraison refusée.")
                else:
                    match = df[df["id"] == ident]
                    if match.empty:
                        st.error("QR produit fini reconnu mais ligne introuvable dans le stock.")
                    else:
                        ligne_choisie = match.iloc[0]
                        art = ligne_choisie["Numéro d'article"]
                        st.success(f"Ligne identifiée par QR : {art} · Lot {ligne_choisie['Numéro du lot']}")
    else:
        recherche = st.text_input("Rechercher le produit fini", placeholder="ex : AAB-BC, ACIER, OF26-0101")
        if recherche:
            resultats = df[
                df["Numéro d'article"].str.contains(recherche, case=False, na=False)
                | df["Nom du produit"].str.contains(recherche, case=False, na=False)
                | df["Numéro du lot"].astype(str).str.contains(recherche, case=False, na=False)
            ]
        else:
            resultats = df.head(50)
        if resultats.empty:
            ui.empty_state("Aucun résultat", "Essayez un numéro d'article ou un lot.")
        else:
            def fmt_ligne(i):
                l = df.loc[df["id"] == i].iloc[0]
                art = l["Numéro d'article"]
                return (f"{art} | Lot {l['Numéro du lot']} | Emp. {l['Emplacement']} | "
                        f"{l['Entrepôt']} | Effectif {ui.fmt_nombre(l['Stock effectif'])}")

            choix = st.selectbox("Ligne de stock (produit fini)", resultats["id"], format_func=fmt_ligne)
            ligne_choisie = df[df["id"] == choix].iloc[0]

    if ligne_choisie is not None:
        dispo = dispo_ligne(int(ligne_choisie["id"]))
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                art = ligne_choisie["Numéro d'article"]
                st.markdown(f"**Article**\n\n{art}")
            with c2:
                st.markdown(f"**Lot / Emplacement**\n\n{ligne_choisie['Numéro du lot']} · {ligne_choisie['Emplacement']}")
            with c3:
                st.markdown(f"**Stock effectif dispo**\n\n{ui.fmt_nombre(dispo)}")

    ui.section_title("Détails de la livraison")
    with st.form("nouvelle_livraison"):
        client = st.text_input("Client *", placeholder="Nom du client destinataire")
        c1, c2 = st.columns(2)
        with c1:
            date_livraison = st.date_input("Date de livraison", value=datetime.date.today())
        with c2:
            statut_initial = st.selectbox(
                "Statut initial",
                ["EN_PREPARATION", "EXPEDIEE"],
                format_func=lambda s: STATUT_LIVRAISON_LABELS[s],
                help="Le stock est décrémenté à l'expédition (ou à la livraison directe), jamais en préparation.",
            )
        quantite = st.number_input("Quantité à livrer *", min_value=0.0, step=1.0)
        notes = st.text_input("Notes (optionnel)", placeholder="ex : référence commande client")
        st.caption("La quantité est validée contre le stock effectif à l'enregistrement.")
        envoye = st.form_submit_button("Enregistrer la livraison", type="primary", width="stretch")

    if envoye:
        if ligne_choisie is None:
            st.error("Choisissez d'abord le produit fini (sélection ou scan QR obligatoire).")
        elif not client.strip():
            st.error("Client obligatoire.")
        elif quantite <= 0:
            st.error("Quantité doit être supérieure à 0.")
        else:
            conn = dbmod.get_conn()
            try:
                liv = dbmod.create_livraison(
                    conn, client=client, date_livraison=date_livraison.isoformat(),
                    ligne=ligne_choisie.to_dict(), quantite=quantite,
                    statut=statut_initial, notes=notes, cree_par=utilisateur,
                    stock_effectif_ligne=dispo_ligne,
                )
                st.session_state["_liv_creee"] = liv["id"]
                st.toast(f"Livraison {liv['code']} enregistrée")
                st.rerun()
            except Exception as e:
                st.error(str(e))
            finally:
                conn.close()

    if st.session_state.get("_liv_creee"):
        conn = dbmod.get_conn()
        try:
            liv = dbmod.get_livraison(conn, st.session_state["_liv_creee"])
        finally:
            conn.close()
        if liv:
            st.success(f"Livraison {liv['code']} créée.")
            afficher_bordereau(liv)

if vue == "Historique":
    f1, f2 = st.columns([1, 2])
    with f1:
        filtre_statut = st.segmented_control(
            "Statut", ["Tous"] + list(STATUTS_LIVRAISON), default="Tous", key="liv_filtre_statut",
            format_func=lambda s: "Tous" if s == "Tous" else STATUT_LIVRAISON_LABELS[s],
        ) or "Tous"
    with f2:
        filtre_client = st.text_input("Client (recherche)", placeholder="Nom du client")

    conn = dbmod.get_conn()
    try:
        livraisons = dbmod.list_livraisons(conn, statut=filtre_statut, client=filtre_client or None)
    finally:
        conn.close()

    if not livraisons:
        ui.empty_state("Aucune livraison", "Aucune livraison avec ces filtres. Créez-en une dans l'onglet « Nouvelle livraison ».")
        st.stop()

    lignes_hist = [{
        "Code": l["code"], "Date": l["date_livraison"], "Client": l["client"],
        "Statut": STATUT_LIVRAISON_LABELS[l["statut"]], "Lignes": l["nb_lignes"],
        "Quantité totale": l["quantite_totale"], "Créée par": l["cree_par"], "Détail": "Détail",
    } for l in livraisons]
    evenement = st.dataframe(
        lignes_hist, width="stretch", hide_index=True,
        on_select="rerun", selection_mode="single-row",
        alt="Historique des livraisons (colonne Détail pour ouvrir un bordereau)",
        column_config={"Détail": st.column_config.ButtonColumn("Détail", width="small")},
    )
    st.caption("Cliquez « Détail » sur une ligne pour ouvrir son bordereau.")
    if evenement.selection["rows"]:
        st.session_state["liv_selectionnee"] = livraisons[evenement.selection["rows"][0]]["id"]
    choix = st.session_state.get("liv_selectionnee")
    if choix not in {l["id"] for l in livraisons}:
        choix = livraisons[0]["id"]
        st.session_state["liv_selectionnee"] = choix

    ui.section_title("Détail d'une livraison")

    conn = dbmod.get_conn()
    try:
        liv = dbmod.get_livraison(conn, choix)
    finally:
        conn.close()

    ui.statut_badge(STATUT_LIVRAISON_LABELS[liv["statut"]])
    st.markdown(f"**Client :** {liv['client']} · **Date :** {liv['date_livraison']} · **Créée par :** {liv['cree_par']}")
    if liv["notes"]:
        st.markdown(f"**Notes :** {liv['notes']}")
    if liv["lignes"]:
        st.dataframe(
            [{"Article": l["article"], "Désignation": l["designation"], "Lot": l["lot"],
              "Quantité": l["quantite"], "Emplacement": l["emplacement"], "Entrepôt": l["entrepot"]}
             for l in liv["lignes"]],
            width="stretch", hide_index=True,
            alt=f"Lignes de la livraison {liv['code']}",
        )

    autorisees = dbmod.TRANSITIONS_LIVRAISON.get(liv["statut"], set())
    if autorisees:
        ui.section_title("Changer le statut")
        libelles = {"EXPEDIEE": "Marquer expédiée", "LIVREE": "Marquer livrée", "ANNULEE": "Annuler"}
        inverse = {v: k for k, v in libelles.items()}
        action = st.menu_button(
            "Changer le statut",
            options=[libelles[c] for c in sorted(autorisees)],
            key=f"menu_statut_{liv['id']}", icon=":material/more_vert:",
        )
        if action:
            nouveau = inverse[action]
            if nouveau == "ANNULEE" and not est_responsable_ou_admin():
                st.error("Seuls les rôles admin et responsable peuvent annuler une livraison.",
                         title="Action refusée")
            else:
                conn = dbmod.get_conn()
                try:
                    dbmod.changer_statut_livraison(
                        conn, choix, nouveau, utilisateur=utilisateur,
                        stock_effectif_ligne=dispo_ligne,
                    )
                    st.toast(f"Statut : {STATUT_LIVRAISON_LABELS[nouveau]}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
                finally:
                    conn.close()
        st.caption("Expédiée/Livrée décrémente le stock effectif ; annuler une expédition le restaure.")
    else:
        st.caption("Statut final atteint : plus de transition possible.")

    afficher_bordereau(liv)
