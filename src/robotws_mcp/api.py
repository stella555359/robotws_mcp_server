"""HTTP API for centralized RobotWS knowledge queries."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from robotws_mcp import __version__
from robotws_mcp.server import DEFAULT_DB_PATH, DEFAULT_LAYER2_DB_PATH, RobotWsMcpService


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


class TestcaseGraphBody(BaseModel):
    testcase_name_or_id: str
    depth: int = Field(default=2, ge=1, le=10)


class KeywordGraphBody(BaseModel):
    keyword_name_or_id: str
    direction: str = "downstream"
    depth: int = Field(default=2, ge=1, le=10)


class ResolveKeywordCallBody(BaseModel):
    owner_id: str
    step_id: str


class TafDependencyBody(BaseModel):
    record_id: str


class KeywordCallersBody(BaseModel):
    keyword_name: str
    domain: str = ""
    feature: str = ""
    limit: int = Field(default=20, ge=1, le=100)


class UnresolvedCallsBody(BaseModel):
    domain: str = ""
    feature: str = ""
    status: str = "unresolved"
    limit: int = Field(default=50, ge=1, le=200)


def create_api_app(db_path: str | Path = DEFAULT_DB_PATH, layer2_db_path: str | Path = DEFAULT_LAYER2_DB_PATH) -> FastAPI:
    """Create a RobotWS Knowledge API app."""

    service = RobotWsMcpService(db_path=db_path, layer2_db_path=layer2_db_path)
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

    @app.post("/query/layer2/testcase-graph")
    def testcase_graph(body: TestcaseGraphBody) -> dict[str, Any]:
        return service.get_testcase_graph(testcase_name_or_id=body.testcase_name_or_id, depth=body.depth)

    @app.post("/query/layer2/keyword-graph")
    def keyword_graph(body: KeywordGraphBody) -> dict[str, Any]:
        return service.get_keyword_graph(
            keyword_name_or_id=body.keyword_name_or_id,
            direction=body.direction,
            depth=body.depth,
        )

    @app.post("/query/layer2/resolve-keyword-call")
    def resolve_keyword_call(body: ResolveKeywordCallBody) -> dict[str, Any]:
        return service.resolve_keyword_call(owner_id=body.owner_id, step_id=body.step_id)

    @app.post("/query/layer2/explain-taf-dependency")
    def explain_taf_dependency(body: TafDependencyBody) -> dict[str, Any]:
        return service.explain_taf_dependency(record_id=body.record_id)

    @app.post("/query/layer2/find-keyword-callers")
    def find_keyword_callers(body: KeywordCallersBody) -> dict[str, Any]:
        return service.find_keyword_callers(
            keyword_name=body.keyword_name,
            domain=body.domain,
            feature=body.feature,
            limit=body.limit,
        )

    @app.post("/query/layer2/unresolved-calls")
    def unresolved_calls(body: UnresolvedCallsBody) -> dict[str, Any]:
        return service.get_unresolved_calls(
            domain=body.domain,
            feature=body.feature,
            status=body.status,
            limit=body.limit,
        )

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run RobotWS Knowledge API.")
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH, help="SQLite index path.")
    parser.add_argument("--layer2-db-path", default=DEFAULT_LAYER2_DB_PATH, help="Layer 2 graph SQLite index path.")
    parser.add_argument("--host", default="127.0.0.1", help="API bind host.")
    parser.add_argument("--port", type=int, default=8051, help="API bind port.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import uvicorn
    except ImportError as error:
        raise RuntimeError("The 'uvicorn' package is required to run the HTTP API.") from error

    uvicorn.run(create_api_app(db_path=args.db_path, layer2_db_path=args.layer2_db_path), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
