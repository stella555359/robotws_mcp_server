from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from robotws_mcp.api import create_api_app
from robotws_mcp.models import RobotCase, RobotFile, RobotKeyword, RobotStep
from robotws_mcp.storage.sqlite_store import SQLiteStore


def _build_test_index(tmp_path: Path) -> Path:
    db_path = tmp_path / "robotws.sqlite3"
    store = SQLiteStore(db_path)
    store.initialize()
    store.clear()
    robot_file = RobotFile(
        path="testsuite/Hangzhou/RRM/RAN_PZ_HAZ_34/CB009363/CB009363_cases.robot",
        cases=[
            RobotCase(
                name="CB009363 handover KPI case",
                path="testsuite/Hangzhou/RRM/RAN_PZ_HAZ_34/CB009363/CB009363_cases.robot",
                line_no=10,
                documentation=["Handover KPI validation."],
                tags=["CRT"],
                setup="SG6 Setup",
                teardown="SG6 Teardown",
                steps=[
                    RobotStep(
                        keyword="Compass.KPI Generate And Upload To Remote Server",
                        raw="Compass.KPI Generate And Upload To Remote Server",
                        line_no=20,
                    )
                ],
            )
        ],
        keywords=[
            RobotKeyword(
                name="Compass.KPI Generate And Upload To Remote Server",
                path="testsuite/Hangzhou/resources/RAN_PZ_HAZ_34/lines/SG6/KPI.robot",
                line_no=5,
                documentation=["Generate KPI report."],
            )
        ],
    )
    store.insert_robot_file(robot_file)
    report = {
        "summary": {"confirmed_by_allowlist": 1},
        "features": [
            {
                "area": "RRM",
                "feature": "CB009363",
                "path": "testsuite/Hangzhou/RRM/RAN_PZ_HAZ_34/CB009363",
                "status": "confirmed",
                "source": "allowlist",
                "case_count": 1,
                "resource_imports": [],
                "exclude_reason": "",
            }
        ],
    }
    db_path.with_name("sg6_discovery_report.json").write_text(json.dumps(report), encoding="utf-8")
    return db_path


def test_health_and_version(tmp_path: Path) -> None:
    db_path = _build_test_index(tmp_path)
    client = TestClient(create_api_app(db_path=db_path))

    assert client.get("/health").json() == {"status": "ok"}
    version = client.get("/version").json()
    assert version["name"] == "robotws-knowledge-api"
    assert version["db_path"] == str(db_path)


def test_discovery_and_generation_context(tmp_path: Path) -> None:
    db_path = _build_test_index(tmp_path)
    client = TestClient(create_api_app(db_path=db_path))

    discovery = client.get("/discovery/sg6").json()
    assert discovery["summary"]["confirmed_by_allowlist"] == 1

    response = client.post(
        "/query/generation-context",
        json={
            "requirement": "RRM SG6 handover KPI testcase",
            "profile": "Hangzhou_RRM_SG6_Feature",
            "limit": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "context_only"
    assert body["similar_cases"][0]["name"] == "CB009363 handover KPI case"
    assert body["sg6_ownership"]["confirmed_features"][0]["feature"] == "CB009363"
    assert body["setup_teardown_pattern"]["setup"] == ["TODO_SELECT_FEATURE_LOCAL_SETUP"]
    assert body["setup_teardown_pattern"]["teardown"] == ["TODO_SELECT_FEATURE_LOCAL_TEARDOWN"]
    assert body["setup_teardown_pattern"]["reference_cases"] == [
        {
            "name": "CB009363 handover KPI case",
            "path": "testsuite/Hangzhou/RRM/RAN_PZ_HAZ_34/CB009363/CB009363_cases.robot",
            "setup": "SG6 Setup",
            "teardown": "SG6 Teardown",
        }
    ]
    assert "    [Setup]    TODO_SELECT_FEATURE_LOCAL_SETUP" in body["generation_skeleton"]
    assert "    [Teardown]    TODO_SELECT_FEATURE_LOCAL_TEARDOWN" in body["generation_skeleton"]
    assert "SG6 Setup" not in body["generation_skeleton"]
    assert "SetUp.TMO Case Common SetUp" not in body["generation_skeleton"]

    tmo_response = client.post(
        "/query/generation-context",
        json={
            "requirement": "RRM SG6 TMO KPI testcase",
            "profile": "Hangzhou_RRM_SG6_TMO",
            "limit": 3,
        },
    )
    tmo_body = tmo_response.json()
    assert tmo_body["setup_teardown_pattern"]["setup"] == ["SetUp.TMO Case Common SetUp"]
    assert tmo_body["setup_teardown_pattern"]["teardown"] == ["TMO_Common_Case_Teardown"]


def test_search_and_validate_endpoints(tmp_path: Path) -> None:
    db_path = _build_test_index(tmp_path)
    client = TestClient(create_api_app(db_path=db_path))

    cases = client.post(
        "/query/search-cases",
        json={"query": "handover KPI", "profile": "Hangzhou_RRM_SG6_Feature", "limit": 5},
    ).json()
    assert cases["cases"][0]["name"] == "CB009363 handover KPI case"

    keywords = client.post(
        "/query/search-keywords",
        json={"query": "KPI", "profile": "Hangzhou_RRM_SG6_Feature", "limit": 5},
    ).json()
    assert keywords["keywords"][0]["name"] == "Compass.KPI Generate And Upload To Remote Server"

    validation = client.post(
        "/query/validate-style",
        json={
            "profile": "Hangzhou_RRM_SG6_Feature",
            "robot_text": (
                "Case\n"
                "    [Documentation]    demo\n"
                "    [Tags]    T001\n"
                "    [Setup]    SG6 Setup\n"
                "    [Teardown]    SG6 Teardown"
            ),
        },
    ).json()
    assert validation["passed"] is True
