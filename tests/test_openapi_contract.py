"""Generate bounded API contract cases against isolated in-process fixtures."""

from __future__ import annotations

import pytest
import schemathesis
from hypothesis import settings
from schemathesis.python.asgi import ASGIClient

from src import app as api
from src.service import TriageService


@pytest.fixture(scope="module")
def api_schema():
    config = schemathesis.Config.from_dict(
        {"generation": {"max-examples": 20, "mode": "all", "deterministic": True}}
    )
    schema = schemathesis.openapi.from_dict(api.app.openapi(), config=config)
    schema.app = api.app
    return schema


schema = schemathesis.pytest.from_fixture("api_schema")


@schema.parametrize()
@settings(max_examples=20, derandomize=True, deadline=None)
def test_openapi_contract(case):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(api.settings, "llm_provider", "mock")
        patch.setattr(api.settings, "llm_api_key", "")
        patch.setattr(api.settings, "api_key", "")
        patch.setattr(api.settings, "router_model_path", "")
        previous = api.triage_service
        api.triage_service = TriageService.create(api.settings)
        try:
            with ASGIClient(api.app) as client:
                case.call_and_validate(session=client)
        finally:
            api.triage_service = previous
