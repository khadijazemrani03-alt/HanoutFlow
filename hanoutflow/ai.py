"""Hanout AI : moteur d'analyse local + connexion optionnelle à une IA distante."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime

import requests

from hanoutflow.formatting import format_mad, format_number, format_pct

SEVERITY_ORDER = {"critical": 0, "warning": 1, "good": 2, "info": 3}


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", text)


def _bool_has(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def generate_insights(snapshot: dict, limit: int | None = None) -> list[dict]:
    """Analyse les données et produit des constats hiérarchisés."""
    insights: list[dict] = []
    stock = snapshot["stock"]
    credits = snapshot["credits"]
    period = snapshot["periode"]
    evolution = snapshot.get("evolution", {})
    low = snapshot.get("stock_faible", [])
    revenue = period["revenue"] or 0

    out_count = stock.get("out_of_stock", 0)
    if out_count > 0:
        names = [p["nom"] for p in low if p["stock"] <= 0][:3]
        insights.append({
            "severity": "critical",
            "icon": "🚨",
            "title": f"{out_count} produit{'s' if out_count > 1 else ''} en rupture de stock",
            "detail": "Rupture : " + ", ".join(names) + ". Chaque rupture fait perdre des ventes."
            if names else "Des produits sont épuisés et ne peuvent plus être vendus.",
            "action": "Réapprovisionner dès aujourd'hui",
            "page": "stock",
        })
    low_count = len([p for p in low if p["stock"] > 0])
    if low_count:
        insights.append({
            "severity": "warning",
            "icon": "📦",
            "title": f"{low_count} produit{'s' if low_count > 1 else ''} sous le seuil d'alerte",
            "detail": "À surveiller : " + ", ".join(p["nom"] for p in low[:3]) + ".",
            "action": "Préparer une commande de réassort",
            "page": "stock",
        })

    margin = period["gross_margin_pct"]
    if margin < 12:
        insights.append({
            "severity": "warning",
            "icon": "📉",
            "title": f"Marge brute faible : {format_pct(margin)}",
            "detail": "Votre marge brute est inférieure à 12 %. Vérifiez vos prix de vente "
                      "et négociez vos achats.",
            "action": "Revoir les prix et les achats",
            "page": "stats",
        })
    elif margin >= 20:
        insights.append({
            "severity": "good",
            "icon": "✅",
            "title": f"Bonne marge brute : {format_pct(margin)}",
            "detail": f"Vous gardez {format_mad(period['gross_profit'])} de marge brute "
                      f"sur {format_mad(revenue)} de ventes.",
            "action": "Continuer à privilégier les produits rentables",
            "page": "stats",
        })

    growth = evolution.get("revenue")
    if growth is not None:
        if growth <= -10:
            insights.append({
                "severity": "warning",
                "icon": "📊",
                "title": f"Ventes en baisse de {abs(growth):.1f} %",
                "detail": "Le chiffre d'affaires des 30 derniers jours est inférieur à la "
                          "période précédente. Relancez les clients et mettez en avant vos "
                          "produits phares.",
                "action": "Analyser les produits et relancer les clients",
                "page": "stats",
            })
        elif growth >= 8:
            insights.append({
                "severity": "good",
                "icon": "🚀",
                "title": f"Ventes en hausse de {growth:.1f} %",
                "detail": f"Le chiffre d'affaires atteint {format_mad(revenue)} sur 30 jours. "
                          "Profitez-en pour renforcer le stock des produits qui marchent.",
                "action": "Renforcer le stock des best-sellers",
                "page": "stats",
            })

    if revenue > 0:
        credit_ratio = credits["encours"] / revenue * 100
        if credit_ratio > 15:
            top = credits["principaux_debiteurs"][:2]
            names = ", ".join(f"{d['nom']} ({format_mad(d['solde'])})" for d in top)
            insights.append({
                "severity": "warning",
                "icon": "💳",
                "title": f"{format_mad(credits['encours'])} en attente de remboursement",
                "detail": f"Les crédits représentent {credit_ratio:.0f} % de votre chiffre "
                          f"d'affaires mensuel. {names}.",
                "action": "Encaisser les remboursements",
                "page": "credits",
            })
        elif credits["encours"] > 0:
            insights.append({
                "severity": "info",
                "icon": "💳",
                "title": f"{format_mad(credits['encours'])} de crédits en cours",
                "detail": f"{credits['clients_debiteurs']} client(s) ont un solde à régler. "
                          "Un rappel amical évite les oublis.",
                "action": "Voir les soldes clients",
                "page": "credits",
            })

    expense_ratio = period["expenses"] / revenue * 100 if revenue else 0
    if expense_ratio > 20 and snapshot.get("depenses"):
        top_exp = snapshot["depenses"][0]
        insights.append({
            "severity": "warning",
            "icon": "🧾",
            "title": f"Charges élevées : {expense_ratio:.0f} % du CA",
            "detail": f"La première dépense est « {top_exp['categorie']} » "
                      f"({format_mad(top_exp['montant'])} sur 30 jours).",
            "action": "Passer en revue les dépenses",
            "page": "achats",
        })

    if snapshot.get("top_produits"):
        top = snapshot["top_produits"][0]
        insights.append({
            "severity": "info",
            "icon": "⭐",
            "title": f"Produit vedette : {top['nom']}",
            "detail": f"{format_mad(top['ca'])} de ventes et {format_mad(top['marge'])} de "
                      f"marge sur 30 jours ({top['part']:.0f} % du CA).",
            "action": "Ne jamais tomber en rupture sur ce produit",
            "page": "stats",
        })

    if snapshot.get("produits_lents"):
        slow = snapshot["produits_lents"]
        capital = sum(p["valeur"] for p in slow)
        if capital >= 200:
            insights.append({
                "severity": "warning",
                "icon": "🐌",
                "title": f"{format_mad(capital)} immobilisés dans des produits lents",
                "detail": "Aucune vente sur 30 jours pour : "
                          + ", ".join(p["nom"] for p in slow[:3])
                          + ". Cet argent dort sur vos étagères.",
                "action": "Faire une promotion ou arrêter le réapprovisionnement",
                "page": "stats",
            })

    insights.sort(key=lambda i: SEVERITY_ORDER.get(i["severity"], 9))
    return insights[:limit] if limit else insights


def _conseils(snapshot: dict) -> list[str]:
    conseils = []
    stock = snapshot["stock"]
    period = snapshot["periode"]
    credits = snapshot["credits"]
    if stock["out_of_stock"]:
        conseils.append(
            f"Réapprovisionnez en priorité vos {stock['out_of_stock']} produit(s) en rupture : "
            "ce sont des ventes perdues chaque jour."
        )
    if snapshot.get("produits_lents"):
        capital = sum(p["valeur"] for p in snapshot["produits_lents"])
        conseils.append(
            f"Libérez les {format_mad(capital)} immobilisés dans les produits sans rotation : "
            "promotion, lot avec un produit populaire, ou arrêt de la commande."
        )
    if credits["encours"] > 0 and period["revenue"]:
        ratio = credits["encours"] / period["revenue"] * 100
        if ratio > 10:
            conseils.append(
                f"Vos crédits clients représentent {ratio:.0f} % du CA mensuel. Fixez une "
                "limite par client et demandez un remboursement hebdomadaire."
            )
    if period["gross_margin_pct"] < 18:
        conseils.append(
            "Travaillez votre marge : négociez les prix d'achat, mettez en avant les produits "
            "à forte marge (confiserie, boissons) et évitez les remises non nécessaires."
        )
    if period["expenses"] and period["revenue"]:
        ratio = period["expenses"] / period["revenue"] * 100
        if ratio > 15:
            conseils.append(
                f"Vos charges pèsent {ratio:.0f} % du CA. Vérifiez les abonnements, la "
                "consommation électrique et regroupez les livraisons."
            )
    if period["avg_basket"] > 0:
        conseils.append(
            f"Votre panier moyen est de {format_mad(period['avg_basket'])}. Proposez un "
            "produit complémentaire (boisson, bonbon, recharge) à chaque passage en caisse."
        )
    if not conseils:
        conseils.append("Votre gestion est saine : continuez à saisir vos ventes chaque jour.")
    return conseils[:5]


def _sales_answer(s: dict) -> str:
    t = s["aujourdhui"]
    p = s["periode"]
    prev = s["periode_precedente"]
    evolution = s.get("evolution", {}).get("revenue")
    lines = [
        "### Vos ventes",
        "",
        f"**Aujourd'hui :** {format_mad(t['revenue'])} pour {t['sales_count']} vente(s), "
        f"soit un panier moyen de {format_mad(t['avg_basket'])}.",
        "",
        f"**Sur {s['periode_jours']} jours :** {format_mad(p['revenue'])} de chiffre d'affaires, "
        f"{p['sales_count']} ventes et {format_number(p['items_sold'])} articles vendus.",
    ]
    if evolution is not None:
        sens = "en hausse" if evolution >= 0 else "en baisse"
        lines.append(
            f"**Tendance :** {format_pct(abs(evolution))} {sens} par rapport aux "
            f"{s['periode_jours']} jours précédents ({format_mad(prev['revenue'])})."
        )
    best = max(s["serie_14_jours"], key=lambda x: x["ventes"]) if s["serie_14_jours"] else None
    if best and best["ventes"] > 0:
        lines += ["", f"📅 **Meilleure journée récente :** {best['jour']} avec "
                      f"{format_mad(best['ventes'])}."]
    if evolution is not None and evolution < -10:
        lines += ["", "**Que faire ?**", "- Relancez vos clients habituels, surtout ceux qui "
                  "achètent à crédit.", "- Mettez en avant les produits les plus vendus.",
                  "- Vérifiez qu'aucune rupture ne vous fait perdre des ventes."]
    return "\n".join(lines)


def _profit_answer(s: dict) -> str:
    p = s["periode"]
    prev = s["periode_precedente"]
    evolution = s.get("evolution", {}).get("net_profit")
    lines = [
        "### Votre bénéfice",
        "",
        f"- Chiffre d'affaires : **{format_mad(p['revenue'])}**",
        f"- Coût des marchandises vendues : {format_mad(p['revenue'] - p['gross_profit'])}",
        f"- **Marge brute : {format_mad(p['gross_profit'])}** ({format_pct(p['gross_margin_pct'])})",
        f"- Dépenses : -{format_mad(p['expenses'])}",
        f"- **Bénéfice net estimé : {format_mad(p['net_profit'])}** ({format_pct(p['net_margin_pct'])} du CA)",
        "",
        f"Sur {s['periode_jours']} jours, c'est en moyenne "
        f"**{format_mad(p['net_profit'] / s['periode_jours'])} par jour**.",
    ]
    if evolution is not None:
        sens = "progressé" if evolution >= 0 else "reculé"
        lines.append(f"Le bénéfice a {sens} de {format_pct(abs(evolution))} par rapport à la "
                     f"période précédente ({format_mad(prev['net_profit'])}).")
    lines += ["", "**Le saviez-vous ?** Le bénéfice net tient compte des dépenses "
              "(loyer, salaires, électricité…), pas seulement des achats de marchandises."]
    if p["net_profit"] <= 0:
        lines += ["", "⚠️ **Votre activité est à l'équilibre ou en perte sur la période.** "
                  "Priorités : augmenter la marge, réduire les charges et encaisser les crédits."]
    return "\n".join(lines)


def _stock_answer(s: dict) -> str:
    stock = s["stock"]
    low = s["stock_faible"]
    lines = [
        "### Votre stock",
        "",
        f"- {stock['count']} produits actifs, {format_number(stock['units'])} unités en stock.",
        f"- Valeur du stock au prix d'achat : **{format_mad(stock['value_cost'])}**",
        f"- Valeur potentielle à la vente : {format_mad(stock['value_retail'])} "
        f"(marge potentielle {format_mad(stock['potential_margin'])})",
    ]
    if low:
        lines += ["", f"**{len(low)} produit(s) à réapprovisionner :**"]
        for item in low[:6]:
            etat = "🔴 rupture" if item["stock"] <= 0 else "🟠 stock faible"
            lines.append(f"- {item['nom']} : {format_number(item['stock'])} en stock "
                         f"(seuil {format_number(item['seuil'])}) — {etat}")
        lines += ["", "Conseil : commandez de quoi couvrir au moins 2 semaines de ventes "
                  "pour les produits qui tournent le plus."]
    else:
        lines += ["", "✅ Aucun produit sous le seuil d'alerte. Votre stock est bien tenu."]
    if s.get("produits_lents"):
        lines += ["", "**Produits qui ne se vendent pas (30 jours) :**"]
        for item in s["produits_lents"][:4]:
            lines.append(f"- {item['nom']} : {format_number(item['stock'])} en stock, "
                         f"{format_mad(item['valeur'])} immobilisés")
    return "\n".join(lines)


def _credit_answer(s: dict) -> str:
    credits = s["credits"]
    lines = [
        "### Crédits clients (kredi)",
        "",
        f"- **Total dû par les clients : {format_mad(credits['encours'])}**",
        f"- Clients avec un solde : {credits['clients_debiteurs']}",
        f"- Remboursements reçus sur {s['periode_jours']} jours : {format_mad(credits['rembourse_periode'])}",
        f"- Nouveaux crédits accordés : {format_mad(credits['nouveaux_credits'])}",
    ]
    if credits["principaux_debiteurs"]:
        lines += ["", "**Principaux soldes :**"]
        for c in credits["principaux_debiteurs"]:
            lines.append(f"- {c['nom']} : {format_mad(c['solde'])}")
    if credits["encours"] > 0:
        lines += ["", "**Conseil :** fixez une limite de crédit par client (par exemple "
                  "100 DH), notez chaque remboursement et faites un point chaque vendredi. "
                  "Un crédit non suivi devient vite une perte."]
    else:
        lines += ["", "✅ Aucun crédit en cours : tous vos clients sont à jour."]
    return "\n".join(lines)


def _expense_answer(s: dict) -> str:
    p = s["periode"]
    dep = s.get("depenses", [])
    ratio = p["expenses"] / p["revenue"] * 100 if p["revenue"] else 0
    lines = [
        "### Vos dépenses",
        "",
        f"Sur {s['periode_jours']} jours : **{format_mad(p['expenses'])}** de dépenses, "
        f"soit {format_pct(ratio)} du chiffre d'affaires.",
    ]
    if dep:
        lines += ["", "**Répartition :**"]
        for d in dep[:6]:
            lines.append(f"- {d['categorie']} : {format_mad(d['montant'])}")
        top = dep[0]
        share = top["montant"] / p["expenses"] * 100 if p["expenses"] else 0
        lines += ["", f"La catégorie « {top['categorie']} » représente {share:.0f} % de vos "
                  "dépenses. C'est le premier poste à optimiser."]
    lines += ["", "⚠️ Les achats de marchandises ne sont pas comptés comme une dépense : "
              "ils deviennent un coût au fur et à mesure des ventes. C'est pour cela que "
              "le bénéfice net reste la meilleure mesure."]
    if ratio > 20:
        lines.append("Vos charges sont élevées par rapport au CA : cherchez les petits "
                     "gaspillages (livraisons groupées, éclairage, abonnements).")
    return "\n".join(lines)


def _products_answer(s: dict) -> str:
    top = s.get("top_produits", [])
    lines = ["### Vos produits", ""]
    if top:
        lines += ["**Meilleures ventes sur la période :**"]
        for i, prod in enumerate(top, 1):
            lines.append(
                f"{i}. **{prod['nom']}** — {format_mad(prod['ca'])} de CA, "
                f"{format_number(prod['quantite'])} vendus, marge {format_mad(prod['marge'])}"
            )
    if s.get("produits_lents"):
        lines += ["", "**Produits à surveiller (aucune vente sur 30 jours) :**"]
        for prod in s["produits_lents"]:
            lines.append(f"- {prod['nom']} : {format_number(prod['stock'])} en stock, "
                         f"{format_mad(prod['valeur'])} immobilisés")
        lines += ["", "Conseil : mettez ces produits en avant près de la caisse ou "
                  "arrêtez de les commander s'ils ne partent pas."]
    if not top:
        lines.append("Pas encore assez de ventes enregistrées pour classer vos produits.")
    return "\n".join(lines)


def _trend_answer(s: dict) -> str:
    series = s["serie_14_jours"]
    lines = ["### Tendance des ventes", ""]
    if not series:
        return "Pas encore de ventes enregistrées."
    total = sum(x["ventes"] for x in series)
    best = max(series, key=lambda x: x["ventes"])
    worst = min(series, key=lambda x: x["ventes"])
    lines += [
        f"Sur les 14 derniers jours : **{format_mad(total)}** de ventes, "
        f"soit {format_mad(total / 14)} par jour en moyenne.",
        "",
        f"- Meilleure journée : {best['jour']} avec {format_mad(best['ventes'])}",
        f"- Journée la plus calme : {worst['jour']} avec {format_mad(worst['ventes'])}",
    ]
    last7 = sum(x["ventes"] for x in series[-7:])
    first7 = sum(x["ventes"] for x in series[:7])
    if first7 > 0:
        change = (last7 - first7) / first7 * 100
        sens = "progressent" if change >= 0 else "reculent"
        lines += ["", f"Les ventes {sens} de {format_pct(abs(change))} sur la dernière "
                  "semaine par rapport à la semaine précédente."]
    lines += ["", "Conseil : notez ce qui a changé les bons jours (marché, météo, "
              "promotion) pour reproduire ce qui fonctionne."]
    return "\n".join(lines)


def _advice_answer(s: dict) -> str:
    lines = ["### Mes conseils pour votre hanout", ""]
    for i, conseil in enumerate(_conseils(s), 1):
        lines.append(f"**{i}.** {conseil}")
    lines += ["", "---", "Voulez-vous que je détaille un point ? Par exemple : "
              "« comment augmenter mon bénéfice ? », « quels produits commander ? » "
              "ou « où sont mes pertes ? »."]
    return "\n".join(lines)


def _summary_answer(s: dict) -> str:
    p = s["periode"]
    t = s["aujourdhui"]
    evolution = s.get("evolution", {}).get("revenue")
    lines = [
        "### La situation de votre commerce",
        "",
        f"**Aujourd'hui :** {format_mad(t['revenue'])} de ventes, "
        f"{format_mad(t['net_profit'])} de bénéfice net estimé.",
        "",
        f"**Sur {s['periode_jours']} jours :**",
        f"- CA : {format_mad(p['revenue'])} ({p['sales_count']} ventes)",
        f"- Marge brute : {format_mad(p['gross_profit'])} ({format_pct(p['gross_margin_pct'])})",
        f"- Bénéfice net : **{format_mad(p['net_profit'])}**",
        f"- Stock : {format_mad(s['stock']['value_cost'])} de valeur, "
        f"{s['stock']['out_of_stock']} rupture(s)",
        f"- Crédits clients : {format_mad(s['credits']['encours'])}",
    ]
    if evolution is not None:
        sens = "en progression" if evolution >= 0 else "en recul"
        lines.append(f"- Tendance du CA : {sens} de {format_pct(abs(evolution))}")
    lines += ["", "**Ce que je ferais en priorité :**"]
    for conseil in _conseils(s)[:3]:
        lines.append(f"- {conseil}")
    return "\n".join(lines)


def _help_answer() -> str:
    return (
        "### Bonjour, je suis Hanout AI 👋\n\n"
        "Je connais les chiffres de votre commerce et je peux vous aider à :\n\n"
        "- **Comprendre vos ventes** : « Combien j'ai vendu aujourd'hui ? »\n"
        "- **Suivre votre bénéfice** : « Quel est mon bénéfice ce mois-ci ? »\n"
        "- **Gérer le stock** : « Quels produits dois-je commander ? »\n"
        "- **Suivre les crédits** : « Qui me doit de l'argent ? »\n"
        "- **Analyser les dépenses** : « Où part mon argent ? »\n"
        "- **Améliorer la gestion** : « Comment augmenter mon bénéfice ? »\n\n"
        "Posez votre question en français, simplement. Je réponds avec vos vrais chiffres."
    )


def answer_question(question: str, snapshot: dict) -> str:
    """Réponse locale, sans connexion internet, basée sur les données réelles."""
    q = _norm(question)
    if not q.strip():
        return _help_answer()
    if _bool_has(q, ["bonjour", "salut", "salam", "qui es tu", "aide", "peux tu", "comment ca marche"]):
        return _help_answer()
    if _bool_has(q, ["kredi", "credit", "dette", "doit", "rembours", "client"]):
        return _credit_answer(snapshot)
    if _bool_has(q, ["stock", "rupture", "commander", "reappro", "reassort", "manque", "inventaire"]):
        return _stock_answer(snapshot)
    if _bool_has(q, ["produit", "article", "meilleur", "top", "lent", "invendu"]):
        return _products_answer(snapshot)
    if _bool_has(q, ["benefice", "marge", "profit", "gagner", "gagne", "rentab"]):
        return _profit_answer(snapshot)
    if _bool_has(q, ["depense", "charge", "loyer", "salaire", "electricite", "ou part"]):
        return _expense_answer(snapshot)
    if _bool_has(q, ["tendance", "evolution", "compare", "semaine", "progression", "baisse"]):
        return _trend_answer(snapshot)
    if _bool_has(q, ["conseil", "ameliorer", "augmenter", "strategie", "objectif", "faire", "gestion"]):
        return _advice_answer(snapshot)
    if _bool_has(q, ["resume", "bilan", "situation", "sante", "global", "va bien"]):
        return _summary_answer(snapshot)
    if _bool_has(q, ["vente", "vendu", "chiffre", "ca", "aujourd", "combien", "panier", "encaisse"]):
        return _sales_answer(snapshot)
    # réponse par défaut : synthèse + orientations
    return _summary_answer(snapshot)


def system_prompt(snapshot: dict) -> str:
    return (
        "Tu es Hanout AI, l'assistant de gestion d'un petit commerce marocain (hanout). "
        "Tu réponds TOUJOURS en français, de façon simple, chaleureuse et concrète, à un "
        "commerçant qui n'a pas de formation en gestion. Utilise le dirham marocain (DH) et "
        "les chiffres fournis. Ne jamais inventer un chiffre. Réponds en 120 à 220 mots, "
        "avec des listes courtes si utile. Donne toujours 1 à 3 actions concrètes. "
        "Ne parle pas de ton fonctionnement interne. Voici les données réelles du commerce "
        "au format JSON :\n" + json.dumps(snapshot, ensure_ascii=False)
    )


def ask_llm(
    question: str,
    history: list[dict],
    snapshot: dict,
    settings: dict,
    timeout: int = 45,
) -> tuple[str | None, str | None]:
    """Interroge une API compatible OpenAI. Retourne (réponse, message d'erreur)."""
    key = (settings.get("ai_api_key") or "").strip()
    if not key:
        return None, "Aucune clé API configurée."
    base = (settings.get("ai_base_url") or "https://api.openai.com/v1").rstrip("/")
    model = (settings.get("ai_model") or "gpt-4o-mini").strip()
    messages = [{"role": "system", "content": system_prompt(snapshot)}]
    for msg in history[-6:]:
        if msg.get("role") in ("user", "assistant") and msg.get("content"):
            messages.append({"role": msg["role"], "content": str(msg["content"])[:2000]})
    messages.append({"role": "user", "content": question})
    try:
        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": messages,
                "temperature": 0.4,
                "max_tokens": 700,
            },
            timeout=timeout,
        )
        if resp.status_code != 200:
            try:
                detail = resp.json().get("error", {}).get("message", resp.text[:200])
            except Exception:
                detail = resp.text[:200]
            return None, f"Erreur API ({resp.status_code}) : {detail}"
        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if not content:
            return None, "Réponse vide de l'IA distante."
        return content.strip(), None
    except requests.exceptions.Timeout:
        return None, "Délai dépassé : l'IA distante ne répond pas."
    except Exception as exc:  # réseau, JSON, etc.
        return None, f"Connexion impossible : {exc.__class__.__name__}"


def test_llm(settings: dict) -> tuple[bool, str]:
    answer, error = ask_llm(
        "Réponds simplement : « Connexion réussie ».",
        [],
        {"test": True},
        settings,
        timeout=20,
    )
    if error:
        return False, error
    return True, (answer or "Connexion réussie")[:160]
