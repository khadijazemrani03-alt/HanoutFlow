"""Page Crédits clients (kredi) : soldes, remboursements et historique."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from hanoutflow.components import (
    empty_state, kpi_grid, page_header, section,
)
from hanoutflow.formatting import (
    format_date_fr, format_datetime_fr, format_mad, format_number,
)
from hanoutflow.repo import (
    HanoutError, add_client_payment, client_transactions, create_client,
    credit_summary, delete_client, get_client, list_clients, update_client,
)


@st.dialog("Nouveau client", width="small")
def _new_client_dialog() -> None:
    name = st.text_input("Nom complet *", placeholder="Ex. Youssef Benali")
    phone = st.text_input("Téléphone", placeholder="06 00 00 00 00")
    note = st.text_area("Note", placeholder="Ex. voisin, paie le vendredi")
    if st.button("Créer le client", type="primary", use_container_width=True):
        try:
            create_client(name, phone, note)
            st.toast(f"Client « {name.strip()} » créé.", icon="✅")
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


@st.dialog("Modifier le client", width="small")
def _edit_client_dialog(client: dict) -> None:
    name = st.text_input("Nom complet *", value=client["name"])
    phone = st.text_input("Téléphone", value=client.get("phone") or "")
    note = st.text_area("Note", value=client.get("note") or "")
    if st.button("Enregistrer", type="primary", use_container_width=True):
        try:
            update_client(client["id"], name, phone, note)
            st.toast("Client mis à jour.", icon="✅")
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


@st.dialog("Encaisser un remboursement", width="small")
def _payment_dialog(client: dict) -> None:
    balance = round(float(client["balance"]), 2)
    st.markdown(f"**{client['name']}** doit **{format_mad(balance)}**.")
    amount = st.number_input(
        "Montant reçu (DH)", min_value=0.01, max_value=float(balance),
        value=float(min(balance, 100)), step=1.0, format="%.2f",
    )
    note = st.text_input("Note", placeholder="Ex. remboursement partiel")
    when = st.date_input("Date", value=date.today())
    if st.button("Enregistrer le remboursement", type="primary", use_container_width=True):
        try:
            result = add_client_payment(client["id"], amount, note, when)
            st.toast(
                f"{format_mad(result['amount'])} encaissés · reste "
                f"{format_mad(result['remaining'])}",
                icon="✅",
            )
            st.rerun()
        except HanoutError as exc:
            st.error(str(exc))


def _render_client_detail(client: dict) -> None:
    balance = float(client["balance"])
    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px">
              <div>
                <h3 style="margin:0 0 2px;font-size:1.15rem">{client['name']}</h3>
                <p class="hf-note" style="margin:0">📞 {client.get('phone') or 'Téléphone non renseigné'}</p>
              </div>
              <div style="text-align:right">
                <div class="hf-note">Solde dû</div>
                <div style="font-size:1.5rem;font-weight:800;letter-spacing:-.03em;
                     color:{'#C4553B' if balance > 0 else '#0E6B4F'}">{format_mad(balance)}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if client.get("note"):
            st.caption(f"Note : {client['note']}")
        st.write("")
        b1, b2, b3 = st.columns([1.3, 1, 1])
        with b1:
            if st.button("Encaisser un remboursement", type="primary",
                         icon=":material/payments:", use_container_width=True,
                         disabled=balance <= 0):
                _payment_dialog(client)
        with b2:
            if st.button("Modifier", icon=":material/edit:", use_container_width=True):
                _edit_client_dialog(client)
        with b3:
            with st.popover("Supprimer", use_container_width=True):
                st.warning(
                    "Un client ne peut être supprimé que s'il n'a plus de dette et "
                    "aucune vente enregistrée. Sinon, son historique est conservé."
                )
                if st.button("Confirmer la suppression", type="primary",
                             use_container_width=True):
                    try:
                        delete_client(client["id"])
                        st.toast("Client supprimé.", icon="🗑️")
                        st.session_state.pop("clients_table", None)
                        st.rerun()
                    except HanoutError as exc:
                        st.error(str(exc))

        st.markdown('<div class="hf-divider"></div>', unsafe_allow_html=True)
        transactions = client_transactions(client["id"], limit=100)
        if transactions:
            df = pd.DataFrame([
                {
                    "Date": format_datetime_fr(tx["date"]),
                    "Opération": "Crédit accordé" if tx["type"] == "credit" else "Remboursement",
                    "Montant (DH)": round(tx["amount"], 2),
                    "Vente": f"#{tx['sale_id']}" if tx["sale_id"] else "—",
                    "Note": tx.get("note") or "",
                }
                for tx in transactions
            ])
            st.dataframe(
                df, hide_index=True, width="stretch",
                height=min(320, 60 + len(df) * 35),
                column_config={
                    "Montant (DH)": st.column_config.NumberColumn(
                        format="%.2f", help="Positif = dette, négatif = remboursement"
                    ),
                },
            )
            total_credit = sum(tx["amount"] for tx in transactions if tx["amount"] > 0)
            total_paid = -sum(tx["amount"] for tx in transactions if tx["amount"] < 0)
            st.caption(
                f"Total crédit accordé : {format_mad(total_credit)} · "
                f"total remboursé : {format_mad(total_paid)}"
            )
        else:
            empty_state("💳", "Aucune opération", "Les crédits et remboursements apparaîtront ici.")


def render() -> None:
    today = date.today()
    start = (today - timedelta(days=29)).isoformat() + " 00:00:00"
    end = today.isoformat() + " 23:59:59"
    summary = credit_summary(start, end)

    page_header(
        "Crédits clients",
        "Le kredi, sans oublis : sachez qui vous doit quoi et encaissez vos remboursements.",
        overline="Créances clients",
        right=f"Total dû<br><b style='color:#C4553B;font-size:1.05rem'>"
              f"{format_mad(summary['outstanding'])}</b>",
    )

    kpi_grid([
        {"label": "Encours total", "value": format_mad(summary["outstanding"], 0),
         "icon": "credit", "tone": "red", "hint": "argent à récupérer"},
        {"label": "Clients débiteurs", "value": format_number(summary["debtors"]),
         "icon": "users", "tone": "gold", "hint": "avec un solde à régler"},
        {"label": "Remboursements (30 j)", "value": format_mad(summary["repaid"], 0),
         "icon": "wallet", "tone": "green", "hint": "déjà encaissés"},
        {"label": "Nouveaux crédits (30 j)", "value": format_mad(summary["new_credit"], 0),
         "icon": "receipt", "tone": "blue", "hint": "accordés récemment"},
    ])

    top = st.columns([3, 1])
    with top[0]:
        st.caption(
            "Astuce : notez chaque remboursement dès qu'il est reçu. "
            "Le solde se met à jour automatiquement."
        )
    with top[1]:
        if st.button("Nouveau client", icon=":material/person_add:", type="primary",
                     use_container_width=True):
            _new_client_dialog()

    st.write("")
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        search = st.text_input(
            "Rechercher un client", placeholder="Nom ou téléphone…",
            label_visibility="collapsed", key="client_search",
        )
        clients = list_clients(search=search or None)
        if not clients:
            empty_state("👥", "Aucun client", "Ajoutez un client pour suivre ses crédits.")
        else:
            df = pd.DataFrame([
                {
                    "Client": c["name"],
                    "Téléphone": c.get("phone") or "—",
                    "Solde dû (DH)": c["balance"],
                    "Dernier mouvement": format_date_fr(c["last_tx"]) if c["last_tx"] else "—",
                    "Remb. (DH)": 0,
                }
                for c in clients
            ])
            event = st.dataframe(
                df, hide_index=True, width="stretch",
                height=min(480, 60 + len(df) * 35),
                on_select="rerun", selection_mode="single-row", key="clients_table",
                column_config={
                    "Solde dû (DH)": st.column_config.NumberColumn(format="%.2f"),
                    "Remb. (DH)": None,
                },
                column_order=["Client", "Téléphone", "Solde dû (DH)", "Dernier mouvement"],
            )
            selected = []
            if event is not None and getattr(event, "selection", None):
                try:
                    selected = list(event.selection.rows)
                except Exception:
                    selected = list(event.selection.get("rows", []))
            if selected and selected[0] < len(clients):
                st.session_state["selected_client_id"] = clients[selected[0]]["id"]
            st.caption(
                f"{len(clients)} client(s) · "
                f"{format_mad(sum(c['balance'] for c in clients))} de crédits en cours"
            )

    with right:
        client_id = st.session_state.get("selected_client_id")
        client = get_client(client_id) if client_id else None
        if client:
            _render_client_detail(client)
        else:
            debtors = [c for c in clients if c["balance"] > 0][:5]
            with st.container(border=True):
                section("Qui me doit de l'argent ?", "Sélectionnez un client dans la liste")
                if debtors:
                    for c in debtors:
                        cols = st.columns([2.4, 1])
                        with cols[0]:
                            st.markdown(f"**{c['name']}**")
                            st.caption(c.get("phone") or "—")
                        with cols[1]:
                            st.markdown(
                                f"<div style='text-align:right;font-weight:800;color:#C4553B'>"
                                f"{format_mad(c['balance'])}</div>",
                                unsafe_allow_html=True,
                            )
                else:
                    empty_state("✅", "Aucun crédit en cours",
                                "Tous vos clients sont à jour.")
                st.caption("Sélectionnez une ligne du tableau pour voir le détail et encaisser.")
