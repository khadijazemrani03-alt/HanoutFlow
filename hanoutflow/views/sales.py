"""Page Ventes : caisse rapide, encaissement et historique."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from hanoutflow.analytics import period_metrics, today_metrics
from hanoutflow.components import (
    empty_state, kpi_grid, page_header, receipt_html, section,
)
from hanoutflow.db import get_settings
from hanoutflow.formatting import (
    format_datetime_fr, format_mad, format_number, time_ago,
)
from hanoutflow.repo import (
    HanoutError, create_client, create_sale, delete_sale, get_sale, list_clients,
    list_products, list_sales,
)
from hanoutflow.state import add_to_cart, cart_totals, clear_cart, get_cart, remove_from_cart


@st.dialog("Nouveau client", width="small")
def _new_client_dialog() -> None:
    st.caption("Ajoutez un client pour enregistrer une vente à crédit.")
    name = st.text_input("Nom du client *", placeholder="Ex. Youssef Benali")
    phone = st.text_input("Téléphone", placeholder="06 00 00 00 00")
    if st.button("Créer le client", type="primary", use_container_width=True):
        try:
            client_id = create_client(name, phone)
            st.session_state["new_client_id"] = client_id
            st.session_state["sale_client"] = client_id
            st.toast(f"Client « {name.strip()} » créé.", icon="✅")
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


@st.dialog("Reçu de vente", width="small")
def _receipt_dialog(sale: dict) -> None:
    settings = get_settings()
    st.markdown(receipt_html(sale, settings), unsafe_allow_html=True)
    st.write("")
    st.download_button(
        "Télécharger le ticket",
        data=_receipt_text(sale, settings).encode("utf-8"),
        file_name=f"ticket_{sale['id']}.txt",
        mime="text/plain",
        icon=":material/download:",
        use_container_width=True,
    )


def _receipt_text(sale: dict, shop: dict) -> str:
    lines = [
        shop.get("shop_name", "Mon commerce"),
        shop.get("address", ""),
        shop.get("phone", ""),
        "-" * 34,
        f"Ticket #{sale['id']}  {format_datetime_fr(sale.get('date'))}",
    ]
    if sale.get("client_name"):
        lines.append(f"Client : {sale['client_name']}")
    lines.append("-" * 34)
    for item in sale.get("items", []):
        lines.append(f"{item['product_name']}")
        lines.append(
            f"  {format_number(item['quantity'])} x {format_mad(item['unit_price'])}"
            f" = {format_mad(item['total'])}"
        )
    lines.append("-" * 34)
    if sale.get("discount", 0) > 0:
        lines.append(f"Sous-total : {format_mad(sale['subtotal'])}")
        lines.append(f"Remise     : -{format_mad(sale['discount'])}")
    lines.append(f"TOTAL      : {format_mad(sale['total'])}")
    lines.append(f"Payé       : {format_mad(sale['paid'])}")
    if sale["total"] - sale["paid"] > 0.009:
        lines.append(f"À crédit   : {format_mad(sale['total'] - sale['paid'])}")
    lines += ["-" * 34, "Merci de votre visite !"]
    return "\n".join(lines)


def _last_sale_banner() -> None:
    sale_id = st.session_state.get("last_sale_id")
    if not sale_id:
        return
    sale = get_sale(sale_id)
    if not sale:
        st.session_state.pop("last_sale_id", None)
        return
    left, mid, right = st.columns([3.2, 1, 1])
    with left:
        st.success(
            f"**Vente #{sale['id']} enregistrée** — Total {format_mad(sale['total'])} · "
            f"{format_mad(sale['paid'])} payé"
            + (f" · {format_mad(sale['total'] - sale['paid'])} à crédit"
               if sale["total"] - sale["paid"] > 0.009 else ""),
            icon="✅",
        )
    with mid:
        if st.button("Reçu", icon=":material/receipt_long:", use_container_width=True,
                     key=f"last_receipt_{sale['id']}"):
            _receipt_dialog(sale)
    with right:
        if st.button("Fermer", use_container_width=True, key="close_last_sale"):
            st.session_state.pop("last_sale_id", None)
            st.rerun()


def _quick_add(product: dict) -> None:
    ok, message = add_to_cart(product, 1)
    if ok:
        st.session_state.pop(f"cart_qty_{product['id']}", None)
        st.toast(message, icon="🛒")
        st.rerun()
    else:
        st.warning(message)


def _render_cart(cart: list[dict]) -> None:
    if not cart:
        empty_state("🛒", "Le panier est vide", "Ajoutez des produits pour commencer une vente.")
        return
    for item in cart:
        cols = st.columns([4.2, 1.3, 1.3, 0.55], gap="small", vertical_alignment="center")
        with cols[0]:
            st.markdown(f"**{item['name']}**")
            st.caption(f"{format_mad(item['price'])} / {item['unit']}")
        with cols[1]:
            qty = st.number_input(
                "Qté", min_value=0.0, max_value=float(item["stock"]), step=1.0,
                format="%.2f", value=float(item["quantity"]),
                key=f"cart_qty_{item['product_id']}",
                label_visibility="collapsed",
            )
            if qty != item["quantity"]:
                item["quantity"] = float(qty)
        with cols[2]:
            st.markdown(
                f"<div style='text-align:right;font-weight:700;padding-top:6px'>"
                f"{format_mad(item['quantity'] * item['price'])}</div>",
                unsafe_allow_html=True,
            )
        with cols[3]:
            if st.button("✕", key=f"cart_remove_{item['product_id']}", help="Retirer"):
                remove_from_cart(item["product_id"])
                st.session_state.pop(f"cart_qty_{item['product_id']}", None)
                st.rerun()


def _render_pos() -> None:
    products = list_products()
    available = [p for p in products if p["stock"] > 0]
    cart = get_cart()

    if not products:
        empty_state("📦", "Aucun produit", "Ajoutez d'abord des produits dans la page Stock.")
        if st.button("Aller au stock", type="primary"):
            st.session_state["page"] = "stock"
            st.rerun()
        return

    left, right = st.columns([1.6, 1], gap="medium")
    with left:
        with st.container(border=True, key="pos_products_card"):
            section("Ajouter des produits", "Recherchez puis ajoutez au panier")
            if available:
                product_ids = [p["id"] for p in available]
                by_id = {p["id"]: p for p in available}
                chosen = st.selectbox(
                    "Produit",
                    product_ids,
                    format_func=lambda pid: (
                        f"{by_id[pid]['name']} · {format_number(by_id[pid]['stock'])} "
                        f"{by_id[pid]['unit']} · {format_mad(by_id[pid]['sale_price'])}"
                    ),
                    label_visibility="collapsed",
                    key="pos_product",
                )
                qc1, qc2 = st.columns([1, 1.4])
                with qc1:
                    qty = st.number_input(
                        "Quantité", min_value=0.01, step=1.0, value=1.0, format="%.2f",
                        key="pos_qty", label_visibility="collapsed",
                    )
                with qc2:
                    if st.button("Ajouter", type="primary", icon=":material/add:",
                                 use_container_width=True):
                        product = by_id.get(chosen)
                        if product:
                            ok, message = add_to_cart(product, float(qty))
                            if ok:
                                st.session_state.pop("pos_qty", None)
                                st.session_state.pop(f"cart_qty_{product['id']}", None)
                                st.toast(message, icon="🛒")
                                st.rerun()
                            else:
                                st.warning(message)
                quick_ids = st.session_state.get("quick_products")
                if not quick_ids:
                    from hanoutflow.analytics import top_products as _top_products

                    end = date.today().isoformat() + " 23:59:59"
                    start = (date.today() - timedelta(days=6)).isoformat() + " 00:00:00"
                    ranked = _top_products(start, end, limit=10, by="qty")
                    quick_ids = [p["product_id"] for p in ranked
                                 if p.get("product_id") in by_id][:6]
                    st.session_state["quick_products"] = quick_ids
                quick_ids = [i for i in quick_ids if i in by_id]
                if quick_ids:
                    st.caption("Ventes rapides — cliquez pour ajouter 1 unité")
                    grid = st.columns(2)
                    for n, pid in enumerate(quick_ids):
                        product = by_id[pid]
                        with grid[n % 2]:
                            if st.button(
                                product["name"], key=f"quick_{pid}",
                                use_container_width=True,
                            ):
                                _quick_add(product)
            else:
                st.warning("Tous vos produits sont en rupture de stock.")

        with st.container(border=True, key="pos_cart_card"):
            head_left, head_right = st.columns([3, 1])
            with head_left:
                section("Panier", f"{cart_totals()['count']} produit(s) · "
                                  f"{format_number(cart_totals()['items'])} article(s)")
            with head_right:
                if cart and st.button("Vider", icon=":material/delete_sweep:",
                                      use_container_width=True):
                    st.session_state["reset_sale_form"] = True
                    st.rerun()
            _render_cart(cart)

    with right:
        checkout = st.container(border=True, key="pos_checkout_card")
    with checkout:
        section("Encaissement", "Vérifiez le montant et le mode de paiement")
        totals = cart_totals()
        subtotal = totals["subtotal"]

        discount = st.number_input(
            "Remise (DH)", min_value=0.0, step=1.0, value=0.0, format="%.2f",
            key="sale_discount", disabled=not cart,
        )
        discount = min(discount, subtotal)
        totals = cart_totals(discount)
        total = totals["total"]

        st.markdown(
            f"""
            <div class="hf-divider"></div>
            <div style="display:flex;justify-content:space-between;font-size:.86rem;color:#6B7A75">
              <span>Sous-total</span><span>{format_mad(subtotal)}</span></div>
            <div style="display:flex;justify-content:space-between;font-size:.86rem;color:#6B7A75;margin-top:4px">
              <span>Remise</span><span>-{format_mad(discount)}</span></div>
            <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:10px">
              <span style="font-weight:700;white-space:nowrap">Total à payer</span>
              <span style="font-size:1.5rem;font-weight:800;letter-spacing:-.03em;white-space:nowrap">{format_mad(total)}</span>
            </div>
            <div class="hf-divider"></div>
            """,
            unsafe_allow_html=True,
        )

        mode = st.segmented_control(
            "Règlement", ["Comptant", "À crédit", "Partiel"], default="Comptant",
            key="sale_pay_mode", disabled=not cart,
        ) or "Comptant"

        client_id = None
        paid = total
        if mode != "Comptant":
            clients = list_clients()
            if clients:
                options = [c["id"] for c in clients]
                if st.session_state.get("new_client_id") in options:
                    default_idx = options.index(st.session_state["new_client_id"])
                else:
                    default_idx = 0
                client_id = st.selectbox(
                    "Client *", options,
                    format_func=lambda cid: next(
                        (f"{c['name']}" + (f" · doit {format_mad(c['balance'])}" if c["balance"] > 0 else "")
                         for c in clients if c["id"] == cid), str(cid)
                    ),
                    index=default_idx, key="sale_client",
                )
            else:
                st.warning("Créez un client pour enregistrer un crédit.")
            if st.button("＋ Nouveau client", use_container_width=True, key="pos_new_client"):
                _new_client_dialog()
            if mode == "Partiel":
                paid = st.number_input(
                    "Montant payé maintenant (DH)", min_value=0.0, step=1.0,
                    value=0.0, format="%.2f", key="sale_partial_paid",
                )
            else:
                paid = 0.0
            remaining = max(0.0, total - paid)
            st.info(f"Reste à crédit : **{format_mad(remaining)}**", icon="💳")
        payment_method = "Espèces"
        if paid > 0:
            payment_method = st.segmented_control(
                "Moyen de paiement", ["Espèces", "Carte"], default="Espèces",
                key="sale_payment_method",
            ) or "Espèces"

        note = st.text_input("Note (optionnel)", key="sale_note",
                             placeholder="Ex. client habituel")

        st.write("")
        if st.button(
            "Valider la vente", type="primary", use_container_width=True,
            icon=":material/check_circle:", disabled=not cart,
        ):
            if cart:
                try:
                    for item in cart:
                        if item["quantity"] <= 0:
                            raise HanoutError(
                                f"La quantité de « {item['name']} » doit être supérieure à 0."
                            )
                    if mode != "Comptant" and not client_id:
                        raise HanoutError("Choisissez un client pour cette vente à crédit.")
                    if paid > total + 0.001:
                        raise HanoutError("Le montant payé dépasse le total de la vente.")
                    result = create_sale(
                        [
                            {"product_id": i["product_id"], "quantity": i["quantity"],
                             "unit_price": i["price"]}
                            for i in cart
                        ],
                        payment_method=payment_method,
                        discount=discount,
                        paid=paid,
                        client_id=client_id,
                        note=note or None,
                    )
                    st.session_state["last_sale_id"] = result["id"]
                    st.session_state["reset_sale_form"] = True
                    st.session_state["quick_products"] = None
                    st.toast(
                        f"Vente #{result['id']} enregistrée — {format_mad(result['total'])}",
                        icon="✅",
                    )
                    st.rerun()
                except HanoutError as exc:
                    st.error(str(exc))
        st.caption("La vente mettra automatiquement à jour le stock.")


def _render_history() -> None:
    presets = {
        "Aujourd'hui": 1,
        "7 derniers jours": 7,
        "30 derniers jours": 30,
        "90 derniers jours": 90,
    }
    c1, c2, c3 = st.columns([1.5, 1.55, 1])
    with c1:
        preset = st.selectbox("Période", list(presets.keys()), index=1,
                              label_visibility="collapsed", key="sales_period")
    with c2:
        search = st.text_input("Rechercher", placeholder="N° de vente, client ou produit…",
                               label_visibility="collapsed", key="sales_search")
    with c3:
        payment = st.selectbox("Paiement", ["Tous", "Espèces", "Carte"],
                               label_visibility="collapsed", key="sales_payment")

    today = date.today()
    start = (today - timedelta(days=presets[preset] - 1)).isoformat() + " 00:00:00"
    end = today.isoformat() + " 23:59:59"
    sales = list_sales(start=start, end=end, search=search or None, payment=payment, limit=1000)
    metrics = period_metrics(start, end)

    kpi_grid([
        {"label": "Ventes de la période", "value": format_mad(metrics["revenue"], 0),
         "icon": "sales", "tone": "green", "hint": f"{metrics['sales_count']} ventes"},
        {"label": "Panier moyen", "value": format_mad(metrics["avg_basket"], 0),
         "icon": "bag", "tone": "blue", "hint": "par vente"},
        {"label": "Articles vendus", "value": format_number(metrics["items_sold"]),
         "icon": "package", "tone": "gold", "hint": "sur la période"},
        {"label": "Bénéfice net", "value": format_mad(metrics["net_profit"], 0),
         "icon": "wallet", "tone": "green",
         "hint": f"marge brute {format_mad(metrics['gross_profit'], 0)}"},
    ])

    st.write("")
    if not sales:
        empty_state("🧾", "Aucune vente trouvée", "Modifiez les filtres ou enregistrez une vente.")
        return

    df = pd.DataFrame([
        {
            "N°": s["id"],
            "Date": format_datetime_fr(s["date"]),
            "Client": s.get("client_name") or "—",
            "Articles": s["items_count"],
            "Total (DH)": s["total"],
            "Payé (DH)": s["paid"],
            "Reste (DH)": round(s["total"] - s["paid"], 2),
            "Paiement": s["payment_method"],
        }
        for s in sales
    ])
    event = st.dataframe(
        df, hide_index=True, width="stretch",
        height=min(540, 60 + len(df) * 35),
        on_select="rerun", selection_mode="single-row", key="sales_table",
        column_config={
            "Total (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Payé (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Reste (DH)": st.column_config.NumberColumn(format="%.2f"),
            "N°": st.column_config.NumberColumn(width="small"),
        },
    )
    total_period = metrics["revenue"]
    st.caption(
        f"{len(sales)} vente(s) affichée(s) · total {format_mad(total_period)} · "
        f"{format_mad(sum(s['total'] - s['paid'] for s in sales))} à crédit sur la sélection"
    )

    selected = []
    if event is not None and getattr(event, "selection", None):
        try:
            selected = list(event.selection.rows)
        except Exception:
            selected = list(event.selection.get("rows", []))

    if selected:
        idx = selected[0]
        if idx < len(sales):
            _sale_detail(sales[idx])
    else:
        st.caption("Sélectionnez une vente pour voir le détail et imprimer le reçu.")

    with st.expander("📤 Exporter les ventes (CSV)"):
        st.download_button(
            "Télécharger l'historique",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="hanoutflow_ventes.csv",
            mime="text/csv",
            icon=":material/download:",
        )


def _sale_detail(sale_row: dict) -> None:
    sale = get_sale(sale_row["id"])
    if not sale:
        return
    with st.container(border=True):
        left, right = st.columns([2.4, 1.4])
        with left:
            st.markdown(f"### Vente #{sale['id']}")
            st.caption(
                f"{format_datetime_fr(sale['date'])} · {sale['payment_method']} · "
                f"{len(sale['items'])} ligne(s)"
            )
            items_df = pd.DataFrame([
                {
                    "Produit": i["product_name"],
                    "Qté": i["quantity"],
                    "Prix unitaire": i["unit_price"],
                    "Total": i["total"],
                }
                for i in sale["items"]
            ])
            st.dataframe(
                items_df, hide_index=True, width="stretch",
                column_config={
                    "Prix unitaire": st.column_config.NumberColumn(format="%.2f"),
                    "Total": st.column_config.NumberColumn(format="%.2f"),
                },
            )
            st.markdown(
                f"Sous-total **{format_mad(sale['subtotal'])}** · "
                f"remise **{format_mad(sale['discount'])}** · "
                f"total **{format_mad(sale['total'])}** · "
                f"payé **{format_mad(sale['paid'])}**"
                + (f" · crédit **{format_mad(sale['total'] - sale['paid'])}** "
                   f"({sale.get('client_name') or 'client inconnu'})"
                   if sale["total"] - sale["paid"] > 0.009 else "")
            )
        with right:
            if st.button("Voir le reçu", icon=":material/receipt_long:",
                         use_container_width=True, key=f"receipt_{sale['id']}"):
                _receipt_dialog(sale)
            with st.popover("Annuler cette vente", use_container_width=True):
                st.warning(
                    "La vente sera supprimée et le stock sera remis en place. "
                    "Cette action est irréversible."
                )
                if st.button("Confirmer l'annulation", type="primary",
                             use_container_width=True, key=f"cancel_sale_{sale['id']}"):
                    try:
                        delete_sale(sale["id"])
                        st.toast(f"Vente #{sale['id']} annulée, stock restauré.", icon="↩️")
                        st.session_state.pop("sales_table", None)
                        st.rerun()
                    except HanoutError as exc:
                        st.error(str(exc))


def render() -> None:
    today = today_metrics()
    page_header(
        "Ventes",
        "Encaissez rapidement et gardez l'historique de chaque ticket.",
        overline="Caisse & historique",
        right=f"Aujourd'hui<br><b style='color:#14231F;font-size:1.05rem'>"
              f"{format_mad(today['revenue'])}</b>",
    )

    if st.session_state.pop("reset_sale_form", False):
        clear_cart()
        for key in (
            "sale_discount", "sale_partial_paid", "sale_note", "sale_client",
            "sale_pay_mode", "sale_payment_method", "pos_qty", "new_client_id",
        ):
            st.session_state.pop(key, None)
        for key in [k for k in st.session_state.keys() if k.startswith("cart_qty_")]:
            st.session_state.pop(key, None)

    kpi_grid([
        {"label": "Ventes du jour", "value": format_mad(today["revenue"], 0),
         "icon": "sales", "tone": "green", "delta": today.get("delta_revenue"),
         "hint": "vs hier"},
        {"label": "Nombre de ventes", "value": format_number(today["sales_count"]),
         "icon": "receipt", "tone": "blue", "hint": "aujourd'hui"},
        {"label": "Panier moyen", "value": format_mad(today["avg_basket"], 0),
         "icon": "bag", "tone": "gold", "hint": "par vente aujourd'hui"},
        {"label": "Marge du jour", "value": format_mad(today["gross_profit"], 0),
         "icon": "wallet", "tone": "green", "delta": today.get("delta_gross_profit"),
         "hint": "hors charges · vs hier"},
    ])

    _last_sale_banner()
    view = st.segmented_control(
        "Vue", ["Caisse", "Historique"], default="Caisse",
        label_visibility="collapsed", key="sales_view",
    )
    st.write("")
    if view == "Historique":
        _render_history()
    else:
        _render_pos()
