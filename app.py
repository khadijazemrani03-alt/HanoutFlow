"""HanoutFlow — application Streamlit de gestion pour les petits commerces marocains."""

from __future__ import annotations

import html
from datetime import date

import streamlit as st

st.set_page_config(
    page_title="HanoutFlow · Gestion de votre hanout",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded",
)

from hanoutflow import __version__  # noqa: E402
from hanoutflow.analytics import stock_stats  # noqa: E402
from hanoutflow.db import get_settings, init_db  # noqa: E402
from hanoutflow.formatting import format_date_long  # noqa: E402
from hanoutflow.theme import icon, inject  # noqa: E402
from hanoutflow.views import (  # noqa: E402
    assistant, credits, dashboard, purchases, sales, settings as settings_view, stats, stock,
)

PAGES = [
    ("dashboard", "Tableau de bord", ":material/space_dashboard:"),
    ("ventes", "Ventes", ":material/point_of_sale:"),
    ("stock", "Stock", ":material/inventory_2:"),
    ("achats", "Achats & dépenses", ":material/shopping_cart:"),
    ("credits", "Crédits clients", ":material/credit_card:"),
    ("stats", "Statistiques", ":material/insights:"),
    ("assistant", "Hanout AI", ":material/auto_awesome:"),
    ("parametres", "Paramètres", ":material/settings:"),
]

VIEWS = {
    "dashboard": dashboard.render,
    "ventes": sales.render,
    "stock": stock.render,
    "achats": purchases.render,
    "credits": credits.render,
    "stats": stats.render,
    "assistant": assistant.render,
    "parametres": settings_view.render,
}


def _sidebar() -> None:
    settings = get_settings()
    shop = html.escape(settings.get("shop_name", "Mon commerce"))
    city = html.escape(settings.get("city", ""))
    owner = html.escape(settings.get("owner_name", ""))
    current = st.session_state.get("page", "dashboard")

    with st.sidebar:
        st.markdown(
            f"""
            <div class="hf-brand">
              <div class="hf-brand-mark">{icon('store', 22)}</div>
              <div class="hf-brand-text">
                <b>HanoutFlow</b>
                <span>Votre commerce, simplifié</span>
              </div>
            </div>
            <div class="hf-shop-card">
              <div class="hf-shop-dot"></div>
              <div>
                <b>{shop}</b>
                <span>{city}{(' · ' + owner) if owner else ''}</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("Nouvelle vente", icon=":material/add_shopping_cart:", type="primary",
                     use_container_width=True, key="sidebar_new_sale"):
            st.session_state["page"] = "ventes"
            st.rerun()

        st.markdown('<div class="hf-menu-label">MENU</div>', unsafe_allow_html=True)
        stats = stock_stats()
        alerts = stats["low"] + stats["out_of_stock"]

        for page_id, label, material_icon in PAGES:
            text = label
            if page_id == "stock" and alerts:
                text = f"{label}  ·  {alerts}"
            if st.button(
                text,
                icon=material_icon,
                key=f"nav_{page_id}",
                type="primary" if current == page_id else "secondary",
                use_container_width=True,
            ):
                st.session_state["page"] = page_id
                st.rerun()

        st.markdown(
            f"""
            <div class="hf-side-ai">
              <b>✨ Hanout AI</b>
              <span>Un briefing personnalisé de votre commerce, chaque jour.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Ouvrir mon assistant", icon=":material/chat:", use_container_width=True,
                     key="sidebar_ai"):
            st.session_state["page"] = "assistant"
            st.rerun()

        st.markdown(
            f"""
            <div class="hf-side-foot">
              <b>{format_date_long(date.today())}</b><br>
              Données enregistrées localement · v{__version__}
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    try:
        init_db(seed_demo=True)
    except Exception as exc:  # pragma: no cover
        st.error(f"Impossible d'initialiser la base de données : {exc}")
        st.stop()

    inject()
    if "page" not in st.session_state or st.session_state["page"] not in VIEWS:
        st.session_state["page"] = "dashboard"
    st.session_state.setdefault("cart", [])

    _sidebar()
    page = st.session_state.get("page", "dashboard")
    renderer = VIEWS.get(page, dashboard.render)
    renderer()

    st.markdown(
        "<div style='text-align:center;color:#9AA6A1;font-size:.72rem;margin-top:30px'>"
        "HanoutFlow · Gestion simple pour les hanouts, supérettes et shops de quartier au Maroc"
        "</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
