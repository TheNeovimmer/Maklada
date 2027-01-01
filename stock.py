"""Chargement du stock Dynamics (CSV, lecture seule) et stock effectif.

Stock effectif d'une ligne = Stock physique CSV + delta des mouvements
(livraisons/annulations enregistrées dans SQLite). Le CSV n'est jamais modifié.
"""
import pandas as pd
import streamlit as st

from config import STOCK_CSV_PATH


def load_stock(path=STOCK_CSV_PATH):
    return pd.read_csv(path)


def avec_stock_effectif(df, deltas_par_ligne):
    """Retourne une copie avec colonne 'Stock effectif' (NaN si stock CSV vide)."""
    out = df.copy()
    delta = out["id"].astype(int).map(lambda i: float(deltas_par_ligne.get(int(i), 0.0)))
    base = pd.to_numeric(out["Stock physique"], errors="coerce")
    out["Stock effectif"] = base + delta.where(base.notna(), 0)
    out.loc[base.isna(), "Stock effectif"] = float("nan")
    return out


@st.cache_data(show_spinner=False, ttl=600)
def stock_csv():
    """CSV Dynamics mis en cache (source lecture seule, partagé par toutes les pages)."""
    return load_stock()


def charger_stock_effectif():
    """CSV + mouvements SQLite. Non caché : les mouvements changent à chaque écriture
    (la lecture SQLite d'agrégats est rapide ; seul le CSV 16k lignes est caché)."""
    import db as dbmod

    conn = dbmod.get_conn()
    try:
        return avec_stock_effectif(stock_csv(), dbmod.mouvements_par_ligne(conn))
    finally:
        conn.close()


def stock_effectif_ligne(df_effectif, ligne_id):
    """Stock effectif d'une ligne, ou None si inconnu (vide dans le CSV)."""
    rows = df_effectif[df_effectif["id"] == int(ligne_id)]
    if rows.empty:
        return None
    v = rows.iloc[0]["Stock effectif"]
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    return float(v)
