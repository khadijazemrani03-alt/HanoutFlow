"""Page Statistiques : performances, produits et rentabilité."""

from __future__ import annotations

import html
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from hanoutflow.ai import generate_insights
from hanoutflow.analytics import (
    business_snapshot, category_breakdown, daily_series, hour_breakdown, month_metrics,
    monthly_series, payment_breakdown, period_metrics, product_stats, slow_products,
    stock_stats, top_products, weekday_breakdown,
)
from hanoutflow.components import (
    donut_chart, empty_state, kpi_grid, monthly_chart, page_header, section, simple_bar,
    sales_chart, top_products_chart,
)
from hanoutflow.db import get_conn
from hanoutflow.formatting import (
    delta_pct, format_date_fr, format_mad, format_number, format_pct,
)
from hanoutflow.repo import expense_breakdown
from hanoutflow.state import go

PRESETS = {"7 jours": 7, "30 jours": 30, "90 jours": 90}


def _first_sale_date() -> date | None:
    with get_conn() as conn:
        row = conn.execute("SELECT MIN(date) AS d FROM sales").fetchone()
    if not row or not row["d"]:
        return None
    try:
        return date.fromisoformat(row["d"][:10])
    except ValueError:
        return None


def render() -> None:
    page_header(
        "Statistiques",
        "Comprenez ce qui fait gagner de l'argent à votre commerce.",
        overline="Analyse & performance",
        right=f"Mise à jour<br><b style='color:#14231F;font-size:.95rem'>"
              f"{format_date_fr(date.today())}</b>",
    )

    preset = st.segmented_control(
        "Période analysée", ["7 jours", "30 jours", "90 jours", "Ce mois", "Tout"],
        default="30 jours", key="stats_period",
    ) or "30 jours"

    today = date.today()
    days = PRESETS.get(preset)
    if preset == "Ce mois":
        start_date = today.replace(day=1)
        elapsed = (today - start_date).days + 1
        start = start_date.isoformat() + " 00:00:00"
        end = today.isoformat() + " 23:59:59"
        days = elapsed
        prev_start = (start_date - timedelta(days=1)).replace(day=1)
        prev_end = start_date - timedelta(days=1)
        previous = period_metrics(
            prev_start.isoformat() + " 00:00:00", prev_end.isoformat() + " 23:59:59"
        )
    elif preset == "Tout":
        start, end = None, None
        first = _first_sale_date()
        days = max((today - first).days + 1, 30) if first else 30
        previous = None
    else:
        start_date = today - timedelta(days=days - 1)
        start = start_date.isoformat() + " 00:00:00"
        end = today.isoformat() + " 23:59:59"
        prev_end_date = start_date - timedelta(days=1)
        prev_start_date = prev_end_date - timedelta(days=days - 1)
        previous = period_metrics(
            prev_start_date.isoformat() + " 00:00:00",
            prev_end_date.isoformat() + " 23:59:59",
        )

    metrics = period_metrics(start, end)
    stock = stock_stats()

    def delta(key: str) -> float | None:
        return delta_pct(metrics[key], previous[key]) if previous else None

    kpi_grid([
        {"label": "Chiffre d'affaires", "value": format_mad(metrics["revenue"], 0),
         "icon": "sales", "tone": "green", "delta": delta("revenue"),
         "hint": "vs période précédente", "delta_suffix": ""},
        {"label": "Bénéfice net", "value": format_mad(metrics["net_profit"], 0),
         "icon": "wallet", "tone": "gold", "delta": delta("net_profit"),
         "hint": "vs période précédente"},
        {"label": "Marge brute", "value": format_pct(metrics["gross_margin_pct"]),
         "icon": "trend", "tone": "blue",
         "hint": f"{format_mad(metrics['gross_profit'], 0)} de marge"},
        {"label": "Dépenses", "value": format_mad(metrics["expenses"], 0),
         "icon": "receipt", "tone": "red", "delta": delta("expenses"),
         "hint": "vs période précédente", "invert": True},
    ])

    st.caption(
        f"{format_number(metrics['sales_count'])} ventes · "
        f"{format_number(metrics['items_sold'])} articles · "
        f"panier moyen {format_mad(metrics['avg_basket'])} · "
        f"stock valorisé {format_mad(stock['value_cost'])}"
    )
    st.write("")

    # ------------------------------------------------------------- ventes & catégories
    col1, col2 = st.columns([1.7, 1], gap="medium")
    with col1:
        with st.container(border=True):
            series = daily_series(days if preset != "Tout" else 30)
            chart_period = "30 derniers jours" if preset == "Tout" else preset
            section("Ventes et bénéfice", f"{chart_period} · chiffre d'affaires et bénéfice net")
            sales_chart(series, height=300)
    with col2:
        with st.container(border=True):
            section("Répartition par catégorie", "Part du chiffre d'affaires")
            cat_start = start or "1970-01-01 00:00:00"
            cat_end = end or today.isoformat() + " 23:59:59"
            categories = category_breakdown(cat_start, cat_end)
            if categories:
                donut_chart(
                    [c["category"] for c in categories],
                    [c["revenue"] for c in categories],
                    height=300,
                    center_text=format_mad(sum(c["revenue"] for c in categories), 0),
                )
            else:
                empty_state("🍩", "Aucune vente", "Les catégories apparaîtront ici.")

    # ------------------------------------------------------------- produits
    col1, col2 = st.columns([1.5, 1], gap="medium")
    with col1:
        with st.container(border=True):
            section("Top des ventes", "Les produits qui rapportent le plus")
            top = top_products(cat_start, cat_end, limit=8)
            top_products_chart(top, height=300)
    with col2:
        with st.container(border=True):
            section("Moments forts", "Chiffre d'affaires par jour de la semaine")
            weekdays = weekday_breakdown(days if preset != "Tout" else 30)
            simple_bar(
                [w["label"] for w in weekdays], [w["revenue"] for w in weekdays],
                height=280,
            )
            best = max(weekdays, key=lambda x: x["revenue"]) if weekdays else None
            if best and best["revenue"] > 0:
                st.caption(
                    f"Votre meilleur jour : **{best['label']}** avec "
                    f"{format_mad(best['revenue'])}."
                )

    st.write("")

    # ------------------------------------------------------------- classement & produits lents
    stats = product_stats(cat_start, cat_end, limit=200)
    sold = [p for p in stats if p["qty_sold"] > 0]
    sold.sort(key=lambda p: p["profit"], reverse=True)
    slow = slow_products(days=min(days, 60) if preset != "Tout" else 60, limit=8)

    col1, col2 = st.columns([1.35, 1], gap="medium")
    with col1:
        with st.container(border=True):
            section(
                "Classement des produits",
                "Cliquez sur un en-tête pour trier par CA, marge ou quantité",
            )
            if sold:
                df = pd.DataFrame([
                    {
                        "Produit": p["name"],
                        "Catégorie": p["category"],
                        "Qté vendue": p["qty_sold"],
                        "CA (DH)": p["revenue"],
                        "Marge (DH)": p["profit"],
                        "Taux marge (%)": (p["profit"] / p["revenue"] * 100) if p["revenue"] else 0,
                        "Stock": p["stock"],
                    }
                    for p in sold[:25]
                ])
                st.dataframe(
                    df, hide_index=True, width="stretch",
                    height=min(460, 60 + len(df) * 35),
                    column_config={
                        "Qté vendue": st.column_config.NumberColumn(format="%.2f"),
                        "CA (DH)": st.column_config.NumberColumn(format="%.2f"),
                        "Marge (DH)": st.column_config.NumberColumn(format="%.2f"),
                        "Taux marge (%)": st.column_config.NumberColumn(format="%.1f"),
                        "Stock": st.column_config.NumberColumn(format="%.2f"),
                    },
                )
            else:
                empty_state("📦", "Aucun produit vendu", "Les ventes de la période apparaîtront ici.")
    with col2:
        with st.container(border=True):
            slow_window = min(days, 60) if preset != "Tout" else 60
            section("Produits qui dorment", f"Aucune vente depuis {slow_window} jours")
            if slow:
                for p in slow:
                    cols = st.columns([2.5, 1])
                    with cols[0]:
                        st.markdown(f"**{p['name']}**")
                        st.caption(
                            f"{p['category']} · {format_number(p['stock'])} en stock"
                        )
                    with cols[1]:
                        st.markdown(
                            f"<div style='text-align:right;font-weight:800'>"
                            f"{format_mad(p['stock'] * p['purchase_price'])}</div>"
                            f"<div style='text-align:right;font-size:.72rem;color:#6B7A75'>"
                            f"immobilisés</div>",
                            unsafe_allow_html=True,
                        )
                total_slow = sum(p["stock"] * p["purchase_price"] for p in slow)
                st.info(
                    f"{format_mad(total_slow)} immobilisés. Mettez ces produits en avant "
                    "ou arrêtez de les commander.",
                    icon="💡",
                )
            else:
                empty_state("✅", "Tous vos produits tournent",
                            "Aucun produit sans vente sur la période.")

    st.write("")

    # ------------------------------------------------------------- charges & mois
    col1, col2 = st.columns([1.35, 1], gap="medium")
    with col1:
        with st.container(border=True):
            section("Évolution mensuelle", "6 derniers mois")
            monthly_chart(monthly_series(6), height=290)
    with col2:
        with st.container(border=True):
            section("Structure des dépenses", "Sur la période sélectionnée")
            expenses = expense_breakdown(cat_start, cat_end)
            if expenses:
                donut_chart(
                    [e["category"] for e in expenses],
                    [e["total"] for e in expenses],
                    height=290,
                    center_text=format_mad(sum(e["total"] for e in expenses), 0),
                )
            else:
                empty_state("🧾", "Aucune dépense", "Saisissez vos charges pour les analyser.")

    st.write("")
    with st.container(border=True):
        section("Quand vendez-vous ?", "Répartition des ventes par heure")
        hours = hour_breakdown(days if preset != "Tout" else 30)
        if hours:
            simple_bar([h["label"] for h in hours], [h["revenue"] for h in hours], height=240)
            peak = max(hours, key=lambda x: x["revenue"])
            st.caption(
                f"Pic d'activité à **{peak['label']}** · "
                f"{format_mad(peak['revenue'])} sur la période. "
                "Assurez-vous d'avoir du stock et du personnel à ce moment."
            )
        else:
            empty_state("🕐", "Pas encore d'horaires", "Les ventes horodatées apparaîtront ici.")

    st.write("")
    with st.container(border=True):
        section("L'analyse de Hanout AI", "Ce que vos chiffres racontent")
        snapshot = business_snapshot(days=min(days, 60) if preset != "Tout" else 60)
        insights = generate_insights(snapshot, limit=3)
        if insights:
            for insight in insights:
                st.markdown(
                    f"""
                    <div class="hf-list-row">
                      <div class="hf-avatar {'red' if insight['severity'] in ('critical', 'warning') else 'gold'}">
                        {insight['icon']}</div>
                      <div class="hf-list-main">
                        <b>{html.escape(insight['title'])}</b>
                        <span>{html.escape(insight['detail'])}</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Pas assez de données pour une analyse.")
        if st.button("Poser une question à Hanout AI", icon=":material/auto_awesome:",
                     type="primary"):
            go("assistant")
