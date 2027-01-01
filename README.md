# Maklada — Traçabilité par QR Code

Application Streamlit de suivi de stock : produits finis (export Dynamics AX),
matières premières **FM/MC**, alertes de stock et livraisons avec QR Codes.

## Lancer l'application (uv, recommandé)

```bash
uv python install 3.12     # une seule fois
uv sync                    # crée .venv/ et télécharge les dépendances
uv run streamlit run app.py
```

Sans activation : `uv run` suffit. Alternative classique :
`python3.12 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
(`requirements.txt` est régénéré depuis `pyproject.toml`/`uv.lock`).

Comptes par défaut (à changer dans `data/utilisateurs.csv`) :
`admin/admin123` · `responsable/resp123` · `magasinier/mag123`.

## Données

- `data/stock_maklada.csv` — export Dynamics AX (**lecture seule**).
- `data/maklada.db` — SQLite créée au premier lancement : matières
  premières, seuils par article, livraisons, registre de mouvements.
  Le stock effectif = stock CSV + mouvements (livraisons/annulations).
- Les anciens QR `MAKLADA-ID:{id}` restent valables ; nouveaux formats :
  `MAKLADA-MP:{id}` (matière première), `MAKLADA-LIV:{id}` (bordereau).

## Base de données et services Neon

Le projet Neon est lié (`.neon`) et décrit dans `neon.ts`. Sans
`DATABASE_URL`, l'application utilise SQLite local (`data/maklada.db`).

- **Postgres** — `DATABASE_URL` (poolée, requêtes) et `DATABASE_URL_UNPOOLED`
  (schéma/DDL). Tables créées au démarrage (`db.ensure_db`).
- **Object Storage** — `storage.py` dépose les planches PDF générées dans le
  bucket privé `uploads` et affiche un lien de téléchargement présigné
  (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`,
  `AWS_REGION`). Sans ces variables, le stockage est désactivé.
- **Auth, Functions, Realtime** — provisionnés dans Neon (`neon deploy`),
  non branchés dans l'application : l'authentification reste celle de
  `auth.py`, et les clients Neon Auth / Realtime / Functions sont en JS.

En local, `neon deploy` écrit les variables dans `.env.local`, lu
automatiquement au démarrage. Sur Streamlit Community Cloud, copier les
mêmes variables dans les **Secrets** de l'application.

Commandes Neon : `neon deploy` (applique `neon.ts` et rafraîchit `.env.local`),
`neon status`, `neon logs query --branch production --since 1h`.

## Déploiement Streamlit Community Cloud

1. Pousser le dépôt sur GitHub (`main`).
2. Sur https://share.streamlit.io : **Create app** → dépôt `TheNeovimmer/Maklada`,
   branche `main`, fichier principal `app.py`.
3. Dans **Settings → Secrets**, coller les variables de `.env.local`
   (`DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `NEON_*`, `AWS_*`).
4. Déployer ; l'application crée les tables dans Neon au premier lancement.

Structure : `app.py` (entrée, `st.navigation`) + `app_pages/` (les écrans),
logique dans `db.py` / `stock.py` / `alertes.py` / `labels.py`.
Design system : voir `DESIGN.md` (tokens) et `ui.py` (composants partagés).
