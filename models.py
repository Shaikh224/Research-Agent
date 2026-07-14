from pydantic import BaseModel
from typing import List


class ApiSurface(BaseModel):
    rest: bool
    graphql: bool
    sdk: bool
    webhooks: bool
    size: str  # Small | Medium | Large | Unknown


class ExtractedData(BaseModel):
    id: str
    name: str
    category: str
    description: str
    authentication: List[str]          # e.g. ["OAuth2", "API key"]
    access_model: str                  # Self-serve | Gated | Unknown
    api_surface: ApiSurface
    mcp: bool                          # official MCP server exists
    buildable: str                     # Yes | Partial | No | Unknown
    primary_blocker: str               # main blocker to building a toolkit, or "None"
    evidence_urls: List[str]           # citation URLs backing the answer


class AppRecord(BaseModel):
    id: str
    name: str
    category: str
    docs_url: str
    description: str
