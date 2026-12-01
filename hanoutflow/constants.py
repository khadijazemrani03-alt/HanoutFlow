"""Constantes métier partagées par l'application."""

PRODUCT_CATEGORIES = [
    "Épicerie",
    "Crèmerie",
    "Boulangerie",
    "Boissons",
    "Hygiène",
    "Bébé",
    "Tabac",
    "Confiserie",
    "Services",
    "Autre",
]

UNITS = ["pièce", "kg", "litre", "paquet", "boîte", "bouteille", "sac", "bidon", "plateau", "carton"]

PAYMENT_METHODS = ["Espèces", "Carte"]

EXPENSE_CATEGORIES = [
    "Loyer",
    "Salaires",
    "Électricité",
    "Eau",
    "Internet",
    "Transport",
    "Emballage",
    "Entretien",
    "Taxes",
    "Divers",
]

EXPENSE_ICONS = {
    "Loyer": "🏠",
    "Salaires": "👥",
    "Électricité": "💡",
    "Eau": "💧",
    "Internet": "📶",
    "Transport": "🚚",
    "Emballage": "🧺",
    "Entretien": "🧹",
    "Taxes": "📄",
    "Divers": "📦",
}

PAGE_TITLES = {
    "dashboard": ("Tableau de bord", "Vue d'ensemble de votre commerce"),
    "stock": ("Stock", "Produits, quantités et alertes"),
    "ventes": ("Ventes", "Caisse et historique"),
    "achats": ("Achats & dépenses", "Approvisionnements et charges"),
    "credits": ("Crédits clients", "Kredi, soldes et remboursements"),
    "stats": ("Statistiques", "Analyse de votre activité"),
    "assistant": ("Hanout AI", "Votre assistant de gestion"),
    "parametres": ("Paramètres", "Votre commerce et vos données"),
}
