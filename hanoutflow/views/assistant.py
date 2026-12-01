"""Page Hanout AI : briefing, note de santé et conversation avec l'assistant."""

from __future__ import annotations

import html

import streamlit as st

from hanoutflow.ai import answer_question, ask_llm, generate_insights
from hanoutflow.analytics import business_snapshot, health_score
from hanoutflow.components import empty_state, hero, section
from hanoutflow.db import get_settings
from hanoutflow.formatting import format_number
from hanoutflow.state import go

EXAMPLES = [
    ("💰", "Quel est mon bénéfice ce mois-ci ?"),
    ("📦", "Quels produits dois-je commander ?"),
    ("💳", "Qui me doit de l'argent ?"),
    ("📈", "Comment augmenter mes ventes ?"),
    ("🧾", "Où part mon argent ?"),
    ("🐌", "Quels produits ne se vendent pas ?"),
]

PAGE_FOR_INSIGHT = {
    "stock": "stock", "credits": "credits", "achats": "achats", "stats": "stats",
}


def _welcome(shop_name: str) -> dict:
    return {
        "role": "assistant",
        "content": (
            f"### Salam ! Je suis Hanout AI 👋\n\n"
            f"Je connais les chiffres de **{shop_name}** et je suis là pour vous aider à "
            "y voir plus clair : ventes, bénéfices, stock, crédits et dépenses.\n\n"
            "Posez-moi une question simple, par exemple : *« Combien j'ai vendu aujourd'hui ? »* "
            "ou *« Quels produits dois-je commander ? »*."
        ),
    }


def _handle_question(question: str) -> None:
    messages = st.session_state.setdefault("ai_messages", [])
    messages.append({"role": "user", "content": question})
    snapshot = business_snapshot(30)
    settings = get_settings()
    answer = None
    error = None
    if (settings.get("ai_api_key") or "").strip():
        with st.spinner("Hanout AI analyse votre commerce…"):
            answer, error = ask_llm(question, messages[:-1], snapshot, settings)
    if not answer:
        answer = answer_question(question, snapshot)
    messages.append({"role": "assistant", "content": answer})
    st.session_state["ai_last_error"] = error
    st.session_state["ai_answer_count"] = st.session_state.get("ai_answer_count", 0) + 1


def _render_score() -> None:
    health = health_score(30)
    score = health["score"]
    color = {"good": "#0E6B4F", "warning": "#E9A23B", "critical": "#C4553B"}[health["tone"]]
    st.markdown(
        f"""
        <div class="hf-score-card">
          <div class="hf-ring" style="--p:{score}; --size:132px; --ring-color:{color}">
            <div class="hf-ring-inner"><b>{int(score)}</b><span>/ 100</span></div>
          </div>
          <div class="hf-score-text">
            <div class="hf-eyebrow">Santé du commerce</div>
            <h3>{health['label']}</h3>
            <p>Calculée sur vos ventes, marges, stock, crédits et charges des 30 derniers jours.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("Comment cette note est-elle calculée ?", expanded=False):
        for comp in health["components"]:
            value = comp["value"]
            st.markdown(
                f"**{comp['label']}** — {format_number(value)}{comp['unit'] if comp['unit'] != '%' else ' %'}"
                f" · {comp['points']:.0f}/{comp['max']} points"
            )
            st.progress(min(1.0, comp["points"] / comp["max"]), text=comp["hint"])


def _render_briefing(snapshot: dict) -> None:
    insights = generate_insights(snapshot, limit=3)
    with st.container(border=True):
        section("Briefing du jour", "Les 3 points les plus importants")
        if not insights:
            empty_state("✨", "Tout va bien", "Aucune alerte particulière aujourd'hui.")
            return
        for insight in insights:
            cols = st.columns([4.4, 1])
            with cols[0]:
                st.markdown(
                    f"""
                    <div class="hf-list-row" style="border-bottom:none;padding:6px 0">
                      <div class="hf-avatar {'red' if insight['severity'] in ('critical','warning') else 'gold'}">
                        {insight['icon']}</div>
                      <div class="hf-list-main">
                        <b>{html.escape(insight['title'])}</b>
                        <span>{html.escape(insight['detail'])}</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with cols[1]:
                target = PAGE_FOR_INSIGHT.get(insight.get("page", ""), "")
                if st.button("Voir", key=f"insight_{insight['title'][:20]}_{target}",
                             use_container_width=True):
                    go(target or "assistant")


def render() -> None:
    settings = get_settings()
    snapshot = business_snapshot(30)
    shop_name = settings.get("shop_name", "votre commerce")
    has_llm = bool((settings.get("ai_api_key") or "").strip())
    model = settings.get("ai_model", "gpt-4o-mini")

    hero(
        eyebrow="Assistant intelligent",
        title="Hanout AI",
        subtitle=(
            "Votre copilote de gestion : posez une question, obtenez une réponse claire "
            "basée sur vos vrais chiffres."
        ),
        chips=[
            "🔒 Analyse privée" if not has_llm else f"🤖 IA connectée · {model}",
            "📊 Données en temps réel",
            f"🏪 {shop_name}",
        ],
        variant="ai",
    )

    if "ai_messages" not in st.session_state:
        st.session_state["ai_messages"] = [_welcome(shop_name)]

    top_left, top_right = st.columns([1, 1.55], gap="medium")
    with top_left:
        _render_score()
    with top_right:
        _render_briefing(snapshot)

    st.write("")
    section("Discuter avec Hanout AI", "Réponses basées sur les 30 derniers jours")

    if st.session_state.pop("pending_ai_question", None):
        question = st.session_state.pop("pending_ai_question_text", None)
        if question:
            _handle_question(question)
            st.rerun()

    if len(st.session_state["ai_messages"]) <= 1:
        st.markdown(
            "<div class='hf-note' style='margin-bottom:8px'>Quelques questions pour commencer :</div>",
            unsafe_allow_html=True,
        )
        cols = st.columns(3)
        for idx, (emoji, question) in enumerate(EXAMPLES):
            with cols[idx % 3]:
                if st.button(f"{emoji} {question}", key=f"example_{idx}",
                             use_container_width=True):
                    st.session_state["pending_ai_question"] = True
                    st.session_state["pending_ai_question_text"] = question
                    st.rerun()

    chat_box = st.container(height=470, border=True)
    with chat_box:
        for message in st.session_state["ai_messages"]:
            role = message.get("role", "assistant")
            avatar = "✨" if role == "assistant" else "🧑"
            with st.chat_message(role, avatar=avatar):
                st.markdown(message.get("content", ""))

    if st.session_state.get("ai_last_error"):
        st.caption(
            f"ℹ️ Réponse générée localement — IA distante indisponible : "
            f"{st.session_state['ai_last_error']}"
        )

    prompt = st.chat_input(
        "Posez votre question… (ex. Combien ai-je gagné cette semaine ?)",
        key="ai_chat_input",
    )
    if prompt:
        question = prompt.strip()
        if question:
            _handle_question(question)
            st.rerun()

    bar_left, bar_right = st.columns([3.2, 1])
    with bar_left:
        if has_llm:
            st.caption(
                "🤖 Mode IA avancée activé. Vos chiffres sont envoyés au fournisseur "
                "configuré pour générer la réponse."
            )
        else:
            st.caption(
                "🔒 Mode local : vos données ne quittent pas votre appareil. "
                "Pour des réponses conversationnelles avancées, configurez une clé API "
                "dans les paramètres."
            )
    with bar_right:
        if st.button("Effacer la conversation", icon=":material/delete_sweep:",
                     use_container_width=True):
            st.session_state["ai_messages"] = [_welcome(shop_name)]
            st.session_state["ai_last_error"] = None
            st.rerun()

    st.write("")
    with st.expander("⚙️ Configurer l'IA avancée (optionnel)"):
        st.markdown(
            "Hanout AI fonctionne **sans internet** grâce à son moteur d'analyse local. "
            "Vous pouvez aussi connecter une API compatible OpenAI (OpenAI, Groq, Mistral, "
            "Ollama local…) pour des réponses plus conversationnelles."
        )
        key_status = "configurée" if has_llm else "non configurée"
        st.caption(f"Clé API : {key_status} · Modèle : {model}")
        if st.button("Ouvrir les paramètres", icon=":material/settings:"):
            go("parametres")
