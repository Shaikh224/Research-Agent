"""Diagnostic: confirm the Composio key, the Exa connection, and the exact
Exa search tool slug + argument schema.

Run this ONCE after putting a valid COMPOSIO_API_KEY in .env:

    python discover_tools.py

It prints:
  1. whether the API key authenticates,
  2. connected accounts (is Exa connected?),
  3. the Exa toolkit's tools and their slugs,
  4. the input schema of the search tool.

Use the printed slug as EXA_TOOL_SLUG in .env if it differs from the default.
"""
import os
import json
from dotenv import load_dotenv

load_dotenv(override=True)
from composio import Composio  # noqa: E402


def main():
    key = os.getenv("COMPOSIO_API_KEY")
    print(f"COMPOSIO_API_KEY present: {bool(key)} ({key[:6]}...{key[-4:] if key else ''})")
    c = Composio(api_key=key)

    print("\n[1] Auth check via connected_accounts.list() ...")
    try:
        accts = c.connected_accounts.list()
        items = getattr(accts, "items", accts) or []
        if not items:
            print("  -> Authenticated, but NO connected accounts. Connect Exa in the Composio dashboard.")
        for a in items:
            print("  -", getattr(a, "toolkit", None), "| status:", getattr(a, "status", None),
                  "| id:", getattr(a, "id", None))
    except Exception as e:
        print("  AUTH FAILED:", repr(e)[:200])
        return

    print("\n[2] Exa toolkit tools ...")
    for slug in ("exa", "EXA"):
        try:
            tools = c.tools.get_raw_composio_tools(toolkits=[slug])
            for t in tools:
                s = t.get("slug") if isinstance(t, dict) else getattr(t, "slug", t)
                name = t.get("name") if isinstance(t, dict) else getattr(t, "name", "")
                print(f"  - {s}  ({name})")
            if tools:
                # Dump the input schema of the first search-like tool.
                search = next(
                    (t for t in tools if "SEARCH" in (t.get("slug", "") if isinstance(t, dict) else "")),
                    tools[0],
                )
                schema = search.get("input_parameters") if isinstance(search, dict) else None
                print("\n[3] Search tool input schema:")
                print(json.dumps(schema, indent=2)[:1500])
            break
        except Exception as e:
            print(f"  toolkit '{slug}' lookup failed:", repr(e)[:160])


if __name__ == "__main__":
    main()
