"""Tableau de bord : vue d'ensemble du commerce."""

from __future__ import annotations

from datetime import date, datetime

import streamlit as st

from hanoutflow.analytics import dashboard_data
from hanoutflow.components import (
    bar_rows, empty_state, hero, insight_banner, kpi_grid, list_rows, page_header,
    sales_chart, section,
)
from hanoutflow.db import get_settings
from hanoutflow.formatting import format_date_long, format_mad, time_ago
from hanoutflow.state import go


def _greeting() -> str:
    hour = datetime.now().hour
    if hour < 12:
        return "Bonjour"
    if hour < 18:
        return "Bon après-midi"
    return "Bonsoir"


def render() -> None:
    settings = get_settings()
    data = dashboard_data()
    today = data["today"]
    month = data["month"]
    week = data["week"]
    stock = data["stock"]
    credits = data["credits"]
    low = data["low_stock"]

    owner = (settings.get("owner_name") or "cher commerçant").split()[0]
    alert_count = stock["low"] + stock["out_of_stock"]
    chips = [
        f"🏪 {settings.get('shop_name', 'Mon commerce')}",
        f"🧾 {today['sales_count']} vente(s) aujourd'hui",
        f"📦 {stock['count']} produits en stock",
    ]
    if credits["outstanding"] > 0:
        chips.append(f"💳 {format_mad(credits['outstanding'], 0)} en crédit")
    hero(
        eyebrow=format_date_long(date.today()),
        title=f"Salam, {owner} 👋",
        subtitle="Voici l'essentiel de votre commerce aujourd'hui.",
        chips=chips,
    )

    kpi_grid([
        {
            "label": "Ventes du jour", "value": format_mad(today["revenue"], 0),
            "icon": "sales", "tone": "green",
            "delta": today.get("delta_revenue"), "hint": "vs hier",
        },
        {
            "label": "Bénéfice estimé", "value": format_mad(today["gross_profit"], 0),
            "icon": "wallet", "tone": "gold",
            "delta": today.get("delta_gross_profit"), "hint": "marge brute · vs hier",
        },
        {
            "label": "Dépenses du jour", "value": format_mad(today["expenses"], 0),
            "icon": "receipt", "tone": "red",
            "delta": today.get("delta_expenses"), "hint": "vs hier", "invert": True,
        },
        {
            "label": "Crédits en attente", "value": format_mad(credits["outstanding"], 0),
            "icon": "credit", "tone": "blue",
            "hint": f"{credits['debtors']} client(s) débiteur(s)" if credits["debtors"]
            else "Aucun crédit en cours",
        },
    ])

    with st.container(key="quick_actions"):
        quick = st.columns(4)
        with quick[0]:
            if st.button("Nouvelle vente", icon=":material/add_shopping_cart:", type="primary",
                         use_container_width=True):
                go("ventes")
        with quick[1]:
            if st.button("Ajouter un produit", icon=":material/inventory_2:",
                         use_container_width=True):
                go("stock", open_new_product=True)
        with quick[2]:
            if st.button("Nouveau client", icon=":material/person_add:",
                         use_container_width=True):
                go("credits", open_new_client=True)
        with quick[3]:
            if st.button("Saisir une dépense", icon=":material/receipt_long:",
                         use_container_width=True):
                go("achats", tab="Dépenses")

    st.write("")

    left, right = st.columns([2.05, 1], gap="medium")
    with left:
        with st.container(border=True):
            section(
                "Évolution des ventes",
                f"14 derniers jours · {format_mad(month['revenue'], 0)} de CA ce mois-ci",
            )
            sales_chart(data["series"], height=296)
    with right:
        with st.container(border=True):
            section("Alertes de stock", f"{alert_count} produit(s) à surveiller")
            if low:
                rows = []
                for product in low[:5]:
                    status = "rupture" if product["stock"] <= 0 else "faible"
                    tone = "red" if product["stock"] <= 0 else "gold"
                    value = (
                        f'<span class="hf-badge {tone}">'
                        f"{'Rupture' if status == 'rupture' else format_mad(product['stock'], 0) + ' en stock'}"
                        f"</span>"
                    )
                    rows.append({
                        "title": product["name"],
                        "subtitle": f"Seuil d'alerte : {product['stock_alert']:g}",
                        "value": value,
                        "subvalue": product["category"],
                        "avatar": "⚠️" if status == "rupture" else "📦",
                        "tone": "red" if status == "rupture" else "gold",
                    })
                list_rows(rows)
            else:
                empty_state("✅", "Stock sous contrôle", "Aucun produit sous le seuil d'alerte.")
            st.write("")
            if st.button("Gérer le stock", icon=":material/arrow_forward:",
                         use_container_width=True):
                go("stock")

    st.write("")
    left2, right2 = st.columns([1.35, 1], gap="medium")
    with left2:
        with st.container(border=True):
            section(
                "Meilleures ventes",
                "7 derniers jours",
                right=f'<a href="#" onclick="return false">{len(data["top_products"])} produits</a>',
            )
            if data["top_products"]:
                bar_rows(
                    data["top_products"], value_key="revenue", label_key="product_name",
                    gold=False,
                )
                st.caption(
                    f"Panier moyen cette semaine : {format_mad(week['avg_basket'])} · "
                    f"{week['sales_count']} ventes"
                )
            else:
                empty_state("🛍️", "Pas encore de ventes", "Commencez une vente depuis la caisse.")
    with right2:
        with st.container(border=True):
            section("Dernières ventes", "Activité récente")
            if data["recent_sales"]:
                rows = []
                for sale in data["recent_sales"]:
                    remaining = sale["total"] - sale["paid"]
                    subtitle = (
                        f"{time_ago(sale['date'])} · {sale['items_count']} article(s)"
                    )
                    if sale.get("client_name"):
                        subtitle += f" · {sale['client_name']}"
                    rows.append({
                        "title": f"Vente #{sale['id']}",
                        "subtitle": subtitle,
                        "value": format_mad(sale["total"], 0),
                        "subvalue": (
                            f"{format_mad(remaining, 0)} à crédit" if remaining > 0.009
                            else sale["payment_method"]
                        ),
                        "avatar": "🧾",
                        "tone": "gold" if remaining > 0.009 else "",
                    })
                list_rows(rows)
            else:
                empty_state("🧾", "Aucune vente", "Enregistrez votre première vente.")

    st.write("")
    insight = data.get("insight")
    if insight:
        insight_banner(insight, "Ouvrir Hanout AI pour en savoir plus →")
        if st.button("Discuter avec Hanout AI", icon=":material/auto_awesome:", type="primary"):
            go("assistant")
    else:
        with st.container(border=True):
            section("Hanout AI", "Votre assistant de gestion")
            st.caption("Posez vos questions sur les ventes, le stock, les crédits ou les bénéfices.")
            if st.button("Ouvrir Hanout AI", icon=":material/auto_awesome:"):
                go("assistant")
