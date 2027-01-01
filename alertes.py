"""
Alertes de stock, calculées (jamais stockées) :

- RUPTURE  : stock effectif total d'un article == 0 explicitement
             (un stock vide dans le CSV est « inconnu », pas une rupture)
- FAIBLE   : stock effectif total < seuil_min propre à l'article
             (table `seuils`, repli sur SEUIL_STOCK_FAIBLE global)
- INCONNU  : toutes les lignes de l'article ont un stock vide dans le CSV
- MP       : même logique sur la quantité des matières premières suivies
"""
import pandas as pd

from config import SEUIL_STOCK_FAIBLE


def calculer_alertes(df_effectif, matieres, seuils):
    """df_effectif : DataFrame avec 'Stock effectif'. Retourne (alertes, resume)."""
    alertes = []

    if df_effectif is not None and not df_effectif.empty:
        base = pd.to_numeric(df_effectif["Stock effectif"], errors="coerce")
        tmp = df_effectif.assign(_eff=base)
        for article, grp in tmp.groupby("Numéro d'article", dropna=False):
            known = grp["_eff"].dropna()
            designation = grp["Nom du produit"].iloc[0] if "Nom du produit" in grp else ""
            seuil = float(seuils.get(article, SEUIL_STOCK_FAIBLE))
            if known.empty:
                alertes.append({
                    "type": "INCONNU", "portee": "Produit fini", "famille": "",
                    "article": article, "designation": designation, "lot": "",
                    "emplacement": "", "entrepot": "", "stock": None,
                    "seuil": seuil, "nb_lignes": int(len(grp)),
                })
                continue
            total = float(known.sum())
            type_ = "RUPTURE" if total <= 0 else ("FAIBLE" if total < seuil else None)
            if type_:
                alertes.append({
                    "type": type_, "portee": "Produit fini", "famille": "",
                    "article": article, "designation": designation, "lot": "",
                    "emplacement": "", "entrepot": "", "stock": total,
                    "seuil": seuil, "nb_lignes": int(len(grp)),
                })

    for mp in matieres or []:
        seuil_mp = mp.get("seuil_min")
        if seuil_mp is None:
            seuil_mp = float(seuils.get(mp["article"], SEUIL_STOCK_FAIBLE))
        qte = float(mp["quantite"])
        type_ = "RUPTURE" if qte <= 0 else ("FAIBLE" if qte < float(seuil_mp) else None)
        if type_:
            alertes.append({
                "type": type_, "portee": "Matière première", "famille": mp.get("famille", ""),
                "article": mp["article"], "designation": mp.get("designation", ""),
                "lot": mp.get("lot", ""), "emplacement": mp.get("emplacement", ""),
                "entrepot": mp.get("entrepot", ""), "stock": qte,
                "seuil": float(seuil_mp), "nb_lignes": 1,
                "unite": mp.get("unite", ""),
            })

    ordre = {"RUPTURE": 0, "FAIBLE": 1, "INCONNU": 2}
    alertes.sort(key=lambda a: (ordre.get(a["type"], 3), str(a["article"])))
    resume = {
        "ruptures": sum(1 for a in alertes if a["type"] == "RUPTURE"),
        "faibles": sum(1 for a in alertes if a["type"] == "FAIBLE"),
        "inconnus": sum(1 for a in alertes if a["type"] == "INCONNU"),
        "total": len(alertes),
    }
    return alertes, resume
