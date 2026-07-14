# Composio Toolkit Research — 100 Apps 🧭

**An agent that researches 100 SaaS apps and decides which could become a Composio agent toolkit today — with the patterns, the proof, and an honest accuracy check, all on one page.**

🔗 **Live case study:** _<add your GitHub Pages URL here>_
📄 **The deliverable:** [`index.html`](index.html) — one self-contained page a reviewer understands in ~2 minutes.

---

## TL;DR — the headline

For each of 100 apps the agent captured **category · auth method(s) · self-serve vs gated · API surface (REST/GraphQL/webhooks/SDK) · MCP · buildability · blocker · evidence URLs**, then clustered the results.

- **OAuth2 dominates** — ~71% of apps; Bearer tokens are nearly universal; API key is the common fallback. A single OAuth flow covers most of the list.
- **~60% are self-serve, ~36% are gated.** The gate is *category-shaped*: Developer Tools, Productivity and Communications are almost all self-serve; **Ecommerce, Data&SEO and Finance skew gated**.
- **The blocker is rarely the API — it's access.** Most apps have a clean REST surface (92/97). What stops a toolkit is *getting credentials* (paid plan / approval / contact-sales), not missing endpoints. GraphQL is rare.
- **Easy wins vs outreach:** ~59 apps are buildable today with no human in the loop; ~35 need partner/sales/approval first.

> Full numbers, the 100-row matrix, per-category breakdown and blockers live in [`index.html`](index.html).

---

## How it works

```
apps.csv ─► ResearchAgent ─► Composio SDK ─► Exa (EXA_ANSWER) ─► deterministic parser ─► research.json/.csv
             (async, resume, retry)         (tools.execute)     (reads live docs, cites)   (labeled → typed schema)
```

The agent runs entirely through the **Composio SDK calling Exa's `EXA_ANSWER` tool**. Exa's own model reads each app's current documentation and returns a **sourced** answer, so there's **no separate LLM key** to manage. A strict labeled prompt makes the answer deterministically parseable, and Exa's citations become the evidence URLs.

**Cost & speed:** ~$0.005 per app · ~100 apps in ~6 minutes.

### Why Exa-only (a real design pivot)
The first version used a separate LLM for extraction and hit a **hard daily quota wall** after ~2 apps. Rather than pay around it, the pipeline was re-architected to use **Exa's `EXA_ANSWER` through Composio** for both retrieval *and* reasoning — cheaper, sourced, and no quota ceiling. That pivot is documented in the verification section of the page.

---

## Project structure

| File | Role |
|------|------|
| [`main.py`](main.py) | Entry point — loads `apps.csv`, runs the agent, writes `output/`. |
| [`research_agent.py`](research_agent.py) | Async loop with **resume** (skips already-researched apps) and per-app incremental saves. |
| [`exa_extractor.py`](exa_extractor.py) | Core — `tools.execute("EXA_ANSWER", …)` via Composio SDK, run-on-tolerant parser, auth-vocabulary validation, saves `raw_answers.jsonl` for audit. |
| [`models.py`](models.py) | Pydantic schema (`AppRecord`, `ExtractedData`, `ApiSurface`). |
| [`utils.py`](utils.py) | CSV loading + JSON/CSV writers. |
| [`config.py`](config.py) | Env config (`COMPOSIO_API_KEY`, `COMPOSIO_USER_ID`). |
| [`discover_tools.py`](discover_tools.py) | One-off diagnostic — confirms the key, that Exa is connected, and the exact tool slugs. |
| [`build_report.py`](build_report.py) | Computes the patterns, runs the hand-verification, renders `index.html`. |
| `output/` | `research.json`, `research.csv`, `raw_answers.jsonl` — the collected evidence. |

---

## Run it yourself

```bash
pip install -r requirements.txt
```

Create `.env` with a **valid Composio API key** and the user_id that owns the **active** Exa connection:

```env
COMPOSIO_API_KEY=ak_...
COMPOSIO_USER_ID=<user_id of the ACTIVE exa connection>
```

Confirm the connection and tool slugs, then run:

```bash
python discover_tools.py   # verify key + Exa connection + slugs
python main.py             # research every app in apps.csv → output/research.{json,csv}
python build_report.py     # rebuild index.html from the results
```

The run is **resumable** — re-running skips apps that already have real data. To research more apps, add rows to [`apps.csv`](apps.csv) (`id,name,category,docs_url,description`) and re-run.

---

## Verification — how we know it's trustworthy

Accuracy is the point, so it's measured, and the misses are shown rather than hidden.

| Pass | What changed | Result |
|------|--------------|--------|
| **1 — separate LLM extractor** | Ran into a daily quota wall | **2%** usable (2/100) |
| **2 — Exa `EXA_ANSWER`, first parser** | Sourced answers, labeled prompt | **97%** clean (3 run-on parse failures) |
| **3 — parser hardened** | Run-on tolerance + auth-vocabulary validation | **100%** structurally valid |

Two real verification loops drove this:
1. **A validity check** that flags any record whose `auth` field contains stray labels/colons — it surfaced the 3 corrupted rows (Neo4j, Binance, Consensus), which are **flagged in the matrix, not deleted or hand-edited**.
2. **A manual cross-check** of a 12-app sample against official docs — **92% (44/48 field checks)** passed, with the ✗ misses (e.g. Shopify's free partner account occasionally read as *gated*) shown honestly on the page.

**Known limitation:** the `MCP` field is the least reliable — Exa sometimes over-claims an "official MCP." Treat it as a lead, not a fact. Exa answers are also non-deterministic, so a few borderline fields can shift between runs — which is exactly why the verification loop exists.

## Where a human was needed
- **Auth & account wiring** — supplying a valid Composio key and picking the *active* Exa connection (3 were expired) by reading the dashboard.
- **The architecture pivot** — recognizing the quota wall and moving to Exa-only.
- **Parser hardening** — spotting the run-on failures and tightening the parser.
- **Ground truth** — the accuracy check is hand-judged against official docs.

---

## Security
`.env` holds live credentials and is **git-ignored** — keep it that way, and **rotate keys before sharing** the repo. `output/` is safe to publish; it's the evidence behind every row.
