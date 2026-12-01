"""Accès aux données : produits, ventes, achats, dépenses, clients et crédits."""

from __future__ import annotations

from datetime import date, datetime
from typing import Iterable

from hanoutflow.db import get_conn


class HanoutError(Exception):
    """Erreur métier présentable à l'utilisateur."""


def round2(value: float) -> float:
    return round(float(value) + 1e-9, 2)


def _now_iso() -> str:
    """Horodatage stocké au format « YYYY-MM-DD HH:MM:SS » (comparable en SQL)."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _timestamp(value: date | datetime | str | None = None, default_hour: int = 12) -> str:
    if value is None:
        return _now_iso()
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return f"{value.isoformat()} {default_hour:02d}:00:00"
    text = str(value).strip().replace("T", " ")
    if len(text) == 10:
        return f"{text} {default_hour:02d}:00:00"
    return text


# --------------------------------------------------------------------------- produits
def list_products(
    search: str | None = None,
    category: str | None = None,
    stock_filter: str | None = None,
    include_archived: bool = False,
) -> list[dict]:
    sql = "SELECT * FROM products WHERE 1=1"
    params: list = []
    if not include_archived:
        sql += " AND is_active = 1"
    if search:
        sql += " AND (LOWER(name) LIKE ? OR barcode LIKE ?)"
        like = f"%{search.lower()}%"
        params += [like, f"%{search}%"]
    if category and category != "Toutes":
        sql += " AND category = ?"
        params.append(category)
    if stock_filter == "low":
        sql += " AND stock > 0 AND stock <= stock_alert"
    elif stock_filter == "out":
        sql += " AND stock <= 0"
    elif stock_filter == "ok":
        sql += " AND stock > stock_alert"
    sql += " ORDER BY name COLLATE NOCASE"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["margin"] = round2(d["sale_price"] - d["purchase_price"])
        d["margin_pct"] = (
            round(d["margin"] / d["purchase_price"] * 100, 1) if d["purchase_price"] else 0
        )
        d["stock_value"] = round2(d["stock"] * d["purchase_price"])
        d["status"] = (
            "out" if d["stock"] <= 0 else "low" if d["stock"] <= d["stock_alert"] else "ok"
        )
        result.append(d)
    return result


def get_product(product_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def product_categories() -> list[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM products WHERE is_active = 1 ORDER BY category"
        ).fetchall()
    return [r["category"] for r in rows]


def create_product(
    name: str,
    category: str = "Épicerie",
    unit: str = "pièce",
    purchase_price: float = 0,
    sale_price: float = 0,
    stock: float = 0,
    stock_alert: float = 5,
    barcode: str | None = None,
) -> int:
    name = (name or "").strip()
    if not name:
        raise HanoutError("Le nom du produit est obligatoire.")
    if sale_price < 0 or purchase_price < 0:
        raise HanoutError("Les prix ne peuvent pas être négatifs.")
    if stock < 0:
        raise HanoutError("La quantité en stock ne peut pas être négative.")
    now = _now_iso()
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT id FROM products WHERE LOWER(name) = ? AND is_active = 1", (name.lower(),)
        ).fetchone()
        if exists:
            raise HanoutError(f"Le produit « {name} » existe déjà.")
        cur = conn.execute(
            "INSERT INTO products (name, category, barcode, unit, purchase_price, sale_price,"
            " stock, stock_alert, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)",
            (name, category, (barcode or "").strip() or None, unit, round2(purchase_price),
             round2(sale_price), float(stock), float(stock_alert), now),
        )
        pid = cur.lastrowid
        conn.execute(
            "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
            " VALUES (?, ?, ?, 'inventaire', 'Création du produit', 'Stock initial')",
            (pid, now, float(stock)),
        )
    return pid


def update_product(
    product_id: int,
    name: str,
    category: str,
    unit: str,
    purchase_price: float,
    sale_price: float,
    stock: float,
    stock_alert: float,
    barcode: str | None = None,
) -> None:
    name = (name or "").strip()
    if not name:
        raise HanoutError("Le nom du produit est obligatoire.")
    current = get_product(product_id)
    if not current:
        raise HanoutError("Produit introuvable.")
    with get_conn() as conn:
        duplicate = conn.execute(
            "SELECT id FROM products WHERE LOWER(name) = ? AND id != ? AND is_active = 1",
            (name.lower(), product_id),
        ).fetchone()
        if duplicate:
            raise HanoutError(f"Un autre produit s'appelle déjà « {name} ».")
        conn.execute(
            "UPDATE products SET name = ?, category = ?, unit = ?, purchase_price = ?,"
            " sale_price = ?, stock = ?, stock_alert = ?, barcode = ? WHERE id = ?",
            (name, category, unit, round2(purchase_price), round2(sale_price), float(stock),
             float(stock_alert), (barcode or "").strip() or None, product_id),
        )
        diff = round2(float(stock) - float(current["stock"]))
        if abs(diff) > 0.001:
            conn.execute(
                "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
                " VALUES (?, ?, ?, 'ajustement', 'Modification fiche produit', ?)",
                (product_id, _now_iso(), diff,
                 "Ajustement manuel du stock"),
            )


def adjust_stock(product_id: int, new_stock: float, reason: str = "Inventaire") -> None:
    if new_stock < 0:
        raise HanoutError("Le stock ne peut pas être négatif.")
    product = get_product(product_id)
    if not product:
        raise HanoutError("Produit introuvable.")
    diff = round2(float(new_stock) - float(product["stock"]))
    if abs(diff) < 0.001:
        return
    with get_conn() as conn:
        conn.execute("UPDATE products SET stock = ? WHERE id = ?", (float(new_stock), product_id))
        conn.execute(
            "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
            " VALUES (?, ?, ?, 'ajustement', 'Ajustement manuel', ?)",
            (product_id, _now_iso(), diff, reason),
        )


def delete_product(product_id: int) -> str:
    """Supprime un produit sans historique, sinon l'archive. Retourne 'deleted' ou 'archived'."""
    with get_conn() as conn:
        used = conn.execute(
            "SELECT (SELECT COUNT(*) FROM sale_items WHERE product_id = ?) +"
            " (SELECT COUNT(*) FROM purchase_items WHERE product_id = ?) AS n",
            (product_id, product_id),
        ).fetchone()["n"]
        if used:
            conn.execute("UPDATE products SET is_active = 0 WHERE id = ?", (product_id,))
            return "archived"
        conn.execute("DELETE FROM stock_movements WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return "deleted"


def restore_product(product_id: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE products SET is_active = 1 WHERE id = ?", (product_id,))


def stock_movements(product_id: int | None = None, limit: int = 300) -> list[dict]:
    sql = (
        "SELECT m.*, p.name AS product_name, p.unit FROM stock_movements m"
        " JOIN products p ON p.id = m.product_id"
    )
    params: list = []
    if product_id:
        sql += " WHERE m.product_id = ?"
        params.append(product_id)
    sql += " ORDER BY m.date DESC, m.id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def low_stock_products(limit: int | None = None) -> list[dict]:
    sql = (
        "SELECT * FROM products WHERE is_active = 1 AND stock <= stock_alert"
        " ORDER BY (stock <= 0) DESC, stock ASC"
    )
    if limit:
        sql += f" LIMIT {int(limit)}"
    with get_conn() as conn:
        rows = conn.execute(sql).fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------- ventes
def create_sale(
    items: Iterable[dict],
    payment_method: str = "Espèces",
    discount: float = 0,
    paid: float | None = None,
    client_id: int | None = None,
    note: str | None = None,
    when: date | datetime | str | None = None,
) -> dict:
    """Enregistre une vente, décrémente le stock et crée le crédit éventuel."""
    merged: dict[int, dict] = {}
    for item in items:
        pid = int(item["product_id"])
        qty = float(item["quantity"])
        if qty <= 0:
            continue
        if pid in merged:
            merged[pid]["quantity"] += qty
        else:
            merged[pid] = {
                "product_id": pid,
                "quantity": qty,
                "unit_price": float(item.get("unit_price") or 0),
            }
    if not merged:
        raise HanoutError("Ajoutez au moins un produit à la vente.")

    discount = max(0.0, round2(discount or 0))
    ts = _timestamp(when)
    now = _now_iso()

    with get_conn() as conn:
        lines = []
        subtotal = 0.0
        for item in merged.values():
            row = conn.execute(
                "SELECT * FROM products WHERE id = ? AND is_active = 1", (item["product_id"],)
            ).fetchone()
            if not row:
                raise HanoutError("Un produit de la vente n'existe plus.")
            if row["stock"] < item["quantity"]:
                raise HanoutError(
                    f"Stock insuffisant pour « {row['name']} » : "
                    f"{row['stock']:g} disponible(s), {item['quantity']:g} demandé(s)."
                )
            price = round2(item["unit_price"] or row["sale_price"])
            if price <= 0:
                raise HanoutError(f"Le prix de vente de « {row['name']} » doit être supérieur à 0.")
            line_total = round2(price * item["quantity"])
            subtotal = round2(subtotal + line_total)
            lines.append((row, item["quantity"], price, line_total))
        if discount > subtotal:
            raise HanoutError("La remise ne peut pas dépasser le sous-total.")
        total = round2(subtotal - discount)
        if total <= 0:
            raise HanoutError("Le total de la vente doit être supérieur à 0.")
        received = total if paid is None else round2(paid)
        change = round2(max(0.0, received - total))
        paid = max(0.0, min(received, total))
        remaining = round2(total - paid)
        if remaining > 0:
            if not client_id:
                raise HanoutError(
                    "Pour une vente à crédit, choisissez le client qui doit payer le reste."
                )
            client = conn.execute("SELECT id FROM clients WHERE id = ?", (client_id,)).fetchone()
            if not client:
                raise HanoutError("Client introuvable.")
        if remaining <= 0:
            client_id = client_id or None

        cur = conn.execute(
            "INSERT INTO sales (date, subtotal, discount, total, paid, payment_method,"
            " client_id, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (ts, subtotal, discount, total, paid, payment_method, client_id, note, now),
        )
        sale_id = cur.lastrowid
        for row, qty, price, line_total in lines:
            conn.execute(
                "INSERT INTO sale_items (sale_id, product_id, product_name, quantity,"
                " unit_price, unit_cost, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (sale_id, row["id"], row["name"], qty, price, row["purchase_price"], line_total),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?", (qty, row["id"])
            )
            conn.execute(
                "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
                " VALUES (?, ?, ?, 'vente', ?, NULL)",
                (row["id"], ts, -qty, f"Vente #{sale_id}"),
            )
        if remaining > 0:
            conn.execute(
                "INSERT INTO credit_transactions (client_id, date, amount, type, sale_id, note)"
                " VALUES (?, ?, ?, 'credit', ?, ?)",
                (client_id, ts, remaining, sale_id, f"Vente à crédit #{sale_id}"),
            )

    return {
        "id": sale_id,
        "subtotal": subtotal,
        "discount": discount,
        "total": total,
        "paid": paid,
        "change": change,
        "remaining": remaining,
        "client_id": client_id,
        "date": ts,
        "payment_method": payment_method,
    }


def list_sales(
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
    payment: str | None = None,
    limit: int = 500,
) -> list[dict]:
    sql = """
        SELECT s.*, c.name AS client_name,
          (SELECT COUNT(*) FROM sale_items si WHERE si.sale_id = s.id) AS items_count,
          (SELECT GROUP_CONCAT(si.product_name, ', ') FROM sale_items si WHERE si.sale_id = s.id)
            AS products
        FROM sales s LEFT JOIN clients c ON c.id = s.client_id
        WHERE 1=1
    """
    params: list = []
    if start:
        sql += " AND s.date >= ?"
        params.append(start)
    if end:
        sql += " AND s.date <= ?"
        params.append(end)
    if payment and payment != "Tous":
        sql += " AND s.payment_method = ?"
        params.append(payment)
    if search:
        like = f"%{search.lower()}%"
        sql += (
            " AND (LOWER(COALESCE(c.name,'')) LIKE ? OR CAST(s.id AS TEXT) LIKE ?"
            " OR EXISTS (SELECT 1 FROM sale_items si WHERE si.sale_id = s.id"
            " AND LOWER(si.product_name) LIKE ?))"
        )
        params += [like, f"%{search}%", like]
    sql += " ORDER BY s.date DESC, s.id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_sale(sale_id: int) -> dict | None:
    with get_conn() as conn:
        sale = conn.execute(
            "SELECT s.*, c.name AS client_name, c.phone AS client_phone FROM sales s"
            " LEFT JOIN clients c ON c.id = s.client_id WHERE s.id = ?",
            (sale_id,),
        ).fetchone()
        if not sale:
            return None
        items = conn.execute(
            "SELECT * FROM sale_items WHERE sale_id = ? ORDER BY id", (sale_id,)
        ).fetchall()
    result = dict(sale)
    result["items"] = [dict(i) for i in items]
    return result


def delete_sale(sale_id: int) -> None:
    """Annule une vente : remet le stock et supprime le crédit associé."""
    with get_conn() as conn:
        sale = conn.execute("SELECT * FROM sales WHERE id = ?", (sale_id,)).fetchone()
        if not sale:
            raise HanoutError("Vente introuvable.")
        credit = conn.execute(
            "SELECT * FROM credit_transactions WHERE sale_id = ? AND type = 'credit'",
            (sale_id,),
        ).fetchone()
        if credit:
            paid_after = conn.execute(
                "SELECT COUNT(*) AS n FROM credit_transactions WHERE client_id = ?"
                " AND type = 'paiement' AND date >= ?",
                (credit["client_id"], sale["date"]),
            ).fetchone()["n"]
            if paid_after:
                raise HanoutError(
                    "Ce client a déjà effectué un remboursement lié à cette période. "
                    "Annulez d'abord le remboursement depuis la page Crédits."
                )
        items = conn.execute(
            "SELECT * FROM sale_items WHERE sale_id = ?", (sale_id,)
        ).fetchall()
        now = _now_iso()
        for item in items:
            if item["product_id"]:
                conn.execute(
                    "UPDATE products SET stock = stock + ? WHERE id = ?",
                    (item["quantity"], item["product_id"]),
                )
                conn.execute(
                    "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
                    " VALUES (?, ?, ?, 'annulation', ?, 'Vente annulée')",
                    (item["product_id"], now, item["quantity"], f"Annulation vente #{sale_id}"),
                )
        conn.execute("DELETE FROM credit_transactions WHERE sale_id = ?", (sale_id,))
        conn.execute("DELETE FROM sales WHERE id = ?", (sale_id,))


# --------------------------------------------------------------------------- achats
def create_purchase(
    lines: Iterable[dict],
    supplier: str = "",
    paid: float | None = None,
    note: str | None = None,
    when: date | datetime | str | None = None,
) -> dict:
    merged: dict[int, dict] = {}
    for line in lines:
        pid = int(line["product_id"])
        qty = float(line["quantity"])
        if qty <= 0:
            continue
        merged[pid] = {
            "product_id": pid,
            "quantity": qty,
            "unit_cost": float(line["unit_cost"]),
        }
    if not merged:
        raise HanoutError("Ajoutez au moins un produit à l'achat.")
    ts = _timestamp(when)
    now = _now_iso()
    with get_conn() as conn:
        total = 0.0
        resolved = []
        for line in merged.values():
            row = conn.execute("SELECT * FROM products WHERE id = ?", (line["product_id"],)).fetchone()
            if not row:
                raise HanoutError("Un produit de l'achat n'existe plus.")
            cost = round2(line["unit_cost"])
            if cost < 0:
                raise HanoutError("Le prix d'achat ne peut pas être négatif.")
            line_total = round2(cost * line["quantity"])
            total = round2(total + line_total)
            resolved.append((row, line["quantity"], cost, line_total))
        total = round2(total)
        if total <= 0:
            raise HanoutError("Le montant de l'achat doit être supérieur à 0.")
        paid = total if paid is None else max(0.0, min(round2(paid), total))
        cur = conn.execute(
            "INSERT INTO purchases (date, supplier, total, paid, note, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (ts, (supplier or "").strip(), total, paid, note, now),
        )
        purchase_id = cur.lastrowid
        for row, qty, cost, line_total in resolved:
            conn.execute(
                "INSERT INTO purchase_items (purchase_id, product_id, product_name, quantity,"
                " unit_cost, total) VALUES (?, ?, ?, ?, ?, ?)",
                (purchase_id, row["id"], row["name"], qty, cost, line_total),
            )
            conn.execute(
                "UPDATE products SET stock = stock + ?, purchase_price = ? WHERE id = ?",
                (qty, cost or row["purchase_price"], row["id"]),
            )
            conn.execute(
                "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
                " VALUES (?, ?, ?, 'achat', ?, ?)",
                (row["id"], ts, qty, f"Achat #{purchase_id}", supplier or "Approvisionnement"),
            )
    return {"id": purchase_id, "total": total, "paid": paid, "date": ts}


def list_purchases(
    start: str | None = None, end: str | None = None, search: str | None = None, limit: int = 300
) -> list[dict]:
    sql = """
        SELECT p.*,
          (SELECT COUNT(*) FROM purchase_items pi WHERE pi.purchase_id = p.id) AS items_count,
          (SELECT GROUP_CONCAT(pi.product_name, ', ') FROM purchase_items pi
            WHERE pi.purchase_id = p.id) AS products
        FROM purchases p WHERE 1=1
    """
    params: list = []
    if start:
        sql += " AND p.date >= ?"
        params.append(start)
    if end:
        sql += " AND p.date <= ?"
        params.append(end)
    if search:
        like = f"%{search.lower()}%"
        sql += " AND (LOWER(COALESCE(p.supplier,'')) LIKE ? OR CAST(p.id AS TEXT) LIKE ?)"
        params += [like, f"%{search}%"]
    sql += " ORDER BY p.date DESC, p.id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_purchase(purchase_id: int) -> dict | None:
    with get_conn() as conn:
        purchase = conn.execute("SELECT * FROM purchases WHERE id = ?", (purchase_id,)).fetchone()
        if not purchase:
            return None
        items = conn.execute(
            "SELECT * FROM purchase_items WHERE purchase_id = ? ORDER BY id", (purchase_id,)
        ).fetchall()
    result = dict(purchase)
    result["items"] = [dict(i) for i in items]
    return result


def delete_purchase(purchase_id: int) -> None:
    with get_conn() as conn:
        purchase = conn.execute("SELECT * FROM purchases WHERE id = ?", (purchase_id,)).fetchone()
        if not purchase:
            raise HanoutError("Achat introuvable.")
        items = conn.execute(
            "SELECT * FROM purchase_items WHERE purchase_id = ?", (purchase_id,)
        ).fetchall()
        now = _now_iso()
        for item in items:
            if item["product_id"]:
                conn.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (item["quantity"], item["product_id"]),
                )
                conn.execute(
                    "INSERT INTO stock_movements (product_id, date, quantity, type, reference, note)"
                    " VALUES (?, ?, ?, 'annulation', ?, 'Achat annulé')",
                    (item["product_id"], now, -item["quantity"], f"Annulation achat #{purchase_id}"),
                )
        conn.execute("DELETE FROM purchases WHERE id = ?", (purchase_id,))


# --------------------------------------------------------------------------- dépenses
def add_expense(
    category: str,
    amount: float,
    description: str = "",
    payment_method: str = "Espèces",
    when: date | datetime | str | None = None,
) -> int:
    if amount <= 0:
        raise HanoutError("Le montant de la dépense doit être supérieur à 0.")
    ts = _timestamp(when)
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (date, category, description, amount, payment_method, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (ts, category, description.strip(), round2(amount), payment_method,
             _now_iso()),
        )
        return cur.lastrowid


def list_expenses(
    start: str | None = None,
    end: str | None = None,
    category: str | None = None,
    limit: int = 500,
) -> list[dict]:
    sql = "SELECT * FROM expenses WHERE 1=1"
    params: list = []
    if start:
        sql += " AND date >= ?"
        params.append(start)
    if end:
        sql += " AND date <= ?"
        params.append(end)
    if category and category != "Toutes":
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def delete_expense(expense_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))


def expense_breakdown(start: str | None = None, end: str | None = None) -> list[dict]:
    sql = (
        "SELECT category, ROUND(SUM(amount), 2) AS total, COUNT(*) AS count FROM expenses"
        " WHERE 1=1"
    )
    params: list = []
    if start:
        sql += " AND date >= ?"
        params.append(start)
    if end:
        sql += " AND date <= ?"
        params.append(end)
    sql += " GROUP BY category ORDER BY total DESC"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------- clients & crédits
def list_clients(search: str | None = None, only_debt: bool = False) -> list[dict]:
    sql = """
        SELECT c.*,
          COALESCE((SELECT SUM(amount) FROM credit_transactions ct WHERE ct.client_id = c.id), 0)
            AS balance,
          (SELECT MAX(date) FROM credit_transactions ct WHERE ct.client_id = c.id) AS last_tx,
          (SELECT COUNT(*) FROM credit_transactions ct WHERE ct.client_id = c.id
            AND ct.type = 'paiement') AS payments_count
        FROM clients c WHERE 1=1
    """
    params: list = []
    if search:
        sql += " AND (LOWER(c.name) LIKE ? OR c.phone LIKE ?)"
        like = f"%{search.lower()}%"
        params += [like, f"%{search}%"]
    sql += " ORDER BY balance DESC, c.name COLLATE NOCASE"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    result = [dict(r) for r in rows]
    for client in result:
        client["balance"] = round2(client["balance"])
    if only_debt:
        result = [c for c in result if c["balance"] > 0]
    return result


def get_client(client_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT c.*, COALESCE((SELECT SUM(amount) FROM credit_transactions ct"
            " WHERE ct.client_id = c.id), 0) AS balance FROM clients c WHERE c.id = ?",
            (client_id,),
        ).fetchone()
    return dict(row) if row else None


def create_client(name: str, phone: str = "", note: str = "") -> int:
    name = (name or "").strip()
    if not name:
        raise HanoutError("Le nom du client est obligatoire.")
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO clients (name, phone, note, created_at) VALUES (?, ?, ?, ?)",
            (name, phone.strip(), note.strip(),
             _now_iso()),
        )
        return cur.lastrowid


def update_client(client_id: int, name: str, phone: str = "", note: str = "") -> None:
    name = (name or "").strip()
    if not name:
        raise HanoutError("Le nom du client est obligatoire.")
    with get_conn() as conn:
        conn.execute(
            "UPDATE clients SET name = ?, phone = ?, note = ? WHERE id = ?",
            (name, phone.strip(), note.strip(), client_id),
        )


def delete_client(client_id: int) -> None:
    with get_conn() as conn:
        balance = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS b FROM credit_transactions WHERE client_id = ?",
            (client_id,),
        ).fetchone()["b"]
        if abs(balance) > 0.009:
            raise HanoutError("Impossible de supprimer un client qui a un solde non soldé.")
        used = conn.execute(
            "SELECT COUNT(*) AS n FROM sales WHERE client_id = ?", (client_id,)
        ).fetchone()["n"]
        if used:
            raise HanoutError(
                "Ce client a des ventes enregistrées. Son historique est conservé."
            )
        conn.execute("DELETE FROM credit_transactions WHERE client_id = ?", (client_id,))
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))


def client_transactions(client_id: int, limit: int = 200) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ct.*, s.total AS sale_total FROM credit_transactions ct"
            " LEFT JOIN sales s ON s.id = ct.sale_id"
            " WHERE ct.client_id = ? ORDER BY ct.date DESC, ct.id DESC LIMIT ?",
            (client_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def add_client_payment(
    client_id: int,
    amount: float,
    note: str = "",
    when: date | datetime | str | None = None,
) -> dict:
    client = get_client(client_id)
    if not client:
        raise HanoutError("Client introuvable.")
    amount = round2(amount)
    if amount <= 0:
        raise HanoutError("Le montant du remboursement doit être supérieur à 0.")
    balance = round2(client["balance"])
    if balance <= 0:
        raise HanoutError("Ce client n'a aucune dette à rembourser.")
    if amount > balance + 0.009:
        raise HanoutError(
            f"Le remboursement ({amount:.2f} DH) dépasse la dette ({balance:.2f} DH)."
        )
    ts = _timestamp(when)
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO credit_transactions (client_id, date, amount, type, sale_id, note)"
            " VALUES (?, ?, ?, 'paiement', NULL, ?)",
            (client_id, ts, -amount, note.strip() or "Remboursement"),
        )
        tx_id = cur.lastrowid
    return {
        "id": tx_id,
        "amount": amount,
        "remaining": round2(balance - amount),
        "date": ts,
        "client_name": client["name"],
    }


def delete_credit_transaction(tx_id: int) -> None:
    """Supprime une écriture de crédit (correction d'erreur)."""
    with get_conn() as conn:
        tx = conn.execute(
            "SELECT * FROM credit_transactions WHERE id = ?", (tx_id,)
        ).fetchone()
        if not tx:
            raise HanoutError("Écriture introuvable.")
        if tx["type"] == "credit" and tx["sale_id"]:
            in_sale = conn.execute(
                "SELECT COUNT(*) AS n FROM sales WHERE id = ?", (tx["sale_id"],)
            ).fetchone()["n"]
            if in_sale:
                raise HanoutError(
                    "Cette dette provient d'une vente. Annulez la vente depuis l'historique "
                    "des ventes pour la corriger."
                )
        conn.execute("DELETE FROM credit_transactions WHERE id = ?", (tx_id,))


def credit_summary(start: str | None = None, end: str | None = None) -> dict:
    with get_conn() as conn:
        outstanding = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS v FROM credit_transactions"
        ).fetchone()["v"]
        debtors = conn.execute(
            "SELECT COUNT(*) AS n FROM (SELECT client_id FROM credit_transactions"
            " GROUP BY client_id HAVING SUM(amount) > 0.009)"
        ).fetchone()["n"]
        sql = "SELECT COALESCE(SUM(-amount), 0) AS v FROM credit_transactions WHERE type = 'paiement'"
        params: list = []
        if start:
            sql += " AND date >= ?"
            params.append(start)
        if end:
            sql += " AND date <= ?"
            params.append(end)
        repaid = conn.execute(sql, params).fetchone()["v"]
        new_sql = "SELECT COALESCE(SUM(amount), 0) AS v FROM credit_transactions WHERE type = 'credit'"
        params = []
        if start:
            new_sql += " AND date >= ?"
            params.append(start)
        if end:
            new_sql += " AND date <= ?"
            params.append(end)
        new_credit = conn.execute(new_sql, params).fetchone()["v"]
    return {
        "outstanding": round2(outstanding),
        "debtors": debtors,
        "repaid": round2(repaid),
        "new_credit": round2(new_credit),
    }
