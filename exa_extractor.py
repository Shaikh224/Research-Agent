"""Extract structured app-research fields using ONLY Composio + Exa.

We call the Exa `EXA_ANSWER` tool through the Composio SDK. Exa's own LLM reads
live documentation and returns a sourced answer; we force it into a strict
labeled format so parsing is deterministic (no separate LLM needed). Citations
returned by Exa become the evidence URLs.
"""
import os
import re
import json
import asyncio
from typing import Any, Dict, List, Tuple

RAW_LOG = os.path.join("output", "raw_answers.jsonl")

from composio import Composio

from models import AppRecord, ExtractedData, ApiSurface
from config import logger, COMPOSIO_USER_ID

ANSWER_TOOL = os.getenv("EXA_ANSWER_TOOL_SLUG", "EXA_ANSWER")

PROMPT_TEMPLATE = """Research the DEVELOPER API of "{name}" ({category}: {description}).
Base your answer on official developer documentation. Answer ONLY with these exact
labeled lines and nothing else:
AUTH: <comma-separated subset of: OAuth2, API key, Basic, Bearer token, JWT, None>
ACCESS: <self-serve OR gated>  (gated = a developer CANNOT get API credentials for free/trial themselves; it needs a paid plan, admin approval, partnership, or contacting sales)
REST: <yes OR no>
GRAPHQL: <yes OR no>
WEBHOOKS: <yes OR no>
SDK: <yes OR no>  (official client libraries)
SIZE: <small OR medium OR large>  (breadth of the API surface)
MCP: <yes OR no>  (an official Model Context Protocol server exists)
BLOCKER: <short phrase naming the main blocker to building an integration, or None>
SUMMARY: <one sentence: what it does and its API>"""


class ExaExtractor:
    def __init__(self):
        self.client = Composio(api_key=os.getenv("COMPOSIO_API_KEY"))
        self.user_id = COMPOSIO_USER_ID
        self.tool_slug = ANSWER_TOOL

    async def extract(self, app: AppRecord) -> ExtractedData:
        prompt = PROMPT_TEMPLATE.format(
            name=app.name, category=app.category, description=app.description
        )
        answer, citations = await self._call_exa(prompt, app)
        if answer is None:
            return self._fallback(app)
        return self._parse(app, answer, citations)

    async def _call_exa(self, prompt: str, app: AppRecord) -> Tuple[Any, List[str]]:
        """Execute EXA_ANSWER with retry on rate limits. Returns (answer_text, urls)."""
        max_attempts = 4
        for attempt in range(max_attempts):
            try:
                resp = await asyncio.to_thread(
                    lambda: self.client.tools.execute(
                        self.tool_slug,
                        arguments={"query": prompt},
                        user_id=self.user_id,
                        dangerously_skip_version_check=True,
                    )
                )
            except Exception as e:
                msg = str(e)
                if ("429" in msg or "rate" in msg.lower()) and attempt < max_attempts - 1:
                    wait = min(5 * (attempt + 1), 30)
                    logger.warning(f"Exa rate limited on {app.name}; waiting {wait}s.")
                    await asyncio.sleep(wait)
                    continue
                logger.error(f"EXA_ANSWER failed for {app.name}: {e}")
                return None, []

            data = resp if isinstance(resp, dict) else getattr(resp, "data", None)
            if isinstance(resp, dict):
                data = resp.get("data", resp)
            if not isinstance(data, dict):
                logger.warning(f"Unexpected Exa response for {app.name}: {type(data)}")
                return None, []

            answer = data.get("answer")
            citations = [
                c.get("url") for c in (data.get("citations") or [])
                if isinstance(c, dict) and c.get("url")
            ]
            if answer:
                self._save_raw(app, answer, citations)
                return answer, citations
            logger.warning(f"No answer text for {app.name} (attempt {attempt + 1}).")
            await asyncio.sleep(2)
        return None, []

    @staticmethod
    def _save_raw(app: AppRecord, answer: str, citations: List[str]) -> None:
        """Append the raw Exa answer so records can be re-parsed offline / audited."""
        try:
            os.makedirs(os.path.dirname(RAW_LOG), exist_ok=True)
            with open(RAW_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "id": app.id, "name": app.name,
                    "answer": answer, "citations": citations,
                }) + "\n")
        except Exception as e:
            logger.warning(f"Could not save raw answer for {app.name}: {e}")

    # ---- parsing ---------------------------------------------------------

    LABELS = ("AUTH", "ACCESS", "REST", "GRAPHQL", "WEBHOOKS", "SDK",
              "SIZE", "MCP", "BLOCKER", "SUMMARY")

    @classmethod
    def _field(cls, text: str, label: str) -> str:
        """Capture a label's value up to the next label — works whether the
        answer is newline-separated OR a single run-on line. Strips markdown."""
        others = "|".join(l for l in cls.LABELS if l != label)
        m = re.search(
            rf"{label}\**\s*:\s*\**\s*(.*?)\s*(?:[\s\-\*>#`]*\**(?:{others})\**\s*:|$)",
            text, re.IGNORECASE | re.DOTALL,
        )
        return m.group(1).strip().strip("*").strip() if m else ""

    @staticmethod
    def _yes(text: str, label: str) -> bool:
        return ExaExtractor._field(text, label).lower().startswith("y")

    # Canonical auth vocabulary -> keyword(s) that indicate it.
    AUTH_VOCAB = {
        "OAuth2": ["oauth"],
        "API key": ["api key", "api-key", "apikey"],
        "Basic": ["basic"],
        "Bearer token": ["bearer"],
        "JWT": ["jwt"],
        "Personal access token": ["personal access", "pat"],
        "HMAC": ["hmac"],
    }

    @classmethod
    def _parse_auth(cls, auth_raw: str) -> List[str]:
        """Map a free-text AUTH value onto the canonical vocabulary, dropping
        any run-on garbage that survived parsing."""
        low = auth_raw.lower()
        found = [canon for canon, kws in cls.AUTH_VOCAB.items() if any(k in low for k in kws)]
        if found:
            return found
        if not auth_raw or "none" in low:
            return ["None"]
        return ["Unknown"]

    def _parse(self, app: AppRecord, answer: str, citations: List[str]) -> ExtractedData:
        auth = self._parse_auth(self._field(answer, "AUTH"))

        access_raw = self._field(answer, "ACCESS").lower()
        if "self" in access_raw:
            access = "Self-serve"
        elif "gat" in access_raw:
            access = "Gated"
        else:
            access = "Unknown"

        size_raw = self._field(answer, "SIZE").lower()
        size = next((s for s in ("large", "medium", "small") if s in size_raw), "unknown").capitalize()

        blocker = self._field(answer, "BLOCKER") or "Unknown"
        summary = self._field(answer, "SUMMARY") or app.description
        mcp = self._yes(answer, "MCP")
        rest = self._yes(answer, "REST")
        graphql = self._yes(answer, "GRAPHQL")

        # Buildable heuristic: needs a public API (REST or GraphQL) + a known auth method.
        has_api = rest or graphql
        has_auth = auth and auth[0] not in ("Unknown", "None")
        if has_api and has_auth and access == "Self-serve":
            buildable = "Yes"
        elif has_api and has_auth and access == "Gated":
            buildable = "Partial"
        elif has_api and has_auth:
            buildable = "Yes"
        elif has_api:
            buildable = "Partial"
        else:
            buildable = "Unknown"

        return ExtractedData(
            id=app.id,
            name=app.name,
            category=app.category,
            description=summary,
            authentication=auth,
            access_model=access,
            api_surface=ApiSurface(
                rest=rest,
                graphql=graphql,
                sdk=self._yes(answer, "SDK"),
                webhooks=self._yes(answer, "WEBHOOKS"),
                size=size,
            ),
            mcp=mcp,
            buildable=buildable,
            primary_blocker=blocker,
            evidence_urls=citations[:6],
        )

    def _fallback(self, app: AppRecord) -> ExtractedData:
        return ExtractedData(
            id=app.id, name=app.name, category=app.category, description=app.description,
            authentication=["Unknown"], access_model="Unknown",
            api_surface=ApiSurface(rest=False, graphql=False, sdk=False, webhooks=False, size="Unknown"),
            mcp=False, buildable="Unknown", primary_blocker="Unknown", evidence_urls=[],
        )
