"""Every request is checked against the FSOME OpenAPI file, so a filter that does not exist fails here."""

import json
from pathlib import Path

import httpx
import pytest
from jsonschema import Draft202012Validator

from fsome_crewai import FSOMEEnrichPersonTool, FSOMESearchContactsTool, fsome_tools
from fsome_crewai import client as client_module

SPEC = json.loads((Path(__file__).parent / "openapi.json").read_text("utf-8"))
CASES = {
    "fsome_search_contacts": {"job_titles": ["VP Sales"], "levels": ["vp"], "company_countries": ["Germany"], "min_employees": 51, "max_employees": 500, "has_mobile": True, "limit": 2},
    "fsome_search_companies": {"keywords": ["robotics"], "countries": ["France"], "last_funding_within": "past90"},
    "fsome_enrich_person": {"name": "Jane Doe", "domain": "example.com"},
    "fsome_enrich_company": {"domain": "example.com"},
    "fsome_get_company_contacts": {"company_id": 1001, "levels": ["c_level"]},
    "fsome_search_funding_rounds": {"investment_types": ["series_a"], "announced_within": "past30"},
    "fsome_search_leadership_changes": {"changes": ["joined"], "title": "chief revenue"},
    "fsome_search_news": {"title": "raises", "published_within": "past30"},
}


@pytest.fixture
def api(monkeypatch):
    seen, answers = [], []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if answers:
            return answers.pop(0)
        path = req.url.path.replace("/1001/", "/{id}/")
        op = SPEC["paths"][path]["post"]
        schema = {**op["requestBody"]["content"]["application/json"]["schema"], "components": SPEC["components"]}
        errors = [e.message for e in Draft202012Validator(schema).iter_errors(json.loads(req.content))]
        assert not errors, errors
        return httpx.Response(200, json=op["responses"]["200"]["content"]["application/json"]["example"])

    transport = httpx.MockTransport(handler)
    for name in ("Client", "AsyncClient"):
        real = getattr(httpx, name)
        monkeypatch.setattr(client_module.httpx, name, lambda real=real, **k: real(transport=transport, **k))
    monkeypatch.setattr(client_module.time, "sleep", lambda s: None)
    return type("Api", (), {"seen": seen, "answers": answers})


@pytest.mark.parametrize("name", CASES)
def test_every_tool_sends_a_valid_request(api, name):
    tool = {t.name: t for t in fsome_tools("k")}[name]
    out = json.loads(tool.run(**CASES[name]))
    assert out and "logo_url" not in json.dumps(out)
    assert api.seen[-1].headers["authorization"] == "Bearer k"
    assert api.seen[-1].headers["x-fsome-client"] == "crewai"


def test_the_model_sees_the_filters():
    assert "job_titles" in FSOMESearchContactsTool(api_key="k").description or "job_titles" in str(FSOMESearchContactsTool(api_key="k").args_schema.model_json_schema())


def test_key_from_environment_and_missing_key(api, monkeypatch):
    monkeypatch.setenv("FSOME_API_KEY", "from-env")
    FSOMEEnrichPersonTool().run(email="jane@example.com")
    assert api.seen[-1].headers["authorization"] == "Bearer from-env"
    monkeypatch.delenv("FSOME_API_KEY")
    with pytest.raises(ValueError, match="FSOME_API_KEY"):
        FSOMEEnrichPersonTool()


def test_the_key_is_never_shown(api):
    assert "secret-key" not in repr(FSOMEEnrichPersonTool(api_key="secret-key"))


def test_errors_reach_the_agent_as_text(api):
    tool = FSOMESearchContactsTool(api_key="k")
    api.answers.append(httpx.Response(400, json={"detail": "levels: use one of board, c_level", "error": "invalid_filters"}))
    assert "levels" in tool.run()
    api.answers.append(httpx.Response(401, json={"detail": "x"}))
    assert "refused the API key" in tool.run()
