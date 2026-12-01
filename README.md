# HanoutFlow 🏪

Application de gestion **simple et complète** pour les hanouts, supérettes et petits
commerces marocains. Interface en français, montants en dirham (DH), données stockées
localement — aucun compte, aucun abonnement.

## Fonctionnalités

- **Tableau de bord** : ventes du jour, dépenses, bénéfice estimé, alertes de stock,
  crédits en cours, graphiques et raccourcis.
- **Ventes (caisse)** : panier rapide, produits favoris, remise, paiement comptant,
  à crédit ou partiel, mise à jour automatique du stock, historique, détail et reçu
  téléchargeable.
- **Stock** : création, modification, suppression/archivage, inventaire, seuils
  d'alerte, valeur du stock, export CSV et mouvements.
- **Achats & dépenses** : approvisionnements multi-lignes avec mise à jour du stock et
  des prix d'achat, dépenses par catégorie, historique, annulation.
- **Crédits clients (kredi)** : soldes, plafonds visuels, remboursements partiels ou
  totaux, historique des opérations, relances.
- **Statistiques** : évolution des ventes et du bénéfice, produits les plus et les moins
  rentables, jours/heures forts, structure des dépenses, conseils automatiques.
- **Hanout AI** : assistant en français qui répond avec les chiffres réels du commerce
  (ventes, stock, crédits, dépenses, bénéfice). Fonctionne **hors ligne**. Une IA distante
  compatible OpenAI peut être configurée en option.
- **Paramètres** : informations du commerce (imprimées sur les tickets), configuration
  IA, sauvegarde de la base, rechargement des données de démonstration, remise à zéro.

## Installation

Prérequis : **Python 3.12+**.

### Avec `uv` (recommandé)

```bash
uv venv --python 3.12
source .venv/bin/activate        # Windows : .venv\Scripts\activate
uv pip install -r requirements.txt
```

### Avec `pip`

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## Lancer l'application

```bash
streamlit run app.py
```

Ouvrez ensuite <http://localhost:8501>.

Au premier lancement, la base SQLite est créée automatiquement dans
`data/hanoutflow.db` avec **75 jours de données de démonstration** cohérentes
(produits, ventes, achats, dépenses, crédits et mouvements de stock). Vous pouvez
repartir de zéro ou recharger la démo depuis **Paramètres → Mes données**.

## Configuration de Hanout AI (optionnelle)

Sans clé API, l'assistant utilise le moteur d'analyse local : toutes les réponses sont
calculées à partir de vos données, sans connexion internet.

Pour utiliser un modèle distant (OpenAI, Groq, Ollama, etc.) :
**Paramètres → Hanout AI**, renseignez l'URL de l'API, le modèle et la clé, puis
« Tester la connexion ». La clé reste stockée dans la base locale.

## Sauvegarde et restauration

- **Sauvegarde** : Paramètres → Mes données → « Télécharger » (fichier `.db`).
- **Restauration** : remplacez `data/hanoutflow.db` par votre sauvegarde, puis
  relancez l'application.
- Pour repartir de zéro : supprimez le dossier `data/`, ou utilisez
  **Paramètres → Repartir de zéro**.

## Structure du projet

```text
app.py                  Point d'entrée Streamlit, navigation et sidebar
hanoutflow/
  db.py                 Connexion SQLite, schéma, réglages, sauvegarde
  seed.py               Données de démonstration (75 jours)
  repo.py               Opérations métier (ventes, stock, achats, crédits…)
  analytics.py          KPI, séries, classements, santé du commerce
  ai.py                 Moteur Hanout AI local + client LLM optionnel
  components.py         Composants HTML, KPI, graphiques, reçu
  theme.py              Thème et CSS responsive
  state.py              État de session (navigation, panier)
  views/                Pages : dashboard, ventes, stock, achats, crédits,
                        stats, assistant, paramètres
.streamlit/config.toml  Thème Streamlit
data/hanoutflow.db      Base locale (créée au premier lancement)
```

## Notes techniques

- Base **SQLite** locale, aucune dépendance à un service externe.
- Streamlit `>=1.40`, pandas, plotly, requests.
- Les montants sont arrondis à 2 décimales et affichés au format français
  (`1 234,50 DH`).
- L'application est utilisable sur ordinateur, tablette et mobile.
