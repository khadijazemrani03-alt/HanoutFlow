"""Page Paramètres : commerce, IA, sauvegarde et données."""

from __future__ import annotations

import streamlit as st

from hanoutflow import __version__
from hanoutflow.ai import test_llm
from hanoutflow.components import page_header, section
from hanoutflow.db import (
    DB_PATH, backup_bytes, get_settings, reset_business_data, set_settings, table_counts,
)
from hanoutflow.formatting import format_datetime_fr, format_number
from hanoutflow.state import go


def _clear_session() -> None:
    for key in (
        "cart", "purchase_cart", "last_sale_id", "last_purchase_id", "ai_messages",
        "selected_client_id", "quick_products", "ai_last_error", "ai_answer_count",
    ):
        st.session_state.pop(key, None)
    for key in [k for k in st.session_state.keys() if k.startswith("cart_qty_")]:
        st.session_state.pop(key, None)


def _shop_form(settings: dict) -> None:
    with st.container(border=True):
        section("Mon commerce", "Ces informations apparaissent sur vos tickets")
        with st.form("shop_form"):
            c1, c2 = st.columns(2)
            with c1:
                shop_name = st.text_input("Nom du commerce", value=settings.get("shop_name", ""))
                owner = st.text_input("Nom du commerçant", value=settings.get("owner_name", ""))
                phone = st.text_input("Téléphone", value=settings.get("phone", ""))
            with c2:
                city = st.text_input("Ville", value=settings.get("city", ""))
                address = st.text_area("Adresse", value=settings.get("address", ""), height=80)
            submitted = st.form_submit_button(
                "Enregistrer les informations", type="primary", use_container_width=True,
            )
        if submitted:
            if not shop_name.strip():
                st.error("Le nom du commerce est obligatoire.")
            else:
                set_settings({
                    "shop_name": shop_name.strip(),
                    "owner_name": owner.strip(),
                    "phone": phone.strip(),
                    "city": city.strip(),
                    "address": address.strip(),
                })
                st.toast("Informations du commerce enregistrées.", icon="✅")
                st.rerun()


def _ai_form(settings: dict) -> None:
    with st.container(border=True):
        section("Hanout AI", "Connexion optionnelle à une IA avancée")
        st.caption(
            "Sans clé API, Hanout AI utilise son moteur d'analyse local : toutes les "
            "réponses sont calculées sur votre appareil. Avec une clé, les réponses sont "
            "générées par le fournisseur choisi (compatible OpenAI)."
        )
        with st.form("ai_form"):
            base_url = st.text_input(
                "URL de l'API", value=settings.get("ai_base_url", "https://api.openai.com/v1"),
                help="Ex. https://api.openai.com/v1, https://api.groq.com/openai/v1, "
                     "http://localhost:11434/v1 (Ollama).",
            )
            model = st.text_input("Modèle", value=settings.get("ai_model", "gpt-4o-mini"),
                                  help="Ex. gpt-4o-mini, llama-3.1-70b-versatile…")
            api_key = st.text_input(
                "Clé API", value=settings.get("ai_api_key", ""), type="password",
                help="Stockée uniquement dans la base locale de votre application.",
            )
            submitted = st.form_submit_button(
                "Enregistrer la configuration", type="primary", use_container_width=True,
            )
        if submitted:
            set_settings({
                "ai_base_url": base_url.strip() or "https://api.openai.com/v1",
                "ai_model": model.strip() or "gpt-4o-mini",
                "ai_api_key": api_key.strip(),
            })
            st.toast("Configuration Hanout AI enregistrée.", icon="✅")
            st.rerun()

        t1, t2 = st.columns(2)
        with t1:
            if st.button("Tester la connexion", icon=":material/wifi_tethering:",
                         use_container_width=True):
                if not (settings.get("ai_api_key") or "").strip():
                    st.warning("Ajoutez et enregistrez d'abord une clé API.")
                else:
                    with st.spinner("Test de connexion…"):
                        ok, message = test_llm(settings)
                    if ok:
                        st.success("Connexion réussie à l'IA distante.", icon="✅")
                        st.caption(message)
                    else:
                        st.error(f"Échec du test : {message}")
        with t2:
            if st.button("Ouvrir Hanout AI", icon=":material/auto_awesome:",
                         use_container_width=True):
                go("assistant")


def _data_section() -> None:
    counts = table_counts()
    with st.container(border=True):
        section("Mes données", "Sauvegarde et réinitialisation")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"**{format_number(counts['products'])}**\n\nproduits")
        with c2:
            st.markdown(f"**{format_number(counts['sales'])}**\n\nventes")
        with c3:
            st.markdown(f"**{format_number(counts['clients'])}**\n\nclients")
        with c4:
            st.markdown(f"**{format_number(counts['expenses'])}**\n\ndépenses")

        st.markdown('<div class="hf-divider"></div>', unsafe_allow_html=True)
        b1, b2 = st.columns([1.2, 1])
        with b1:
            st.download_button(
                "Télécharger",
                data=backup_bytes(),
                file_name=f"hanoutflow_sauvegarde_{DB_PATH.stem}.db",
                mime="application/octet-stream",
                icon=":material/download:",
                use_container_width=True,
            )
            st.caption(
                "Sauvegardez régulièrement ce fichier. Pour restaurer, remplacez le fichier "
                f"`{DB_PATH.name}` dans le dossier `data`."
            )
        with b2:
            st.caption(f"Base locale : `{DB_PATH}`")
            st.caption("Aucune donnée n'est envoyée sur internet (hors IA avancée activée).")

        st.markdown('<div class="hf-divider"></div>', unsafe_allow_html=True)
        st.markdown("**Zone sensible** — ces actions effacent des données définitivement.")
        z1, z2 = st.columns(2)
        with z1:
            with st.popover("Recharger la démo", use_container_width=True):
                st.warning(
                    "Toutes vos données actuelles seront remplacées par un historique de "
                    "démonstration sur 75 jours. Cette action est irréversible."
                )
                if st.button("Confirmer le rechargement", type="primary",
                             use_container_width=True):
                    reset_business_data(seed_after=True)
                    _clear_session()
                    st.toast("Données de démonstration rechargées.", icon="✅")
                    st.rerun()
        with z2:
            with st.popover("Repartir de zéro", use_container_width=True):
                st.warning(
                    "Tous les produits, ventes, achats, dépenses, clients et crédits seront "
                    "supprimés. Les paramètres du commerce seront conservés."
                )
                if st.button("Tout effacer", type="primary", use_container_width=True):
                    reset_business_data(seed_after=False)
                    _clear_session()
                    st.toast("Toutes les données ont été effacées.", icon="🗑️")
                    st.rerun()


def render() -> None:
    settings = get_settings()
    page_header(
        "Paramètres",
        "Personnalisez HanoutFlow et gérez vos données.",
        overline="Configuration",
        right=f"Version {__version__}",
    )

    left, right = st.columns(2, gap="medium")
    with left:
        _shop_form(settings)
    with right:
        _ai_form(settings)

    st.write("")
    _data_section()

    st.write("")
    with st.container(border=True):
        section("À propos de HanoutFlow", "Gestion simple pour les petits commerces marocains")
        st.markdown(
            "HanoutFlow est conçu pour les hanouts, supérettes et shops de quartier. "
            "Toutes les données sont enregistrées localement dans une base SQLite, "
            "sans compte ni abonnement.\n\n"
            "**Fonctions :** tableau de bord, stock, caisse, achats, dépenses, crédits "
            "clients (kredi), statistiques et assistant Hanout AI.\n\n"
            "**Devise :** dirham marocain (DH) · **Langue :** français · "
            f"**Fiche créée le :** {format_datetime_fr(settings.get('created_at'))}"
        )
