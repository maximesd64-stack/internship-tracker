"""Command line: ``tracker seed | serve``."""

from __future__ import annotations

import argparse
import os

from tracker import repository
from tracker.db import Database
from tracker.models import ApplicationIn, ApplicationUpdate

# Fictional companies, for the demo only.
DEMO = [
    (
        "Nimbus Analytics",
        "Stagiaire développeur Python",
        "applied",
        "Paris",
        "Stage de 2 mois : développement d'API en Python (FastAPI), SQL, tests unitaires, Git, "
        "Docker. Une première expérience en machine learning est un plus. Anglais technique.",
    ),
    (
        "Orbitale Santé",
        "Stagiaire data scientist",
        "interview",
        "Lyon",
        "Analyse de données médicales avec pandas et scikit-learn, visualisation (Power BI), "
        "statistiques. Python indispensable, SQL apprécié.",
    ),
    (
        "Atelier Pixel",
        "Stagiaire développeur front-end",
        "wishlist",
        "Nantes",
        "React, TypeScript, HTML/CSS, intégration de maquettes, tests avec Jest, méthode agile.",
    ),
    (
        "Calypso Énergie",
        "Stagiaire IA générative",
        "rejected",
        "Bordeaux",
        "Prototype d'assistant interne basé sur un LLM et du RAG, Python, API REST, Docker, "
        "déploiement sur Azure.",
    ),
    (
        "Ferroviaire Connect",
        "Stagiaire développeur backend Java",
        "applied",
        "Lille",
        "Java, Spring Boot, PostgreSQL, API REST, CI/CD avec GitLab, Linux.",
    ),
]


def seed(db: Database) -> int:
    for company, position, status, location, offer in DEMO:
        created = repository.create(
            db,
            ApplicationIn(company=company, position=position, location=location, offer_text=offer),
        )
        # Walk through the statuses so the history and the statistics are realistic.
        path = {
            "wishlist": [],
            "applied": ["applied"],
            "interview": ["applied", "interview"],
            "rejected": ["applied", "interview", "rejected"],
        }[status]
        for step in path:
            repository.update(db, created.id, ApplicationUpdate(status=step))
    return len(DEMO)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tracker")
    parser.add_argument("--db", default=os.environ.get("TRACKER_DB", "data/tracker.db"))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="add fictional demo applications")
    serve = sub.add_parser("serve", help="start the API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    if args.command == "seed":
        print(f"{seed(Database(args.db))} demo applications added to {args.db}")
        return 0
    import uvicorn

    os.environ["TRACKER_DB"] = args.db
    uvicorn.run("tracker.api:create_app", factory=True, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
