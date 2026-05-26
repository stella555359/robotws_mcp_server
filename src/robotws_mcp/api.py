"""HTTP API for centralized RobotWS knowledge queries."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from robotws_mcp import __version__
from robotws_mcp.server import DEFAULT_DB_PATH, RobotWsMcpService


class GenerationContextBody(BaseModel):
    requirement: str
    profile: str = ""
    path_hint: str = ""
    limit: int = Field(default=5, ge=1, le=50)


class SearchBody(BaseModel):
    query: str
    profile: str = ""
    limit: int = Field(default=10, ge=1, le=100)


class ValidateStyleBody(BaseModel):
    robot_text: str
    profile: str = ""


def create_api_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    """Create a RobotWS Knowledge API app."""

    service = RobotWsMcpService(db_path=db_path)
    app = FastAPI(title="RobotWS Knowledge API", version=__version__)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/version")
    def version() -> dict[str, Any]:
        return {
            "name": "robotws-knowledge-api",
            "version": __version__,
            "db_path": str(db_path),
        }

    @app.get("/profiles")
    def profiles() -> dict[str, list[dict[str, Any]]]:
        return {"profiles": [profile.to_dict() for profile in service.profile_store.all()]}

    @app.get("/discovery/sg6")
    def sg6_discovery() -> dict[str, Any]:
        return service.get_sg6_discovery_report()

    @app.post("/query/generation-context")
    def generation_context(body: GenerationContextBody) -> dict[str, Any]:
        return service.get_generation_context(
            requirement=body.requirement,
            path_hint=body.path_hint,
            profile_hint=body.profile,
            limit=body.limit,
        )

    @app.post("/query/search-cases")
    def search_cases(body: SearchBody) -> dict[str, Any]:
        return service.search_robot_cases(query=body.query, profile=body.profile, limit=body.limit)

    @app.post("/query/search-keywords")
    def search_keywords(body: SearchBody) -> dict[str, Any]:
        return service.search_robot_keywords(query=body.query, profile=body.profile, limit=body.limit)

    @app.post("/query/validate-style")
    def validate_style(body: ValidateStyleBody) -> dict[str, Any]:
        return service.validate_generated_case_style(robot_text=body.robot_text, profile=body.profile)

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run RobotWS Knowledge API.")
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH, help="SQLite index path.")
    parser.add_argument("--host", default="127.0.0.1", help="API bind host.")
    parser.add_argument("--port", type=int, default=8051, help="API bind port.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import uvicorn
    except ImportError as error:
        raise RuntimeError("The 'uvicorn' package is required to run the HTTP API.") from error

    uvicorn.run(create_api_app(db_path=args.db_path), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
