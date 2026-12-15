# internship-tracker — Suivi de candidatures de stage avec analyse CV ↔ offre

![CI](https://github.com/maximesd64-stack/internship-tracker/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![React](https://img.shields.io/badge/react-19-61dafb)
![TypeScript](https://img.shields.io/badge/typescript-strict-3178c6)
![License](https://img.shields.io/badge/license-MIT-green)

Une application web **full-stack** pour suivre ses candidatures de stage : un tableau par statut, l'historique de chaque candidature, des statistiques, et une **analyse CV ↔ offre** qui explique quelles compétences correspondent et lesquelles manquent.

- **Front-end** : React 19 + TypeScript (strict), Vite, tests avec Vitest et Testing Library.
- **Back-end** : FastAPI, SQLite en SQL paramétré, validation Pydantic, tests avec pytest.
- **Livraison** : une image Docker multi-étapes et une CI qui teste le back-end, le front-end et le conteneur.

![Tableau des candidatures](docs/board.jpg)

## Fonctionnalités

| Écran | Ce qu'on peut faire |
|---|---|
| **Candidatures** | Ajouter une candidature, la déplacer d'un statut à l'autre (À postuler → Envoyée → Entretien → Offre / Refus), la supprimer, lancer l'analyse de son offre |
| **Statistiques** | Nombre de candidatures envoyées, taux de réponse, taux d'entretien, répartition par statut |
| **Analyse CV ↔ offre** | Score sur 100, compétences trouvées, manquantes et en plus, conseils. En option, des conseils rédigés par Claude |

![Analyse CV ↔ offre](docs/match.jpg)

## Architecture

```mermaid
flowchart LR
    subgraph Navigateur
        UI[React + TypeScript]
    end
    subgraph Serveur
        API[FastAPI] --> REPO[repository.py<br/>SQL paramétré]
        REPO --> DB[(SQLite)]
        API --> M[matching.py<br/>analyse CV ↔ offre]
        API -.option.-> C[Claude<br/>conseils]
    end
    UI -- "/api (JSON)" --> API
```

En développement, Vite redirige `/api` vers FastAPI. En production, FastAPI sert à la fois l'API et l'application React compilée : un seul processus et un seul conteneur.

| Route | Description |
|---|---|
| `GET /api/applications?status=&q=` | Liste filtrée par statut ou par texte |
| `POST /api/applications` | Création (201) |
| `PATCH /api/applications/{id}` | Modification partielle ; un changement de statut est enregistré dans l'historique |
| `DELETE /api/applications/{id}` | Suppression (204) |
| `GET /api/applications/{id}/events` | Historique des statuts |
| `GET /api/stats` | Statistiques |
| `POST /api/match` | Analyse CV ↔ offre |
| `POST /api/advice` | Conseils rédigés par Claude (si activé) |

La documentation interactive est disponible sur `/docs`.

## Choix techniques

- **Une analyse explicable plutôt qu'une boîte noire.** Les compétences sont extraites avec une taxonomie d'environ 50 compétences et leurs synonymes français et anglais (« apprentissage automatique » = machine learning). Le score combine la part des compétences demandées présentes dans le CV (80 %) et la similarité cosinus des deux textes (20 %). Chaque point du score s'explique par une compétence.
- **Des frontières de mots soignées.** « JavaScript » ne compte pas comme « Java », « Node.js » ne compte pas comme « JavaScript », et « réactif » ne compte pas comme « React ». Chaque cas a son test.
- **Des statistiques calculées sur l'historique.** Une candidature refusée après un entretien compte bien dans le taux d'entretien. Le simple statut actuel le ferait oublier.
- **Du SQL paramétré, sans ORM.** Les requêtes sont lisibles et protégées contre l'injection SQL (un test l'essaie). Chaque requête ouvre sa propre transaction, validée ou annulée.
- **Une interface réactive.** Une carte change de colonne immédiatement, avant la réponse du serveur, puis les données sont rechargées depuis l'API.
- **Les erreurs de l'API sont lisibles.** Les erreurs de validation de FastAPI sont traduites en message clair dans le formulaire.
- **L'onglet est dans l'URL** (`#stats`, `#match`), ce qui permet de le partager ou de le mettre en favori.

## Installation

Il faut Python 3.10 ou plus récent et Node.js 20 ou plus récent.

```bash
git clone https://github.com/maximesd64-stack/internship-tracker.git
cd internship-tracker

# Back-end
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
tracker seed          # 5 candidatures de démonstration (entreprises fictives)
tracker serve         # API sur http://127.0.0.1:8000

# Front-end, dans un second terminal
cd frontend
npm install
npm run dev           # http://localhost:5173
```

Pour activer les conseils rédigés par Claude, connectez-vous à la Claude Console avec `ant auth login` (ou définissez `ANTHROPIC_API_KEY`), puis lancez l'API avec `TRACKER_AI=claude`.

### Docker

```bash
docker build -t internship-tracker .
docker run -p 8000:8000 -v tracker-data:/data internship-tracker
# http://localhost:8000
```

## Tests

```bash
cd backend && pytest        # 28 tests : API, historique, statistiques, analyse, injection SQL
cd frontend && npm test     # 9 tests : tableau, analyse, client API
```

La CI lance aussi la vérification TypeScript, la compilation, puis un test du conteneur Docker (santé, page d'accueil, création d'une candidature).

![Statistiques](docs/stats.jpg)

## Limites et pistes

- La taxonomie de compétences est écrite à la main. Une extraction par un LLM trouverait des compétences non listées, au prix d'un score moins prévisible.
- Une seule personne par base : il faudrait une authentification pour un usage partagé.
- Pistes : glisser-déposer des cartes, rappels de relance après 10 jours sans réponse, import d'une offre depuis son URL.

## Licence

MIT. Les entreprises de la démonstration sont fictives.
