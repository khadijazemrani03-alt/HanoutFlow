"""Page Achats & dépenses : approvisionnements, charges et sorties d'argent."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from hanoutflow.analytics import (
    expense_breakdown_period, period_metrics, stock_stats,
)
from hanoutflow.components import (
    donut_chart, empty_state, kpi_grid, page_header, section,
)
from hanoutflow.constants import EXPENSE_CATEGORIES, EXPENSE_ICONS, PAYMENT_METHODS
from hanoutflow.formatting import (
    format_date_fr, format_datetime_fr, format_mad, format_number,
)
from hanoutflow.repo import (
    HanoutError, add_expense, create_purchase, delete_expense, delete_purchase,
    get_product, get_purchase, list_expenses, list_products, list_purchases,
)
from hanoutflow.state import go

PERIOD_DAYS = {"7 derniers jours": 7, "30 derniers jours": 30, "90 derniers jours": 90}


# --------------------------------------------------------------------------- achats
def _purchase_cart() -> list[dict]:
    return st.session_state.setdefault("purchase_cart", [])


def _sync_cost() -> None:
    pid = st.session_state.get("pur_product")
    if pid:
        product = get_product(pid)
        if product:
            st.session_state["pur_cost"] = float(product["purchase_price"])


def _render_purchase_form(products: list[dict]) -> None:
    with st.container(border=True, key="purchase_form"):
        section("Nouvel approvisionnement", "Ajoutez les produits reçus chez votre fournisseur")
        if not products:
            empty_state("📦", "Aucun produit", "Créez d'abord des produits dans la page Stock.")
            return

        c1, c2, c3 = st.columns([2, 1.2, 1])
        with c1:
            supplier = st.text_input(
                "Fournisseur", placeholder="Ex. Grossiste Derb Omar",
                key="pur_supplier",
            )
        with c2:
            purchase_date = st.date_input("Date de l'achat", value=date.today(), key="pur_date")
        with c3:
            note = st.text_input("Note (optionnel)", key="pur_note", placeholder="N° facture…")

        by_id = {p["id"]: p for p in products}
        lc1, lc2, lc3, lc4 = st.columns([2.4, 0.9, 1.1, 0.9], vertical_alignment="bottom")
        with lc1:
            chosen = st.selectbox(
                "Produit", [p["id"] for p in products],
                format_func=lambda pid: (
                    f"{by_id[pid]['name']} (stock {format_number(by_id[pid]['stock'])})"
                ),
                key="pur_product", on_change=_sync_cost,
            )
        with lc2:
            qty = st.number_input("Quantité", min_value=0.01, step=1.0, value=1.0,
                                  format="%.2f", key="pur_qty")
        with lc3:
            unit_cost = st.number_input(
                "Prix d'achat (DH)", min_value=0.0, step=0.5, format="%.2f",
                value=float(by_id[chosen]["purchase_price"]) if chosen else 0.0,
                key="pur_cost",
            )
        with lc4:
            if st.button("Ajouter", icon=":material/add:", use_container_width=True,
                         key="pur_add_line"):
                product = by_id.get(chosen)
                if product:
                    cart = _purchase_cart()
                    existing = next((l for l in cart if l["product_id"] == chosen), None)
                    if existing:
                        existing["quantity"] += float(qty)
                        existing["unit_cost"] = float(unit_cost)
                    else:
                        cart.append({
                            "product_id": chosen,
                            "name": product["name"],
                            "unit": product["unit"],
                            "quantity": float(qty),
                            "unit_cost": float(unit_cost),
                        })
                    st.toast(f"« {product['name']} » ajouté à l'achat.", icon="📦")
                    st.rerun()

        cart = _purchase_cart()
        if not cart:
            st.caption("Ajoutez une ou plusieurs lignes pour composer l'achat.")
            return

        st.markdown('<div class="hf-divider"></div>', unsafe_allow_html=True)
        for line in list(cart):
            row = st.columns([3.2, 1, 1.2, 1.2, 0.5], gap="small",
                             vertical_alignment="center")
            with row[0]:
                st.markdown(f"**{line['name']}**")
                st.caption(f"{format_number(line['quantity'])} {line['unit']} × "
                           f"{format_mad(line['unit_cost'])}")
            with row[1]:
                st.caption("Quantité")
                st.markdown(f"**{format_number(line['quantity'])}**")
            with row[2]:
                st.caption("Prix d'achat")
                st.markdown(f"**{format_mad(line['unit_cost'])}**")
            with row[3]:
                st.caption("Total")
                st.markdown(f"**{format_mad(line['quantity'] * line['unit_cost'])}**")
            with row[4]:
                if st.button("✕", key=f"pur_remove_{line['product_id']}", help="Retirer"):
                    st.session_state["purchase_cart"] = [
                        l for l in cart if l["product_id"] != line["product_id"]
                    ]
                    st.rerun()

        total = round(sum(l["quantity"] * l["unit_cost"] for l in cart), 2)
        st.markdown(
            f"<div style='text-align:right;font-size:1.15rem;font-weight:800'>"
            f"Total de l'achat : {format_mad(total)}</div>",
            unsafe_allow_html=True,
        )
        pc1, pc2 = st.columns([1.4, 1])
        with pc1:
            full_paid = st.checkbox("Payé en totalité au fournisseur", value=True,
                                    key="pur_paid_full")
            if not full_paid:
                paid = st.number_input(
                    "Montant payé (DH)", min_value=0.0, max_value=float(total),
                    value=0.0, step=1.0, format="%.2f", key="pur_paid",
                )
            else:
                paid = total
        with pc2:
            st.write("")
            st.write("")
            if st.button("Enregistrer l'achat", type="primary", use_container_width=True,
                         icon=":material/check_circle:"):
                try:
                    result = create_purchase(
                        cart, supplier=supplier, paid=paid, note=note,
                        when=purchase_date,
                    )
                    st.session_state["reset_purchase_form"] = True
                    st.session_state["last_purchase_id"] = result["id"]
                    st.toast(
                        f"Achat #{result['id']} enregistré · stock mis à jour.", icon="✅"
                    )
                    st.rerun()
                except HanoutError as exc:
                    st.error(str(exc))


def _render_purchases_history() -> None:
    c1, c2 = st.columns([1.4, 1.6])
    with c1:
        preset = st.selectbox("Période", list(PERIOD_DAYS.keys()), index=1,
                              label_visibility="collapsed", key="purchases_period")
    with c2:
        search = st.text_input("Rechercher un fournisseur", placeholder="Fournisseur ou n°…",
                               label_visibility="collapsed", key="purchases_search")
    days = PERIOD_DAYS[preset]
    start = (date.today() - timedelta(days=days - 1)).isoformat() + " 00:00:00"
    end = date.today().isoformat() + " 23:59:59"
    purchases = list_purchases(start, end, search or None, limit=500)

    if not purchases:
        empty_state("🚚", "Aucun achat sur la période", "Enregistrez un approvisionnement ci-dessus.")
        return

    df = pd.DataFrame([
        {
            "N°": p["id"],
            "Date": format_date_fr(p["date"]),
            "Fournisseur": p.get("supplier") or "—",
            "Articles": p["items_count"],
            "Total (DH)": p["total"],
            "Payé (DH)": p["paid"],
            "Reste (DH)": round(p["total"] - p["paid"], 2),
        }
        for p in purchases
    ])
    event = st.dataframe(
        df, hide_index=True, width="stretch",
        height=min(420, 60 + len(df) * 35),
        on_select="rerun", selection_mode="single-row", key="purchases_table",
        column_config={
            "Total (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Payé (DH)": st.column_config.NumberColumn(format="%.2f"),
            "Reste (DH)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.caption(f"{len(purchases)} achat(s) · total {format_mad(sum(p['total'] for p in purchases))}")

    selected = []
    if event is not None and getattr(event, "selection", None):
        try:
            selected = list(event.selection.rows)
        except Exception:
            selected = list(event.selection.get("rows", []))
    if selected and selected[0] < len(purchases):
        _purchase_detail(purchases[selected[0]])

    with st.expander("📤 Exporter les achats (CSV)"):
        st.download_button(
            "Télécharger les achats",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="hanoutflow_achats.csv", mime="text/csv",
            icon=":material/download:",
        )


def _purchase_detail(row: dict) -> None:
    purchase = get_purchase(row["id"])
    if not purchase:
        return
    with st.container(border=True):
        left, right = st.columns([2.5, 1.2])
        with left:
            st.markdown(f"### Achat #{purchase['id']}")
            st.caption(
                f"{format_datetime_fr(purchase['date'])} · "
                f"{purchase.get('supplier') or 'Fournisseur non précisé'}"
            )
            items = pd.DataFrame([
                {
                    "Produit": i["product_name"],
                    "Quantité": i["quantity"],
                    "Prix achat": i["unit_cost"],
                    "Total": i["total"],
                }
                for i in purchase["items"]
            ])
            st.dataframe(
                items, hide_index=True, width="stretch",
                column_config={
                    "Prix achat": st.column_config.NumberColumn(format="%.2f"),
                    "Total": st.column_config.NumberColumn(format="%.2f"),
                },
            )
            st.markdown(
                f"Total **{format_mad(purchase['total'])}** · "
                f"payé **{format_mad(purchase['paid'])}** · "
                f"reste **{format_mad(purchase['total'] - purchase['paid'])}**"
            )
            if purchase.get("note"):
                st.caption(f"Note : {purchase['note']}")
        with right:
            with st.popover("Annuler cet achat", use_container_width=True):
                st.warning(
                    "L'achat sera supprimé et les quantités seront retirées du stock. "
                    "Vérifiez que ces produits n'ont pas déjà été vendus."
                )
                if st.button("Confirmer l'annulation", type="primary",
                             use_container_width=True, key=f"del_purchase_{purchase['id']}"):
                    try:
                        delete_purchase(purchase["id"])
                        st.toast("Achat annulé, stock ajusté.", icon="↩️")
                        st.session_state.pop("purchases_table", None)
                        st.rerun()
                    except HanoutError as exc:
                        st.error(str(exc))


# --------------------------------------------------------------------------- dépenses
def _render_expenses() -> None:
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        with st.container(border=True):
            section("Nouvelle dépense", "Loyer, salaires, transport, électricité…")
            with st.form("expense_form", clear_on_submit=True):
                c1, c2 = st.columns([1.2, 1])
                with c1:
                    category = st.selectbox(
                        "Catégorie",
                        EXPENSE_CATEGORIES,
                        format_func=lambda c: f"{EXPENSE_ICONS.get(c, '📦')}  {c}",
                    )
                with c2:
                    amount = st.number_input("Montant (DH)", min_value=0.0, step=1.0,
                                             format="%.2f")
                description = st.text_input("Description", placeholder="Ex. Facture Lydec")
                c3, c2b = st.columns([1, 1])
                with c3:
                    expense_date = st.date_input("Date", value=date.today())
                with c2b:
                    method = st.selectbox("Moyen de paiement", PAYMENT_METHODS)
                submitted = st.form_submit_button(
                    "Enregistrer la dépense", type="primary", use_container_width=True,
                )
            if submitted:
                try:
                    add_expense(category, amount, description, method, expense_date)
                    st.toast(f"Dépense de {format_mad(amount)} enregistrée.", icon="✅")
                    st.rerun()
                except HanoutError as exc:
                    st.error(str(exc))

        with st.container(border=True):
            section("Où part votre argent ?", "30 derniers jours")
            start = (date.today() - timedelta(days=29)).isoformat() + " 00:00:00"
            end = date.today().isoformat() + " 23:59:59"
            breakdown = expense_breakdown_period(start, end)
            if breakdown:
                donut_chart(
                    [f"{EXPENSE_ICONS.get(b['category'], '📦')} {b['category']}" for b in breakdown],
                    [b["total"] for b in breakdown],
                    height=270,
                    center_text=format_mad(sum(b["total"] for b in breakdown), 0),
                )
                top = breakdown[0]
                st.caption(
                    f"Premier poste : {top['category']} ({format_mad(top['total'])})."
                )
            else:
                empty_state("🧾", "Aucune dépense", "Vos dépenses apparaîtront ici.")

    with right:
        st.markdown(
            """
            <div class="hf-card">
              <h3 style="margin:0 0 6px;font-size:1rem">Bon à savoir</h3>
              <p class="hf-note" style="margin:0 0 10px">
                Une dépense est une sortie d'argent liée au fonctionnement du commerce
                (loyer, salaire, électricité…). Un achat de marchandises n'est pas une
                dépense : il augmente votre stock et devient un coût seulement quand le
                produit est vendu.
              </p>
              <div class="hf-divider"></div>
              <p class="hf-note" style="margin:0">
                Saisir vos dépenses chaque semaine vous donne un bénéfice net fiable
                et permet à Hanout AI de vous conseiller utilement.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        history = list_expenses(limit=6)
        if history:
            section("Dernières dépenses", "Les 6 plus récentes")
            for exp in history:
                cols = st.columns([3.2, 1])
                with cols[0]:
                    st.markdown(
                        f"**{EXPENSE_ICONS.get(exp['category'], '📦')} {exp['category']}**  \n"
                        f"<span class='hf-note'>{exp.get('description') or '—'} · "
                        f"{format_date_fr(exp['date'])}</span>",
                        unsafe_allow_html=True,
                    )
                with cols[1]:
                    st.markdown(
                        f"<div style='text-align:right;font-weight:800'>"
                        f"{format_mad(exp['amount'])}</div>",
                        unsafe_allow_html=True,
                    )
                    if st.button("✕", key=f"quick_del_exp_{exp['id']}", help="Supprimer"):
                        delete_expense(exp["id"])
                        st.toast("Dépense supprimée.", icon="🗑️")
                        st.rerun()

    st.write("")
    section("Historique des dépenses", "Filtrez et supprimez une dépense")
    f1, f2 = st.columns([1.4, 1.6])
    with f1:
        preset = st.selectbox("Période", list(PERIOD_DAYS.keys()), index=1,
                              label_visibility="collapsed", key="exp_period")
    with f2:
        cat_filter = st.selectbox("Catégorie", ["Toutes"] + EXPENSE_CATEGORIES,
                                  label_visibility="collapsed", key="exp_filter")
    days = PERIOD_DAYS[preset]
    start = (date.today() - timedelta(days=days - 1)).isoformat() + " 00:00:00"
    end = date.today().isoformat() + " 23:59:59"
    expenses = list_expenses(start, end, cat_filter, limit=500)
    if not expenses:
        empty_state("🧾", "Aucune dépense sur la période", "Ajoutez une dépense ci-dessus.")
        return

    df = pd.DataFrame([
        {
            "Date": format_date_fr(e["date"]),
            "Catégorie": e["category"],
            "Description": e.get("description") or "—",
            "Montant (DH)": e["amount"],
            "Paiement": e["payment_method"],
        }
        for e in expenses
    ])
    event = st.dataframe(
        df, hide_index=True, width="stretch",
        height=min(400, 60 + len(df) * 35),
        on_select="rerun", selection_mode="single-row", key="expenses_table",
        column_config={"Montant (DH)": st.column_config.NumberColumn(format="%.2f")},
    )
    st.caption(
        f"{len(expenses)} dépense(s) · total {format_mad(sum(e['amount'] for e in expenses))}"
    )
    selected = []
    if event is not None and getattr(event, "selection", None):
        try:
            selected = list(event.selection.rows)
        except Exception:
            selected = list(event.selection.get("rows", []))
    if selected and selected[0] < len(expenses):
        exp = expenses[selected[0]]
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(
                    f"**{EXPENSE_ICONS.get(exp['category'], '📦')} {exp['description'] or exp['category']}**"
                )
                st.caption(
                    f"{exp['category']} · {format_date_fr(exp['date'])} · "
                    f"{exp['payment_method']} · {format_mad(exp['amount'])}"
                )
            with col2:
                with st.popover("Supprimer", use_container_width=True):
                    st.warning("Supprimer définitivement cette dépense ?")
                    if st.button("Confirmer", type="primary", use_container_width=True,
                                 key=f"del_exp_{exp['id']}"):
                        delete_expense(exp["id"])
                        st.toast("Dépense supprimée.", icon="🗑️")
                        st.session_state.pop("expenses_table", None)
                        st.rerun()

    with st.expander("📤 Exporter les dépenses (CSV)"):
        st.download_button(
            "Télécharger les dépenses",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="hanoutflow_depenses.csv", mime="text/csv",
            icon=":material/download:",
        )


def render() -> None:
    if "tab" in st.session_state:
        st.session_state["purchases_view"] = st.session_state.pop("tab")
    if st.session_state.pop("reset_purchase_form", False):
        st.session_state["purchase_cart"] = []
        for key in (
            "pur_supplier", "pur_paid", "pur_note", "pur_paid_full", "pur_qty",
            "pur_cost", "pur_product", "pur_date",
        ):
            st.session_state.pop(key, None)

    days = 30
    start = (date.today() - timedelta(days=days - 1)).isoformat() + " 00:00:00"
    end = date.today().isoformat() + " 23:59:59"
    metrics = period_metrics(start, end)
    stock = stock_stats()

    page_header(
        "Achats & dépenses",
        "Suivez vos approvisionnements et toutes les sorties d'argent.",
        overline="Gestion financière",
        right=f"Sorties de caisse (30 j)<br>"
              f"<b style='color:#14231F;font-size:1.05rem'>"
              f"{format_mad(metrics['purchases'] + metrics['expenses'])}</b>",
    )

    kpi_grid([
        {"label": "Achats de marchandises", "value": format_mad(metrics["purchases"], 0),
         "icon": "bag", "tone": "blue", "hint": "30 derniers jours"},
        {"label": "Dépenses", "value": format_mad(metrics["expenses"], 0),
         "icon": "receipt", "tone": "red", "hint": "30 derniers jours"},
        {"label": "Sorties totales", "value": format_mad(
            metrics["purchases"] + metrics["expenses"], 0),
         "icon": "wallet", "tone": "gold", "hint": "achats + dépenses"},
        {"label": "Bénéfice net", "value": format_mad(metrics["net_profit"], 0),
         "icon": "trend", "tone": "green", "hint": "après charges, 30 jours"},
    ])

    last_purchase = st.session_state.pop("last_purchase_id", None)
    if last_purchase:
        st.success(f"Achat #{last_purchase} enregistré, le stock a été mis à jour.", icon="✅")

    view = st.segmented_control(
        "Vue", ["Achats", "Dépenses"], default="Achats",
        label_visibility="collapsed", key="purchases_view",
    )
    st.write("")
    if view == "Dépenses":
        _render_expenses()
    else:
        products = list_products()
        _render_purchase_form(products)
        st.write("")
        section("Historique des achats", "Sélectionnez un achat pour voir le détail")
        _render_purchases_history()
