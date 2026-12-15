"""REST API (and, in production, the built React app).

Run with: ``uvicorn tracker.api:create_app --factory``
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles

from tracker import __version__, repository
from tracker.db import Database
from tracker.matching import match
from tracker.models import (
    AdviceResponse,
    Application,
    ApplicationIn,
    ApplicationUpdate,
    MatchRequest,
    MatchResult,
    Stats,
    Status,
    StatusEvent,
)


class Advisor(Protocol):
    def advise(self, cv_text: str, offer_text: str, result: MatchResult) -> str: ...


def _default_advisor() -> Advisor | None:
    if os.environ.get("TRACKER_AI") != "claude":
        return None
    from tracker.advisor import ClaudeAdvisor

    return ClaudeAdvisor()


def create_app(
    db_path: str | Path | None = None,
    advisor: Advisor | None = None,
    static_dir: str | Path | None = None,
) -> FastAPI:
    db = Database(db_path or os.environ.get("TRACKER_DB", "data/tracker.db"))
    advisor = advisor if advisor is not None else _default_advisor()
    app = FastAPI(title="internship-tracker", version=__version__)

    def found(application: Application | None) -> Application:
        if application is None:
            raise HTTPException(404, "application not found")
        return application

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "ai_advice": advisor is not None}

    @app.get("/api/applications", response_model=list[Application])
    def list_applications(
        status: Status | None = None, q: str | None = Query(default=None, max_length=100)
    ) -> list[Application]:
        return repository.list_all(db, status, q)

    @app.post("/api/applications", response_model=Application, status_code=201)
    def create_application(data: ApplicationIn) -> Application:
        return repository.create(db, data)

    @app.get("/api/applications/{app_id}", response_model=Application)
    def get_application(app_id: int) -> Application:
        return found(repository.get(db, app_id))

    @app.patch("/api/applications/{app_id}", response_model=Application)
    def update_application(app_id: int, patch: ApplicationUpdate) -> Application:
        return found(repository.update(db, app_id, patch))

    @app.delete("/api/applications/{app_id}", status_code=204)
    def delete_application(app_id: int) -> Response:
        if not repository.delete(db, app_id):
            raise HTTPException(404, "application not found")
        return Response(status_code=204)

    @app.get("/api/applications/{app_id}/events", response_model=list[StatusEvent])
    def application_events(app_id: int) -> list[StatusEvent]:
        found(repository.get(db, app_id))
        return repository.events(db, app_id)

    @app.get("/api/stats", response_model=Stats)
    def stats() -> Stats:
        return repository.stats(db)

    @app.post("/api/match", response_model=MatchResult)
    def match_cv(request: MatchRequest) -> MatchResult:
        return match(request.cv_text, request.offer_text)

    @app.post("/api/advice", response_model=AdviceResponse)
    def advice(request: MatchRequest) -> AdviceResponse:
        if advisor is None:
            raise HTTPException(503, "AI advice is disabled: set TRACKER_AI=claude")
        result = match(request.cv_text, request.offer_text)
        return AdviceResponse(
            advice=advisor.advise(request.cv_text, request.offer_text, result), match=result
        )

    static = Path(static_dir or os.environ.get("TRACKER_STATIC_DIR", "../frontend/dist"))
    if static.is_dir():  # production: one process serves the API and the React app
        app.mount("/", StaticFiles(directory=static, html=True), name="frontend")
    return app
