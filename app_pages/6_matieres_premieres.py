import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db as dbmod
import ui
from auth import est_responsable_ou_admin, role_actuel
from config import SEUIL_STOCK_FAIBLE, UNITES_MP
from labels import generer_etiquette_mp, image_png_bytes, nom_fichier_etiquette_mp

utilisateur = st.session_state.get("utilisateur", "")


def charger_matieres(famille, recherche):
    conn = dbmod.get_conn()
    try:
        return dbmod.list_matieres(conn, famille=famille, recherche=recherche or None)
    finally:
        conn.close()


def seuil_effectif_mp(mp, seuils):
    if mp.get("seuil_min") is not None:
        return float(mp["seuil_min"])
    return float(seuils.get(mp["article"], SEUIL_STOCK_FAIBLE))


ui.page_header("Matières premières", "Suivi des matières premières FM et MC : articles, lots, quantités, emplacements et QR Codes dédiés.")

vue = st.segmented_control(
    "Vue", ["Liste et mouvements", "Nouvelle matière première"],
    default="Liste et mouvements", key="mp_vue",
) or "Liste et mouvements"

if vue == "Nouvelle matière première":
    with st.container(border=True):
        st.markdown("**Nouvelle fiche matière première.** L'article doit commencer par FM- ou MC-.")
        with st.form("nouvelle_mp"):
            c1, c2 = st.columns(2)
            with c1:
                article = st.text_input("Article (FM-… ou MC-…)", placeholder="ex : FM-DR17 ou MC-ABC")
                designation = st.text_input("Désignation")
                lot = st.text_input("Numéro du lot", placeholder="ex : LOT-2027-01")
                fournisseur = st.text_input("Fournisseur (optionnel)")
            with c2:
                quantite = st.number_input("Quantité initiale", min_value=0.0, step=1.0)
                unite = st.selectbox("Unité", UNITES_MP)
                emplacement = st.text_input("Emplacement")
                entrepot = st.text_input("Entrepôt", placeholder="ex : ASFM")
                seuil_min = st.number_input("Seuil minimum (0 = seuil global)", min_value=0.0, step=1.0, value=0.0)
            submitted = st.form_submit_button("Créer la fiche", type="primary", width="stretch")
        if submitted:
            if not article.strip():
                st.error("Article obligatoire.")
            elif dbmod.famille_depuis_article(article) is None:
                st.error("Article invalide : préfixe FM ou MC attendu (ex : FM-DR17, MC-ABC).")
            elif not lot.strip():
                st.error("Numéro de lot obligatoire.")
            else:
                conn = dbmod.get_conn()
                try:
                    mp = dbmod.create_matiere(
                        conn, article=article, designation=designation, lot=lot,
                        quantite=quantite, unite=unite, emplacement=emplacement,
                        entrepot=entrepot, fournisseur=fournisseur,
                        seuil_min=(seuil_min or None), cree_par=utilisateur,
                    )
                    st.toast(f"Matière première créée : {mp['article']}")
                    st.session_state["_mp_creee"] = mp["id"]
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
                finally:
                    conn.close()

if vue == "Liste et mouvements":
    f1, f2 = st.columns([1, 2])
    with f1:
        famille = st.segmented_control("Famille", ["Toutes", "FM", "MC"], default="Toutes", key="mp_famille") or "Toutes"
    with f2:
        recherche = st.text_input("Recherche (article, désignation, lot, emplacement)", placeholder="ex : FM-DR17")

    matieres = charger_matieres(famille, recherche)
    conn = dbmod.get_conn()
    try:
        seuils = dbmod.get_seuils(conn)
    finally:
        conn.close()

    if not matieres:
        ui.empty_state("Aucune matière première", "Créez une fiche dans l'onglet « Nouvelle matière première », ou ajustez les filtres.")
        st.stop()

    lignes_df = []
    for mp in matieres:
        seuil = seuil_effectif_mp(mp, seuils)
        qte = float(mp["quantite"])
        statut = "Rupture" if qte <= 0 else ("Stock faible" if qte < seuil else "OK")
        lignes_df.append({
            "ID": mp["id"], "Famille": mp["famille"], "Article": mp["article"],
            "Désignation": mp["designation"], "Lot": mp["lot"], "Quantité": qte,
            "Unité": mp["unite"], "Emplacement": mp["emplacement"], "Entrepôt": mp["entrepot"],
            "Seuil": seuil, "Statut": statut, "Ouvrir": "Ouvrir",
        })

    par_id = {m["id"]: m for m in matieres}
    evenement = st.dataframe(
        lignes_df, width="stretch", hide_index=True,
        on_select="rerun", selection_mode="single-row",
        alt="Liste des matières premières suivies (colonne Ouvrir pour le détail)",
        column_config={
            "Quantité": st.column_config.ProgressColumn(
                "Quantité", min_value=0,
                max_value=max([100.0] + [float(m["quantite"]) for m in matieres]),
                format="%d",
            ),
            "Ouvrir": st.column_config.ButtonColumn("Ouvrir", width="small"),
        },
    )
    st.caption(f"{len(matieres)} fiche(s) — cliquez « Ouvrir » sur une ligne pour son détail.")
    if evenement.selection["rows"]:
        st.session_state["mp_selectionnee"] = lignes_df[evenement.selection["rows"][0]]["ID"]
    choix = st.session_state.get("mp_selectionnee")
    if choix not in par_id:
        choix = matieres[0]["id"]
        st.session_state["mp_selectionnee"] = choix

    ui.section_title("Détail et mouvements")

    conn = dbmod.get_conn()
    try:
        mp = dbmod.get_matiere(conn, choix)
        mouvements = dbmod.list_mouvements(conn, matiere_id=choix, limite=30)
    finally:
        conn.close()

    seuil = seuil_effectif_mp(mp, seuils)
    qte = float(mp["quantite"])
    if qte <= 0:
        ui.statut_badge("Rupture")
    elif qte < seuil:
        ui.statut_badge("Stock faible")
    else:
        ui.statut_badge("OK")
    st.markdown(f"Quantité : **{ui.fmt_qte(qte, mp['unite'])}** (seuil {ui.fmt_nombre(seuil)})")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Article :** {mp['article']} ({mp['famille']})")
        st.markdown(f"**Désignation :** {mp['designation']}")
        st.markdown(f"**Lot :** {mp['lot']}")
        st.markdown(f"**Fournisseur :** {mp['fournisseur'] or '—'}")
    with c2:
        st.markdown(f"**Emplacement :** {mp['emplacement']}")
        st.markdown(f"**Entrepôt / Site :** {mp['entrepot']} / {mp['site']}")
        st.markdown(f"**Réception :** {mp['date_reception']}")
        st.markdown(f"**ID MP :** {mp['id']}")

    etiquette = generer_etiquette_mp(mp)
    col_img, col_actions = st.columns([1, 1])
    with col_img:
        st.image(etiquette, caption="Étiquette QR matière première", width="content",
                 alt=f"Étiquette QR matière première — {mp['article']}, lot {mp['lot']}")
    with col_actions:
        st.download_button(
            "Télécharger l'étiquette (PNG)", data=image_png_bytes(etiquette),
            file_name=nom_fichier_etiquette_mp(mp), mime="image/png", type="primary",
            width="stretch",
        )
        st.caption("Scannez cette étiquette dans la page « Scanner » pour retrouver la fiche.")

    ui.section_title("Entrée / sortie de stock")
    with st.form("mouvement_mp"):
        m1, m2, m3 = st.columns([1, 1, 2])
        with m1:
            sens = st.segmented_control("Sens", ["Entrée (+)", "Sortie (−)"], default="Entrée (+)", key="mp_sens")
        with m2:
            qte_mvt = st.number_input("Quantité", min_value=0.0, step=1.0, key="qte_mvt_mp")
        with m3:
            motif = st.text_input("Motif", placeholder="ex : réception fournisseur, consommation production")
        mvt_envoye = st.form_submit_button("Enregistrer le mouvement", type="primary", width="stretch")
    if mvt_envoye:
        if not sens or qte_mvt <= 0:
            st.error("Quantité nulle ou sens non choisi : rien à enregistrer.")
        else:
            delta = float(qte_mvt) if sens.startswith("Entrée") else -float(qte_mvt)
            conn = dbmod.get_conn()
            try:
                dbmod.move_matiere(conn, choix, delta, motif=motif, utilisateur=utilisateur)
                st.toast("Mouvement enregistré")
                st.rerun()
            except Exception as e:
                st.error(str(e))
            finally:
                conn.close()

    if est_responsable_ou_admin():
        ui.section_title("Seuil minimum de cette fiche")
        ns1, ns2 = st.columns([1, 1])
        with ns1:
            nouveau_seuil = st.number_input(
                "Seuil minimum", min_value=0.0, step=1.0,
                value=float(mp["seuil_min"] or 0.0),
                help="0 = utiliser le seuil global ou celui de l'article (page Alertes).",
                key=f"seuil_mp_{choix}",
            )
        with ns2:
            if st.button("Mettre à jour le seuil"):
                conn = dbmod.get_conn()
                try:
                    dbmod.set_matiere_seuil(conn, choix, nouveau_seuil or None)
                    st.toast("Seuil mis à jour")
                    st.rerun()
                finally:
                    conn.close()
    else:
        st.caption(f"Rôle {role_actuel()} : le seuil se règle par un responsable.")

    if mouvements and st.toggle("Historique des mouvements", key=f"mp_hist_{choix}"):
        st.dataframe(mouvements, width="stretch", hide_index=True,
                     alt="Historique des mouvements de la matière première sélectionnée")
