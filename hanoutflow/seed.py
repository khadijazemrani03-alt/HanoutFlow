"""Jeu de données de démonstration réaliste pour un hanout marocain.

Les données sont cohérentes : stocks, ventes, achats, dépenses et crédits
sont simulés jour par jour sur les 75 derniers jours.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta

from hanoutflow.db import set_settings

# (nom, catégorie, unité, prix d'achat, prix de vente, stock initial, seuil alerte, poids de vente)
PRODUCTS = [
    ("Lait Centrale 1L", "Crèmerie", "pièce", 7.30, 9.00, 60, 12, 10),
    ("Yaourt Jaouda nature", "Crèmerie", "pièce", 2.00, 3.00, 70, 15, 7),
    ("Fromage La Vache Qui Rit 8 parts", "Crèmerie", "boîte", 11.20, 14.00, 24, 6, 4),
    ("Beurre Président 250g", "Crèmerie", "pièce", 24.00, 30.00, 12, 3, 2),
    ("Œufs (plateau de 30)", "Crèmerie", "plateau", 38.00, 46.00, 14, 4, 4),
    ("Pain de ménage", "Boulangerie", "pièce", 1.00, 1.50, 80, 20, 16),
    ("Pain complet", "Boulangerie", "pièce", 1.50, 2.00, 40, 12, 5),
    ("Huile Lesieur 5L", "Épicerie", "bidon", 89.00, 105.00, 16, 4, 3),
    ("Huile d'olive 1L", "Épicerie", "bouteille", 55.00, 70.00, 9, 3, 2),
    ("Sucre blanc 1kg", "Épicerie", "kg", 8.00, 10.00, 40, 10, 6),
    ("Farine de blé 5kg", "Épicerie", "sac", 32.00, 38.00, 14, 4, 3),
    ("Riz long grain 1kg", "Épicerie", "kg", 11.00, 15.00, 24, 6, 3),
    ("Thé Sultan 200g", "Épicerie", "boîte", 21.00, 28.00, 28, 6, 6),
    ("Café Dubois 250g", "Épicerie", "paquet", 29.00, 37.00, 14, 4, 3),
    ("Nescafé 100g", "Épicerie", "pot", 28.00, 36.00, 12, 3, 2),
    ("Pâtes spaghetti 500g", "Épicerie", "paquet", 5.00, 7.00, 34, 8, 4),
    ("Tomate concentrée 400g", "Épicerie", "boîte", 6.50, 8.50, 28, 6, 4),
    ("Sardines Titus", "Épicerie", "boîte", 5.50, 7.00, 36, 8, 5),
    ("Thon Nautilus 160g", "Épicerie", "boîte", 11.00, 15.00, 20, 5, 3),
    ("Sel fin 1kg", "Épicerie", "paquet", 2.50, 3.50, 22, 5, 2),
    ("Biscuits Cup Cake", "Épicerie", "paquet", 3.50, 5.50, 42, 10, 6),
    ("Chocolat Aiguebelle 100g", "Épicerie", "tablette", 5.00, 7.00, 30, 8, 4),
    ("Chips", "Épicerie", "paquet", 4.00, 6.50, 36, 8, 5),
    ("Coca-Cola 1.5L", "Boissons", "bouteille", 9.00, 13.00, 48, 12, 9),
    ("Eau minérale Sidi Ali 1.5L", "Boissons", "bouteille", 4.50, 6.00, 72, 18, 11),
    ("Jus Marrakech 1L", "Boissons", "brique", 6.00, 8.50, 36, 10, 5),
    ("Red Bull 250ml", "Boissons", "canette", 12.00, 17.00, 20, 6, 3),
    ("Savon de Marseille", "Hygiène", "pièce", 3.50, 5.00, 30, 6, 3),
    ("Détergent Tide 3kg", "Hygiène", "sac", 39.00, 50.00, 12, 3, 3),
    ("Eau de javel", "Hygiène", "bouteille", 5.00, 7.00, 22, 5, 3),
    ("Papier toilette 4 rouleaux", "Hygiène", "pack", 12.00, 17.00, 18, 4, 3),
    ("Couches Pampers T3", "Bébé", "paquet", 75.00, 95.00, 8, 2, 2),
    ("Cigarettes Marlboro (paquet)", "Tabac", "paquet", 38.00, 42.00, 40, 10, 10),
    ("Recharge téléphone 10 DH", "Services", "recharge", 9.50, 10.00, 200, 20, 8),
    ("Bonbon à l'unité", "Confiserie", "pièce", 0.50, 1.00, 300, 30, 7),
    ("Piles LR6 (paquet de 4)", "Autre", "paquet", 12.00, 18.00, 15, 4, 0),
    ("Cirage noir", "Autre", "boîte", 8.00, 12.00, 10, 3, 0),
    ("Bougie parfumée", "Autre", "pièce", 6.00, 10.00, 8, 3, 0),
]

CLIENTS = [
    ("Youssef Benali", "06 61 22 34 56", "Voisin, paie en fin de semaine"),
    ("Fatima Zahra Idrissi", "06 70 12 45 89", ""),
    ("Mohamed Amine", "06 55 78 90 12", "Travaille à la pharmacie d'en face"),
    ("Khadija Alaoui", "06 62 34 11 78", ""),
    ("Rachid Bourkia", "06 66 90 44 21", "Client du quartier"),
    ("Salma El Fassi", "06 77 21 88 34", ""),
    ("Abdelkarim Tazi", "06 50 66 77 12", "Prend souvent du crédit"),
    ("Hassan Oudghiri", "06 63 18 25 47", ""),
]

SUPPLIERS = [
    "Grossiste Derb Omar",
    "Distributeur Centrale Laitière",
    "Marché de gros Casablanca",
    "Fournisseur boissons Atlas",
    "Dépôt Tabac & Presse",
]

EXPENSE_CATEGORIES = [
    "Loyer", "Salaires", "Électricité", "Eau", "Internet", "Transport",
    "Emballage", "Entretien", "Taxes", "Divers",
]


def seed_demo_data(conn) -> bool:
    """Insère un historique de démonstration. Retourne False si des données existent."""
    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] > 0:
        return False

    rnd = random.Random(20261201)
    today = date.today()
    now = datetime.now()
    start_day = today - timedelta(days=74)

    # ---------------------------------------------------------------- produits
    products = []
    for name, category, unit, buy, sell, stock, alert, weight in PRODUCTS:
        cur = conn.execute(
            "INSERT INTO products (name, category, unit, purchase_price, sale_price, stock,"
            " stock_alert, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
            (name, category, unit, buy, sell, stock, alert, f"{start_day} 08:00:00"),
        )
        pid = cur.lastrowid
        products.append({
            "id": pid, "name": name, "category": category, "unit": unit,
            "buy": buy, "sell": sell, "stock": float(stock), "alert": alert,
            "weight": weight,
        })
        conn.execute(
            "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
            " VALUES (?, ?, ?, 'inventaire', 'Stock initial', 'Stock de départ')",
            (pid, f"{start_day} 08:00:00", stock),
        )

    # ---------------------------------------------------------------- clients
    clients = []
    for name, phone, note in CLIENTS:
        cur = conn.execute(
            "INSERT INTO clients (name, phone, note, created_at) VALUES (?, ?, ?, ?)",
            (name, phone, note, f"{start_day} 09:00:00"),
        )
        clients.append({"id": cur.lastrowid, "name": name})

    sales: list[tuple] = []
    sale_items: list[tuple] = []
    purchases: list[tuple] = []
    purchase_items: list[tuple] = []
    expenses: list[tuple] = []
    credits: list[tuple] = []
    movements: list[tuple] = []
    sale_id = 0
    purchase_id = 0

    # ---------------------------------------------------------------- simulation
    day = start_day
    while day <= today:
        is_weekend = day.weekday() >= 5
        nb_sales = rnd.randint(28, 44) if is_weekend else rnd.randint(20, 34)
        if day == today:
            nb_sales = max(4, nb_sales // 3)

        # plage horaire (les ventes du jour ne dépassent pas l'heure actuelle)
        if day == today:
            end_min = max(30, now.hour * 60 + now.minute - 5)
            start_min = max(0, end_min - 11 * 60)
        else:
            end_min = 21 * 60 + 30
            start_min = 8 * 60

        # réassort tous les 2 à 3 jours
        if (day - start_day).days % 3 == 0 or day == today:
            low = [p for p in products if p["stock"] < max(p["alert"] * 2, 10)]
            if low:
                purchase_id += 1
                supplier = rnd.choice(SUPPLIERS)
                p_time = f"{day.isoformat()} 10:{rnd.randint(0, 59):02d}:00"
                total_purchase = 0.0
                chosen = rnd.sample(low, min(len(low), rnd.randint(3, 9)))
                for p in chosen:
                    target = rnd.randint(45, 110)
                    qty = max(5, target - int(p["stock"]))
                    if qty <= 0:
                        continue
                    cost = round(p["buy"] * qty, 2)
                    total_purchase = round(total_purchase + cost, 2)
                    purchase_items.append(
                        (purchase_id, p["id"], p["name"], qty, p["buy"], cost)
                    )
                    p["stock"] += qty
                    movements.append((
                        p["id"], p_time, qty, "achat", f"Achat #{purchase_id}", supplier
                    ))
                if total_purchase > 0:
                    purchases.append((
                        purchase_id, p_time, supplier, total_purchase, total_purchase,
                        "Réassort de stock", p_time,
                    ))
                else:
                    purchase_id -= 1

        # ventes du jour
        times = sorted(rnd.randint(start_min, end_min) for _ in range(nb_sales))
        for minute in times:
            available = [p for p in products if p["stock"] >= 1]
            if not available:
                break
            weights = [p["weight"] for p in available]
            n_items = rnd.choices([1, 2, 3, 4], weights=[46, 30, 16, 8])[0]
            picked = rnd.choices(available, weights=weights, k=n_items)
            quantities: dict[int, int] = {}
            for p in picked:
                quantities[p["id"]] = quantities.get(p["id"], 0) + rnd.choices(
                    [1, 2, 3], weights=[78, 18, 4]
                )[0]

            sale_id += 1
            sale_time = f"{day.isoformat()} {minute // 60:02d}:{minute % 60:02d}:00"
            subtotal = 0.0
            lines = []
            for p in products:
                qty = quantities.get(p["id"], 0)
                if qty <= 0:
                    continue
                qty = min(qty, int(p["stock"]))
                if qty <= 0:
                    continue
                line_total = round(qty * p["sell"], 2)
                subtotal = round(subtotal + line_total, 2)
                sale_items.append((
                    sale_id, p["id"], p["name"], qty, p["sell"], p["buy"], line_total
                ))
                p["stock"] -= qty
                lines.append((p, qty))
                movements.append((
                    p["id"], sale_time, -qty, "vente", f"Vente #{sale_id}", None
                ))
            if not lines:
                sale_id -= 1
                continue

            discount = 0.0
            if rnd.random() < 0.07 and subtotal > 25:
                discount = float(rnd.choice([1, 2, 3, 5]))
            total = round(max(subtotal - discount, 0), 2)

            client_id = None
            paid = total
            if rnd.random() < 0.055 and total >= 15 and clients:
                client = rnd.choice(clients)
                client_id = client["id"]
                paid = 0.0 if rnd.random() < 0.7 else round(total * rnd.uniform(0.3, 0.7), 2)
                remaining = round(total - paid, 2)
                if remaining > 0:
                    credits.append((
                        client_id, sale_time, remaining, "credit", sale_id,
                        f"Vente à crédit #{sale_id}",
                    ))
            method = "Carte" if rnd.random() < 0.07 and paid >= total else "Espèces"

            sales.append((
                sale_id, sale_time, subtotal, discount, total, paid, method,
                client_id, None, sale_time,
            ))

        # petites dépenses quotidiennes
        if rnd.random() < 0.45:
            amount = float(rnd.randint(15, 60))
            expenses.append((
                f"{day.isoformat()} 17:30:00", "Transport", "Transport / livraison",
                amount, "Espèces", f"{day.isoformat()} 17:30:00",
            ))
        if rnd.random() < 0.35:
            amount = float(rnd.randint(10, 45))
            expenses.append((
                f"{day.isoformat()} 12:15:00", "Emballage", "Sachets et emballages",
                amount, "Espèces", f"{day.isoformat()} 12:15:00",
            ))

        # charges fixes mensuelles
        if day.day == 2:
            fixed = [
                ("Loyer", "Loyer du local", 2000.0),
                ("Internet", "Abonnement fibre", 199.0),
                ("Taxes", "Taxe communale", 200.0),
            ]
            for cat, desc, amount in fixed:
                expenses.append((
                    f"{day.isoformat()} 09:00:00", cat, desc, amount, "Espèces",
                    f"{day.isoformat()} 09:00:00",
                ))
        if day.day == 3:
            expenses.append((
                f"{day.isoformat()} 11:00:00", "Électricité", "Facture Lydec",
                float(rnd.randint(280, 360)), "Espèces", f"{day.isoformat()} 11:00:00",
            ))
        if day.day == 4:
            expenses.append((
                f"{day.isoformat()} 11:20:00", "Eau", "Facture eau Lydec",
                float(rnd.randint(95, 145)), "Espèces", f"{day.isoformat()} 11:20:00",
            ))
        if day.day == 5:
            expenses.append((
                f"{day.isoformat()} 18:00:00", "Salaires", "Salaire employé (Karim, mi-temps)",
                1800.0, "Espèces", f"{day.isoformat()} 18:00:00",
            ))

        day += timedelta(days=1)

    # ---------------------------------------------------------------- remboursements
    credit_rows = list(credits)
    balances: dict[int, float] = {}
    for cid, cdate, amount, _type, _sale, _note in credit_rows:
        balances[cid] = round(balances.get(cid, 0) + amount, 2)

    payments = []
    for cid, cdate, amount, _type, _sale, _note in credit_rows:
        if rnd.random() < 0.55:
            pay = round(amount * rnd.uniform(0.3, 0.95), 2)
            if pay <= 0:
                continue
            pay_date = datetime.fromisoformat(cdate) + timedelta(
                days=rnd.randint(2, 26), hours=rnd.randint(0, 6)
            )
            if pay_date.date() > today:
                continue
            pay_iso = pay_date.isoformat(timespec="seconds")
            payments.append((
                cid, pay_iso, -pay, "paiement", None, "Remboursement partiel / total",
            ))
            balances[cid] = round(balances.get(cid, 0) - pay, 2)

    # ---------------------------------------------------------------- stocks bas
    last_ts = f"{today.isoformat()} 20:45:00"
    for p in products:
        if p["name"] in ("Lait Centrale 1L", "Pain de ménage", "Yaourt Jaouda nature", "Couches Pampers T3"):
            target = rnd.choice([0, 2, 3, 4] if p["name"] != "Couches Pampers T3" else [1, 2])
            diff = target - p["stock"]
            if diff != 0:
                p["stock"] = float(target)
                movements.append((
                    p["id"], last_ts, diff, "ajustement", "Inventaire",
                    "Écart d'inventaire constaté",
                ))

    # ---------------------------------------------------------------- insertion
    conn.executemany(
        "INSERT INTO sales (id, date, subtotal, discount, total, paid, payment_method,"
        " client_id, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        sales,
    )
    conn.executemany(
        "INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price,"
        " unit_cost, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
        sale_items,
    )
    conn.executemany(
        "INSERT INTO purchases (id, date, supplier, total, paid, note, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        purchases,
    )
    conn.executemany(
        "INSERT INTO purchase_items (purchase_id, product_id, product_name, quantity,"
        " unit_cost, total) VALUES (?, ?, ?, ?, ?, ?)",
        purchase_items,
    )
    conn.executemany(
        "INSERT INTO expenses (date, category, description, amount, payment_method, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        expenses,
    )
    conn.executemany(
        "INSERT INTO credit_transactions (client_id, date, amount, type, sale_id, note)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        credit_rows + payments,
    )
    conn.executemany(
        "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        movements,
    )
    # synchronise le stock final
    for p in products:
        conn.execute("UPDATE products SET stock = ? WHERE id = ?", (round(p["stock"], 2), p["id"]))

    demo_settings = {
        "demo_mode": "1",
        "last_seed": now.isoformat(timespec="seconds"),
        "shop_name": "Hanout Chez Hassan",
        "owner_name": "Hassan El Mansouri",
        "phone": "06 61 23 45 67",
        "city": "Casablanca",
        "address": "12, rue des Orangers, Derb Sultan",
    }
    for key, value in demo_settings.items():
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
    return True
