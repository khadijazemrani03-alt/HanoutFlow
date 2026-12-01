"""Page Stock : produits, prix, quantités, alertes et mouvements."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from hanoutflow.analytics import stock_stats
from hanoutflow.components import (
    empty_state, kpi_grid, page_header, section,
)
from hanoutflow.constants import PRODUCT_CATEGORIES, UNITS
from hanoutflow.formatting import format_datetime_fr, format_mad, format_number
from hanoutflow.repo import (
    HanoutError, adjust_stock, create_product, delete_product, list_products,
    product_categories, stock_movements, update_product,
)


def _product_form(product: dict | None = None) -> None:
    title = "Modifier le produit" if product else "Nouveau produit"
    st.markdown(f"#### {title}")

    defaults = product or {}
    name = st.text_input("Nom du produit *", value=defaults.get("name", ""),
                         placeholder="Ex. Lait Centrale 1L")
    col1, col2 = st.columns(2)
    with col1:
        categories = list(dict.fromkeys(PRODUCT_CATEGORIES + [defaults.get("category", "Épicerie")]))
        idx = categories.index(defaults.get("category", "Épicerie")) if defaults.get("category") in categories else 0
        category = st.selectbox("Catégorie", categories, index=idx)
        purchase_price = st.number_input(
            "Prix d'achat (DH)", min_value=0.0, step=0.5, format="%.2f",
            value=float(defaults.get("purchase_price", 0.0)),
        )
        stock = st.number_input(
            "Quantité en stock", min_value=0.0, step=1.0, format="%.2f",
            value=float(defaults.get("stock", 0.0)),
            help="Pour modifier le stock existant, utilisez plutôt « Ajuster le stock ».",
        )
    with col2:
        units = list(dict.fromkeys(UNITS + [defaults.get("unit", "pièce")]))
        uidx = units.index(defaults.get("unit", "pièce")) if defaults.get("unit") in units else 0
        unit = st.selectbox("Unité", units, index=uidx)
        sale_price = st.number_input(
            "Prix de vente (DH)", min_value=0.0, step=0.5, format="%.2f",
            value=float(defaults.get("sale_price", 0.0)),
        )
        stock_alert = st.number_input(
            "Seuil d'alerte", min_value=0.0, step=1.0, format="%.2f",
            value=float(defaults.get("stock_alert", 5.0)),
            help="Vous serez alerté quand le stock descend sous ce niveau.",
        )
    barcode = st.text_input("Code-barres (optionnel)", value=defaults.get("barcode") or "")

    if purchase_price > 0 and sale_price > 0:
        margin = sale_price - purchase_price
        pct = margin / purchase_price * 100
        if margin < 0:
            st.warning(
                f"⚠️ Le prix de vente est inférieur au prix d'achat : vous perdez "
                f"{format_mad(abs(margin))} par unité."
            )
        else:
            st.caption(
                f"Marge unitaire : **{format_mad(margin)}** ({pct:.1f} %)".replace(".", ",")
            )

    st.write("")
    label = "Enregistrer les modifications" if product else "Ajouter le produit"
    if st.button(label, type="primary", use_container_width=True, key=f"save_product_{defaults.get('id', 'new')}"):
        try:
            if product:
                update_product(
                    product["id"], name, category, unit, purchase_price, sale_price,
                    stock, stock_alert, barcode,
                )
                st.toast(f"Produit « {name.strip()} » mis à jour.", icon="✅")
            else:
                create_product(
                    name, category, unit, purchase_price, sale_price, stock,
                    stock_alert, barcode,
                )
                st.toast(f"Produit « {name.strip()} » ajouté.", icon="✅")
            st.session_state.pop("open_new_product", None)
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


@st.dialog("Ajouter un produit", width="large")
def new_product_dialog() -> None:
    _product_form(None)


@st.dialog("Modifier le produit", width="large")
def edit_product_dialog(product: dict) -> None:
    _product_form(product)


@st.dialog("Ajuster le stock", width="small")
def adjust_dialog(product: dict) -> None:
    st.markdown(f"**{product['name']}**")
    st.caption(
        f"Stock actuel : {format_number(product['stock'])} {product['unit']} · "
        f"seuil d'alerte : {product['stock_alert']:g}"
    )
    new_value = st.number_input(
        "Nouvelle quantité en stock", min_value=0.0, step=1.0, format="%.2f",
        value=float(product["stock"]),
    )
    reason = st.selectbox(
        "Motif", ["Inventaire", "Casse / perte", "Produit offert", "Erreur de saisie", "Autre"],
    )
    if st.button("Enregistrer l'ajustement", type="primary", use_container_width=True):
        try:
            adjust_stock(product["id"], new_value, reason)
            st.toast("Stock ajusté.", icon="✅")
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


def _status_label(product: dict) -> str:
    if product["stock"] <= 0:
        return "Rupture"
    if product["stock"] <= product["stock_alert"]:
        return "Stock faible"
    return "OK"


def _render_products() -> None:
    products = list_products()
    categories = ["Toutes"] + sorted({p["category"] for p in products})

    c1, c2, c3 = st.columns([1.6, 1, 1.2])
    with c1:
        search = st.text_input(
            "Rechercher un produit", placeholder="Nom ou code-barres…",
            label_visibility="collapsed", key="stock_search",
        )
    with c2:
        category = st.selectbox(
            "Catégorie", categories, label_visibility="collapsed", key="stock_category"
        )
    with c3:
        stock_filter = st.segmented_control(
            "Filtre stock", ["Tous", "Stock faible", "Rupture"], default="Tous",
            label_visibility="collapsed", key="stock_filter",
        )

    filter_map = {"Stock faible": "low", "Rupture": "out"}
    filtered = list_products(
        search=search, category=category,
        stock_filter=filter_map.get(stock_filter or "Tous"),
    )

    st.write("")
    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.caption(
            f"{len(filtered)} produit(s) affiché(s) · "
            f"Valeur totale : {format_mad(sum(p['stock_value'] for p in filtered))}"
        )
    with top_right:
        if st.button("Ajouter un produit", icon=":material/add:", type="primary",
                     use_container_width=True):
            new_product_dialog()

    if not filtered:
        empty_state("🔍", "Aucun produit trouvé", "Modifiez votre recherche ou ajoutez un produit.")
        return

    df = pd.DataFrame([
        {
            "Produit": p["name"],
            "Catégorie": p["category"],
            "Prix achat (DH)": p["purchase_price"],
            "Prix vente (DH)": p["sale_price"],
            "Marge (%)": p["margin_pct"],
            "Stock": p["stock"],
            "Unité": p["unit"],
            "Seuil": p["stock_alert"],
            "État": _status_label(p),
            "Valeur (DH)": p["stock_value"],
        }
        for p in filtered
    ])
    event = st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        height=min(520, 60 + len(df) * 35),
        on_select="rerun",
        selection_mode="single-row",
        key="stock_table",
        column_config={
            "Prix achat (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Prix vente (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Marge (%)": st.column_config.NumberColumn(format="%.1f %%"),
            "Stock": st.column_config.NumberColumn(format="%.2f"),
            "Seuil": st.column_config.NumberColumn(format="%.0f"),
            "Valeur (DH)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    selected_rows = []
    if event is not None and getattr(event, "selection", None):
        try:
            selected_rows = list(event.selection.rows)
        except Exception:
            selected_rows = list(event.selection.get("rows", []))

    if selected_rows:
        idx = selected_rows[0]
        if idx < len(filtered):
            _product_actions(filtered[idx])
    else:
        st.caption("Sélectionnez une ligne du tableau pour modifier, ajuster ou supprimer un produit.")

    with st.expander("📤 Exporter le stock (CSV)"):
        export = df.copy()
        st.download_button(
            "Télécharger la liste des produits",
            data=export.to_csv(index=False).encode("utf-8-sig"),
            file_name="hanoutflow_stock.csv",
            mime="text/csv",
            icon=":material/download:",
        )


def _product_actions(product: dict) -> None:
    with st.container(border=True):
        info, actions = st.columns([2.2, 2])
        with info:
            st.markdown(f"### {product['name']}")
            st.caption(
                f"{product['category']} · {product['unit']} · "
                f"stock {format_number(product['stock'])} "
                f"(seuil {product['stock_alert']:g})"
            )
            st.markdown(
                f"Prix d'achat **{format_mad(product['purchase_price'])}** · "
                f"prix de vente **{format_mad(product['sale_price'])}** · "
                f"marge **{format_mad(product['margin'])}** ({product['margin_pct']:.1f} %)"
            )
            statut = _status_label(product)
            if statut == "Rupture":
                st.error("Ce produit est en rupture de stock.")
            elif statut == "Stock faible":
                st.warning("Le stock est sous le seuil d'alerte.")
        with actions:
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Modifier", icon=":material/edit:", use_container_width=True,
                             key=f"edit_{product['id']}"):
                    edit_product_dialog(product)
            with b2:
                if st.button("Ajuster le stock", icon=":material/tune:",
                             use_container_width=True, key=f"adjust_{product['id']}"):
                    adjust_dialog(product)
            with st.popover("Supprimer ce produit", use_container_width=True):
                used = product["id"] is not None
                st.warning(
                    "Si ce produit a déjà été vendu, il sera archivé pour conserver "
                    "l'historique. Sinon, il sera définitivement supprimé."
                )
                if st.button("Confirmer la suppression", type="primary",
                             use_container_width=True, key=f"delete_{product['id']}"):
                    result = delete_product(product["id"])
                    if result == "archived":
                        st.toast("Produit archivé (historique conservé).", icon="📦")
                    else:
                        st.toast("Produit supprimé.", icon="🗑️")
                    st.rerun()


def _render_movements() -> None:
    products = list_products(include_archived=True)
    options = {"Tous les produits": None}
    options.update({p["name"]: p["id"] for p in products})
    c1, c2 = st.columns([2, 1])
    with c1:
        choice = st.selectbox("Filtrer par produit", list(options.keys()),
                              label_visibility="collapsed", key="movement_product")
    with c2:
        limit = st.selectbox("Nombre de lignes", [50, 100, 200, 500], index=2,
                             label_visibility="collapsed", key="movement_limit")

    movements = stock_movements(product_id=options[choice], limit=limit)
    if not movements:
        empty_state("🔄", "Aucun mouvement", "Les entrées et sorties de stock apparaîtront ici.")
        return

    type_labels = {
        "vente": "Vente", "achat": "Achat", "ajustement": "Ajustement",
        "inventaire": "Stock initial", "annulation": "Annulation",
    }
    rows = []
    for m in movements:
        qty = m["quantity"]
        sign = "+" if qty > 0 else ""
        rows.append({
            "Date": format_datetime_fr(m["date"]),
            "Produit": m["product_name"],
            "Type": type_labels.get(m["type"], m["type"]),
            "Mouvement": f"{sign}{format_number(qty)} {m['unit']}",
            "Référence": m["reference"] or "—",
            "Note": m["note"] or "",
        })
    st.dataframe(
        pd.DataFrame(rows), hide_index=True, width="stretch", height=min(560, 60 + len(rows) * 35),
        column_config={
            "Date": st.column_config.TextColumn(width="medium"),
            "Mouvement": st.column_config.TextColumn(width="small"),
            "Note": st.column_config.TextColumn(width="large"),
        },
    )


def render() -> None:
    stats = stock_stats()
    page_header(
        "Stock",
        "Gérez vos produits, vos prix et vos quantités en toute simplicité.",
        overline="Gestion des marchandises",
        right=f"Valeur du stock<br><b style='color:#14231F;font-size:1.05rem'>"
              f"{format_mad(stats['value_cost'])}</b>",
    )

    kpi_grid([
        {"label": "Références actives", "value": format_number(stats["count"]),
         "icon": "package", "tone": "green", "hint": "produits en vente"},
        {"label": "Valeur du stock", "value": format_mad(stats["value_cost"], 0),
         "icon": "wallet", "tone": "blue", "hint": "au prix d'achat"},
        {"label": "Marge potentielle", "value": format_mad(stats["potential_margin"], 0),
         "icon": "trend", "tone": "gold", "hint": "si tout est vendu"},
        {"label": "Alertes de stock", "value": format_number(stats["low"] + stats["out_of_stock"]),
         "icon": "alert", "tone": "red",
         "hint": f"{stats['out_of_stock']} rupture(s), {stats['low']} stock(s) faible(s)"},
    ])

    view = st.segmented_control(
        "Vue", ["Produits", "Mouvements de stock"], default="Produits",
        label_visibility="collapsed", key="stock_view",
    )
    st.write("")
    if view == "Mouvements de stock":
        _render_movements()
    else:
        _render_products()

    if st.session_state.pop("open_new_product", False):
        new_product_dialog()
