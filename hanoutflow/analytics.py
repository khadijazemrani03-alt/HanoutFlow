"""Calculs et agrégats pour le tableau de bord, les statistiques et Hanout AI."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from hanoutflow.db import get_conn, get_settings
from hanoutflow.formatting import (
    day_end, day_start, delta_pct, fr_day_short, previous_period, to_date,
)
from hanoutflow.repo import credit_summary, low_stock_products, round2


def _one(sql: str, params: tuple | list = ()) -> float:
    with get_conn() as conn:
        row = conn.execute(sql, params).fetchone()
    return round2(row[0] or 0) if row else 0.0


def period_metrics(start: str | None = None, end: str | None = None) -> dict:
    """Indicateurs clés sur une période (bornes incluses)."""
    where = ""
    params: list = []
    if start and end:
        where = " WHERE s.date >= ? AND s.date <= ?"
        params = [start, end]
    sale_where = where
    sales_sql = f"""
        SELECT COUNT(*) AS n, COALESCE(SUM(s.total), 0) AS revenue,
               COALESCE(SUM(s.subtotal), 0) AS subtotal,
               COALESCE(SUM(s.discount), 0) AS discount,
               COALESCE(SUM(s.paid), 0) AS paid
        FROM sales s{sale_where}
    """
    cogs_sql = f"""
        SELECT COALESCE(SUM(si.quantity * si.unit_cost), 0)
        FROM sale_items si JOIN sales s ON s.id = si.sale_id{sale_where}
    """
    items_sql = f"""
        SELECT COALESCE(SUM(si.quantity), 0)
        FROM sale_items si JOIN sales s ON s.id = si.sale_id{sale_where}
    """
    with get_conn() as conn:
        sales = dict(conn.execute(sales_sql, params).fetchone())
        cogs = conn.execute(cogs_sql, params).fetchone()[0] or 0
        items = conn.execute(items_sql, params).fetchone()[0] or 0
        exp_params: list = []
        exp_sql = "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE 1=1"
        if start and end:
            exp_sql += " AND date >= ? AND date <= ?"
            exp_params = [start, end]
        expenses = conn.execute(exp_sql, exp_params).fetchone()[0] or 0
        pur_params: list = []
        pur_sql = "SELECT COALESCE(SUM(total), 0) FROM purchases WHERE 1=1"
        if start and end:
            pur_sql += " AND date >= ? AND date <= ?"
            pur_params = [start, end]
        purchases = conn.execute(pur_sql, pur_params).fetchone()[0] or 0
        cre_params: list = []
        cre_sql = (
            "SELECT COALESCE(SUM(amount), 0) FROM credit_transactions"
            " WHERE type = 'credit'"
        )
        if start and end:
            cre_sql += " AND date >= ? AND date <= ?"
            cre_params = [start, end]
        new_credit = conn.execute(cre_sql, cre_params).fetchone()[0] or 0
        rep_params: list = []
        rep_sql = (
            "SELECT COALESCE(SUM(-amount), 0) FROM credit_transactions"
            " WHERE type = 'paiement'"
        )
        if start and end:
            rep_sql += " AND date >= ? AND date <= ?"
            rep_params = [start, end]
        repaid = conn.execute(rep_sql, rep_params).fetchone()[0] or 0

    revenue = round2(sales["revenue"])
    cogs = round2(cogs)
    expenses = round2(expenses)
    gross_profit = round2(revenue - cogs)
    net_profit = round2(gross_profit - expenses)
    count = int(sales["n"])
    return {
        "revenue": revenue,
        "subtotal": round2(sales["subtotal"]),
        "discount": round2(sales["discount"]),
        "paid": round2(sales["paid"]),
        "sales_count": count,
        "items_sold": round2(items),
        "cogs": cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": round(gross_profit / revenue * 100, 1) if revenue else 0.0,
        "expenses": expenses,
        "purchases": round2(purchases),
        "net_profit": net_profit,
        "net_margin_pct": round(net_profit / revenue * 100, 1) if revenue else 0.0,
        "avg_basket": round2(revenue / count) if count else 0.0,
        "new_credit": round2(new_credit),
        "repaid": round2(repaid),
    }


def today_metrics() -> dict:
    today = date.today()
    current = period_metrics(day_start(today), today.isoformat() + " 23:59:59")
    yesterday = today - timedelta(days=1)
    prev = period_metrics(
        day_start(yesterday), yesterday.isoformat() + " 23:59:59"
    )
    for key in ("revenue", "net_profit", "expenses", "sales_count", "gross_profit"):
        current[f"delta_{key}"] = delta_pct(current[key], prev[key])
    current["previous"] = prev
    return current


def month_metrics(ref: date | None = None) -> dict:
    ref = ref or date.today()
    start = ref.replace(day=1)
    if ref.month == 12:
        nxt = date(ref.year + 1, 1, 1)
    else:
        nxt = date(ref.year, ref.month + 1, 1)
    end = (nxt - timedelta(days=1)).isoformat() + " 23:59:59"
    return period_metrics(start.isoformat() + " 00:00:00", end)


def period_with_previous(days: int) -> dict:
    end = date.today()
    start = end - timedelta(days=days - 1)
    cur_start = day_start(start)
    cur_end = end.isoformat() + " 23:59:59"
    current = period_metrics(cur_start, cur_end)
    prev_start, prev_end = previous_period(days, end)
    previous = period_metrics(prev_start, prev_end)
    current["previous"] = previous
    for key in ("revenue", "net_profit", "expenses", "sales_count", "gross_profit", "avg_basket"):
        current[f"delta_{key}"] = delta_pct(current[key], previous[key])
    return current


def daily_series(days: int = 14) -> list[dict]:
    """Série quotidienne complète (jours sans vente inclus)."""
    today = date.today()
    start = today - timedelta(days=days - 1)
    start_iso = day_start(start)
    end_iso = today.isoformat() + " 23:59:59"
    with get_conn() as conn:
        sales_rows = conn.execute(
            "SELECT substr(date, 1, 10) AS d, SUM(total) AS revenue, COUNT(*) AS n"
            " FROM sales WHERE date >= ? AND date <= ? GROUP BY d",
            (start_iso, end_iso),
        ).fetchall()
        cogs_rows = conn.execute(
            "SELECT substr(s.date, 1, 10) AS d, SUM(si.quantity * si.unit_cost) AS cogs"
            " FROM sale_items si JOIN sales s ON s.id = si.sale_id"
            " WHERE s.date >= ? AND s.date <= ? GROUP BY d",
            (start_iso, end_iso),
        ).fetchall()
        exp_rows = conn.execute(
            "SELECT substr(date, 1, 10) AS d, SUM(amount) AS expenses FROM expenses"
            " WHERE date >= ? AND date <= ? GROUP BY d",
            (start_iso, end_iso),
        ).fetchall()
    sales = {r["d"]: r for r in sales_rows}
    cogs = {r["d"]: r["cogs"] or 0 for r in cogs_rows}
    exps = {r["d"]: r["expenses"] or 0 for r in exp_rows}
    series = []
    for i in range(days):
        d = start + timedelta(days=i)
        key = d.isoformat()
        revenue = round2(sales[key]["revenue"] if key in sales else 0)
        expense = round2(exps.get(key, 0))
        profit = round2(revenue - (cogs.get(key, 0) or 0) - expense)
        series.append({
            "date": key,
            "label": d.strftime("%d/%m"),
            "short": fr_day_short(d),
            "revenue": revenue,
            "expenses": expense,
            "profit": profit,
            "sales_count": int(sales[key]["n"]) if key in sales else 0,
        })
    return series


def monthly_series(months: int = 6) -> list[dict]:
    today = date.today()
    keys: list[str] = []
    for i in range(months - 1, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        keys.append(f"{y:04d}-{m:02d}")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT substr(date, 1, 7) AS m, SUM(total) AS revenue FROM sales"
            " GROUP BY m"
        ).fetchall()
        exp = conn.execute(
            "SELECT substr(date, 1, 7) AS m, SUM(amount) AS expenses FROM expenses"
            " GROUP BY m"
        ).fetchall()
        cogs = conn.execute(
            "SELECT substr(s.date, 1, 7) AS m, SUM(si.quantity * si.unit_cost) AS cogs"
            " FROM sale_items si JOIN sales s ON s.id = si.sale_id GROUP BY m"
        ).fetchall()
    rev = {r["m"]: r["revenue"] or 0 for r in rows}
    ex = {r["m"]: r["expenses"] or 0 for r in exp}
    cg = {r["m"]: r["cogs"] or 0 for r in cogs}
    labels = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    out = []
    for key in keys:
        month_num = int(key.split("-")[1])
        revenue = round2(rev.get(key, 0))
        profit = round2(revenue - cg.get(key, 0) - ex.get(key, 0))
        out.append({
            "month": key,
            "label": labels[month_num - 1],
            "revenue": revenue,
            "profit": profit,
        })
    return out


def top_products(start: str, end: str, limit: int = 8, by: str = "revenue") -> list[dict]:
    order = {"revenue": "revenue DESC", "profit": "profit DESC", "qty": "qty DESC"}.get(
        by, "revenue DESC"
    )
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT si.product_id, si.product_name,
              SUM(si.quantity) AS qty,
              ROUND(SUM(si.total), 2) AS revenue,
              ROUND(SUM(si.total - si.quantity * si.unit_cost), 2) AS profit,
              ROUND(SUM(si.total) * 100.0 / SUM(SUM(si.total)) OVER (), 1) AS share
            FROM sale_items si JOIN sales s ON s.id = si.sale_id
            WHERE s.date >= ? AND s.date <= ?
            GROUP BY si.product_id, si.product_name
            ORDER BY {order} LIMIT ?
            """,
            (start, end, limit),
        ).fetchall()
    result = [dict(r) for r in rows]
    for p in result:
        p["margin_pct"] = round(p["profit"] / p["revenue"] * 100, 1) if p["revenue"] else 0
    return result


def category_breakdown(start: str, end: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT COALESCE(p.category, 'Autre') AS category,
              SUM(si.quantity) AS qty,
              ROUND(SUM(si.total), 2) AS revenue,
              ROUND(SUM(si.total - si.quantity * si.unit_cost), 2) AS profit
            FROM sale_items si
            JOIN sales s ON s.id = si.sale_id
            LEFT JOIN products p ON p.id = si.product_id
            WHERE s.date >= ? AND s.date <= ?
            GROUP BY category ORDER BY revenue DESC
            """,
            (start, end),
        ).fetchall()
    result = [dict(r) for r in rows]
    total = sum(c["revenue"] for c in result) or 1
    for c in result:
        c["share"] = round(c["revenue"] / total * 100, 1)
    return result


def slow_products(days: int = 30, limit: int = 8) -> list[dict]:
    today = date.today()
    start = day_start(today - timedelta(days=days - 1))
    end = today.isoformat() + " 23:59:59"
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.name, p.category, p.stock, p.stock_alert, p.purchase_price,
              p.sale_price, COALESCE(SUM(si.quantity), 0) AS qty_sold,
              MAX(s.date) AS last_sale
            FROM products p
            LEFT JOIN sale_items si ON si.product_id = p.id
            LEFT JOIN sales s ON s.id = si.sale_id AND s.date >= ? AND s.date <= ?
            WHERE p.is_active = 1 AND p.stock > 0
            GROUP BY p.id
            HAVING qty_sold = 0
            ORDER BY p.stock * p.purchase_price DESC
            LIMIT ?
            """,
            (start, end, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def product_stats(start: str, end: str, limit: int = 200) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.name, p.category, p.stock, p.purchase_price, p.sale_price,
              COALESCE(SUM(si.quantity), 0) AS qty_sold,
              ROUND(COALESCE(SUM(si.total), 0), 2) AS revenue,
              ROUND(COALESCE(SUM(si.total - si.quantity * si.unit_cost), 0), 2) AS profit,
              MAX(s.date) AS last_sale
            FROM products p
            LEFT JOIN sale_items si ON si.product_id = p.id
            LEFT JOIN sales s ON s.id = si.sale_id AND s.date >= ? AND s.date <= ?
            WHERE p.is_active = 1
            GROUP BY p.id ORDER BY revenue DESC LIMIT ?
            """,
            (start, end, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def weekday_breakdown(days: int = 30) -> list[dict]:
    today = date.today()
    start = day_start(today - timedelta(days=days - 1))
    end = today.isoformat() + " 23:59:59"
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT strftime('%w', date) AS dow, SUM(total) AS revenue, COUNT(*) AS n"
            " FROM sales WHERE date >= ? AND date <= ? GROUP BY dow",
            (start, end),
        ).fetchall()
    names = ["Dim", "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam"]
    data = {int(r["dow"]): r for r in rows}
    return [
        {
            "label": names[i],
            "revenue": round2(data[i]["revenue"]) if i in data else 0,
            "sales_count": int(data[i]["n"]) if i in data else 0,
        }
        for i in range(7)
    ]


def hour_breakdown(days: int = 30) -> list[dict]:
    today = date.today()
    start = day_start(today - timedelta(days=days - 1))
    end = today.isoformat() + " 23:59:59"
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT substr(date, 12, 2) AS h, SUM(total) AS revenue, COUNT(*) AS n"
            " FROM sales WHERE date >= ? AND date <= ? GROUP BY h ORDER BY h",
            (start, end),
        ).fetchall()
    return [
        {"label": f"{r['h']}h", "revenue": round2(r["revenue"]), "sales_count": int(r["n"])}
        for r in rows
    ]


def payment_breakdown(days: int = 30) -> list[dict]:
    today = date.today()
    start = day_start(today - timedelta(days=days - 1))
    end = today.isoformat() + " 23:59:59"
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT payment_method, COUNT(*) AS n, ROUND(SUM(total), 2) AS revenue"
            " FROM sales WHERE date >= ? AND date <= ? GROUP BY payment_method",
            (start, end),
        ).fetchall()
    return [dict(r) for r in rows]


def expense_breakdown_period(start: str, end: str) -> list[dict]:
    from hanoutflow.repo import expense_breakdown

    return expense_breakdown(start, end)


def stock_stats() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS count, COALESCE(SUM(stock), 0) AS units,"
            " COALESCE(SUM(stock * purchase_price), 0) AS value_cost,"
            " COALESCE(SUM(stock * sale_price), 0) AS value_retail,"
            " SUM(CASE WHEN stock <= 0 THEN 1 ELSE 0 END) AS out_of_stock,"
            " SUM(CASE WHEN stock > 0 AND stock <= stock_alert THEN 1 ELSE 0 END) AS low"
            " FROM products WHERE is_active = 1"
        ).fetchone()
    return {
        "count": int(row["count"]),
        "units": round2(row["units"]),
        "value_cost": round2(row["value_cost"]),
        "value_retail": round2(row["value_retail"]),
        "potential_margin": round2(row["value_retail"] - row["value_cost"]),
        "out_of_stock": int(row["out_of_stock"] or 0),
        "low": int(row["low"] or 0),
    }


def credit_stats() -> dict:
    summary = credit_summary()
    top = [c for c in _clients_with_balance() if c["balance"] > 0][:5]
    summary["top_debtors"] = top
    return summary


def _clients_with_balance() -> list[dict]:
    from hanoutflow.repo import list_clients

    return list_clients(only_debt=False)


def recent_sales(limit: int = 6) -> list[dict]:
    from hanoutflow.repo import list_sales

    return list_sales(limit=limit)


def recent_credit_activity(limit: int = 5) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ct.*, c.name AS client_name FROM credit_transactions ct"
            " JOIN clients c ON c.id = ct.client_id"
            " ORDER BY ct.date DESC, ct.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def health_score(days: int = 30) -> dict:
    """Note de santé du commerce sur 100, avec le détail des composantes."""
    metrics = period_with_previous(days)
    stock = stock_stats()
    credits = credit_stats()
    score = 0.0
    components = []

    margin = metrics["gross_margin_pct"]
    margin_pts = min(25.0, max(0.0, margin / 25 * 25))
    score += margin_pts
    components.append({
        "label": "Marge brute", "value": margin, "unit": "%", "points": round(margin_pts, 1),
        "max": 25, "hint": "Objectif : 20 % ou plus",
    })

    growth = metrics.get("delta_revenue")
    if growth is None:
        growth_pts = 10.0
    else:
        growth_pts = min(20.0, max(0.0, 10 + growth / 3))
    score += growth_pts
    components.append({
        "label": "Évolution des ventes", "value": growth or 0, "unit": "%",
        "points": round(growth_pts, 1), "max": 20, "hint": "Comparaison avec les 30 jours précédents",
    })

    stock_pts = max(0.0, 20.0 - stock["out_of_stock"] * 3 - stock["low"] * 1)
    score += stock_pts
    components.append({
        "label": "Disponibilité du stock", "value": stock["out_of_stock"] + stock["low"],
        "unit": "alertes", "points": round(stock_pts, 1), "max": 20,
        "hint": "Ruptures et stocks faibles",
    })

    credit_ratio = (credits["outstanding"] / metrics["revenue"] * 100) if metrics["revenue"] else 0
    credit_pts = max(0.0, 20.0 - credit_ratio * 1.5)
    score += credit_pts
    components.append({
        "label": "Maîtrise des crédits", "value": credit_ratio, "unit": "% du CA",
        "points": round(credit_pts, 1), "max": 20, "hint": "Créances clients / chiffre d'affaires",
    })

    expense_ratio = (metrics["expenses"] / metrics["revenue"] * 100) if metrics["revenue"] else 0
    expense_pts = max(0.0, 15.0 - max(0.0, expense_ratio - 8) * 0.8)
    score += expense_pts
    components.append({
        "label": "Charges", "value": expense_ratio, "unit": "% du CA",
        "points": round(expense_pts, 1), "max": 15, "hint": "Dépenses / chiffre d'affaires",
    })

    score = round(min(100.0, score), 0)
    if score >= 80:
        label, tone = "Très bonne santé", "good"
    elif score >= 60:
        label, tone = "Bonne santé", "good"
    elif score >= 40:
        label, tone = "À surveiller", "warning"
    else:
        label, tone = "Fragile", "critical"
    return {
        "score": score, "label": label, "tone": tone, "components": components,
        "metrics": metrics, "stock": stock, "credits": credits,
    }


def business_snapshot(days: int = 30) -> dict:
    """Instantané compact pour Hanout AI (et pour les réponses locales)."""
    settings = get_settings()
    end = date.today().isoformat() + " 23:59:59"
    start = (date.today() - timedelta(days=days - 1)).isoformat() + " 00:00:00"
    metrics = period_with_previous(days)
    today = today_metrics()
    month = month_metrics()
    series = daily_series(14)
    stock = stock_stats()
    credits = credit_stats()
    top = top_products(start, end, limit=6)
    slow = slow_products(days, limit=5)
    exp = expense_breakdown_period(start, end)
    low = low_stock_products(limit=8)
    return {
        "commerce": settings.get("shop_name", "Mon commerce"),
        "ville": settings.get("city", ""),
        "date": date.today().isoformat(),
        "periode_jours": days,
        "aujourdhui": {
            k: today[k] for k in (
                "revenue", "sales_count", "gross_profit", "expenses", "net_profit", "avg_basket"
            )
        },
        "mois": {
            k: month[k] for k in ("revenue", "gross_profit", "expenses", "net_profit", "sales_count")
        },
        "periode": {
            k: metrics[k] for k in (
                "revenue", "gross_profit", "gross_margin_pct", "expenses", "net_profit",
                "net_margin_pct", "sales_count", "items_sold", "avg_basket", "new_credit",
                "repaid",
            )
        },
        "periode_precedente": {
            k: metrics["previous"][k] for k in ("revenue", "net_profit", "expenses", "sales_count")
        },
        "evolution": {
            "revenue": metrics.get("delta_revenue"),
            "net_profit": metrics.get("delta_net_profit"),
            "expenses": metrics.get("delta_expenses"),
        },
        "stock": stock,
        "credits": {
            "encours": credits["outstanding"],
            "clients_debiteurs": credits["debtors"],
            "rembourse_periode": credits["repaid"],
            "nouveaux_credits": credits["new_credit"],
            "principaux_debiteurs": [
                {"nom": c["name"], "solde": c["balance"]} for c in credits.get("top_debtors", [])
            ],
        },
        "top_produits": [
            {"nom": p["product_name"], "quantite": p["qty"], "ca": p["revenue"],
             "marge": p["profit"], "part": p["share"]}
            for p in top
        ],
        "produits_lents": [
            {"nom": p["name"], "stock": p["stock"], "valeur": round2(p["stock"] * p["purchase_price"])}
            for p in slow
        ],
        "stock_faible": [
            {"nom": p["name"], "stock": p["stock"], "seuil": p["stock_alert"]} for p in low
        ],
        "depenses": [{"categorie": e["category"], "montant": e["total"]} for e in exp],
        "serie_14_jours": [
            {"jour": s["date"], "ventes": s["revenue"], "benefice": s["profit"]} for s in series
        ],
        "sante": {c["label"]: {"valeur": c["value"], "unite": c["unit"]}
                  for c in health_score(days)["components"]},
    }


def dashboard_data() -> dict:
    today = today_metrics()
    month = month_metrics()
    week = period_with_previous(7)
    series = daily_series(14)
    stock = stock_stats()
    credits = credit_stats()
    low = low_stock_products(limit=6)
    end = date.today().isoformat() + " 23:59:59"
    start7 = (date.today() - timedelta(days=6)).isoformat() + " 00:00:00"
    top = top_products(start7, end, limit=5)
    recent = recent_sales(6)
    from hanoutflow.ai import generate_insights

    insights = generate_insights(business_snapshot(30), limit=1)
    return {
        "today": today,
        "month": month,
        "week": week,
        "series": series,
        "stock": stock,
        "credits": credits,
        "low_stock": low,
        "top_products": top,
        "recent_sales": recent,
        "insight": insights[0] if insights else None,
    }
