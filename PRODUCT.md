# Product — Maklada QR Traçabilité

Outil interne d'entrepôt (mode Operate) pour suivre le stock issu de
Dynamics AX, les matières premières FM/MC et les livraisons de produits
finis, avec génération et scan de QR Codes.

- Utilisateurs : admin, responsable, magasinier (auth `auth.py`).
- Usage scène : bureau **et téléphone en entrepôt** (scan caméra, lumière vive).
- Vérité produit : le CSV Dynamics est la référence initiale en lecture
  seule ; l'application calcule un stock effectif via le registre de
  mouvements SQLite. Les QR `MAKLADA-ID:` déjà imprimés restent valables.
- Direction visuelle (brief utilisateur) : light industriel.
