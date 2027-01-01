"""Configuration globale de l'application."""

# Seuil par défaut (global) en dessous duquel un stock est considéré "faible".
# Peut être surchargé par article dans la table `seuils` (page Alertes).
SEUIL_STOCK_FAIBLE = 50

# Base SQLite locale (tables MP, seuils, livraisons, mouvements).
DB_PATH = "data/maklada.db"

# Export Dynamics AX existant (lecture seule : le stock effectif est calculé
# en appliquant le registre de mouvements, jamais en réécrivant ce CSV).
STOCK_CSV_PATH = "data/stock_maklada.csv"

# Familles de matières premières suivies (préfixe de l'article : FM-*, MC-*).
FAMILLES_MP = ("FM", "MC")

# Unités proposées pour les matières premières.
UNITES_MP = ("kg", "L", "pièce", "m", "tonne", "palette")

# Statuts de livraison (produits finis).
STATUTS_LIVRAISON = ("EN_PREPARATION", "EXPEDIEE", "LIVREE", "ANNULEE")

STATUT_LIVRAISON_LABELS = {
    "EN_PREPARATION": "En préparation",
    "EXPEDIEE": "Expédiée",
    "LIVREE": "Livrée",
    "ANNULEE": "Annulée",
}
