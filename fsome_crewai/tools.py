"""CrewAI tools for FSOME."""

from __future__ import annotations

import json
import os
from typing import Any, ClassVar, Type

from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, Field, PrivateAttr

from .client import BASE_URL, FSOMEClient, FSOMEError
from .schemas import SPECS, build_request


class _FSOMETool(BaseTool):
    """Reads the key from api_key or FSOME_API_KEY."""

    spec: ClassVar[str] = ""
    env_vars: list[EnvVar] = Field(default_factory=lambda: [EnvVar(name="FSOME_API_KEY", description="FSOME API key with the read scope", required=True)])
    package_dependencies: list[str] = Field(default_factory=lambda: ["httpx"])
    _client: FSOMEClient = PrivateAttr()

    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._client = FSOMEClient(api_key or os.environ.get("FSOME_API_KEY", ""), base_url=base_url, client_name="crewai")

    def _run(self, **values: Any) -> str:
        try:
            path, body = build_request(self.spec, values)
            return json.dumps(self._client.request("POST", path, body), ensure_ascii=False)
        except (FSOMEError, ValueError) as e:
            return f"Error: {e}"  # the agent reads what went wrong and can correct its call


def _tool(cls_name: str, spec: str, doc: str) -> type[_FSOMETool]:
    name, description, schema, _ = SPECS[spec]
    return type(cls_name, (_FSOMETool,), {
        "__doc__": doc, "__module__": __name__, "spec": spec, "name": name, "description": description, "args_schema": schema,
        "__annotations__": {"spec": ClassVar[str], "name": str, "description": str, "args_schema": Type[BaseModel]},
    })


FSOMESearchContactsTool = _tool("FSOMESearchContactsTool", "SearchContacts", "Find B2B contacts with filters.")
FSOMESearchCompaniesTool = _tool("FSOMESearchCompaniesTool", "SearchCompanies", "Find companies with filters.")
FSOMEEnrichPersonTool = _tool("FSOMEEnrichPersonTool", "EnrichPerson", "Look up one person.")
FSOMEEnrichCompanyTool = _tool("FSOMEEnrichCompanyTool", "EnrichCompany", "Look up one company.")
FSOMEGetCompanyContactsTool = _tool("FSOMEGetCompanyContactsTool", "GetCompanyContacts", "Get contacts at one company.")
FSOMESearchFundingRoundsTool = _tool("FSOMESearchFundingRoundsTool", "SearchFundingRounds", "Find funding rounds.")
FSOMESearchLeadershipChangesTool = _tool("FSOMESearchLeadershipChangesTool", "SearchLeadershipChanges", "Find executives who joined or left.")
FSOMESearchNewsTool = _tool("FSOMESearchNewsTool", "SearchNews", "Find news about companies.")

TOOLS = [
    FSOMESearchContactsTool, FSOMESearchCompaniesTool, FSOMEEnrichPersonTool, FSOMEEnrichCompanyTool,
    FSOMEGetCompanyContactsTool, FSOMESearchFundingRoundsTool, FSOMESearchLeadershipChangesTool, FSOMESearchNewsTool,
]


def fsome_tools(api_key: str | None = None) -> list[BaseTool]:
    """All FSOME tools with one key."""
    return [tool(api_key=api_key) for tool in TOOLS]
