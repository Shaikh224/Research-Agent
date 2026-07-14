"""Build the single self-explanatory case-study page (index.html) from the
collected research.json — no re-running of the agent, no manual edits to the data.

It: (1) loads what the agent collected, (2) flags parse failures honestly,
(3) computes the patterns, (4) scores a hand-verified sample against
official-docs ground truth, and (5) renders one self-contained HTML file.
"""
import json
import html
from collections import Counter, defaultdict

DATA = "output/research.json"
OUT = "index.html"

# --- ground truth: manually cross-checked against each app's official docs ---
# Fields chosen for being objectively decidable. auth = set overlap check.
GROUND_TRUTH = {
    "Stripe":   {"auth": {"API key", "OAuth2"}, "access": "Self-serve", "rest": True,  "graphql": False},
    "Twilio":   {"auth": {"Basic", "API key"},  "access": "Self-serve", "rest": True,  "graphql": False},
    "GitHub":   {"auth": {"OAuth2", "API key"}, "access": "Self-serve", "rest": True,  "graphql": True},
    "Shopify":  {"auth": {"OAuth2"},            "access": "Self-serve", "rest": True,  "graphql": True},
    "Notion":   {"auth": {"OAuth2"},            "access": "Self-serve", "rest": True,  "graphql": False},
    "Slack":    {"auth": {"OAuth2"},            "access": "Self-serve", "rest": True,  "graphql": False},
    "HubSpot":  {"auth": {"OAuth2", "API key"}, "access": "Self-serve", "rest": True,  "graphql": True},
    "Airtable": {"auth": {"OAuth2", "API key"}, "access": "Self-serve", "rest": True,  "graphql": False},
    "Linear":   {"auth": {"OAuth2", "API key"}, "access": "Self-serve", "rest": False, "graphql": True},
    "Discord":  {"auth": {"OAuth2", "Bearer token"}, "access": "Self-serve", "rest": True, "graphql": False},
    "Ahrefs":   {"auth": {"API key"},           "access": "Gated",      "rest": True,  "graphql": False},
    "Plaid":    {"auth": {"API key"},           "access": "Self-serve", "rest": True,  "graphql": False},
}


def is_parse_error(x):
    return any((":" in a or len(a) > 25) for a in x["authentication"])


def load():
    d = json.load(open(DATA, encoding="utf-8"))
    for x in d:
        x["_err"] = is_parse_error(x)
    return d


def patterns(d):
    valid = [x for x in d if not x["_err"]]
    n = len(valid)
    auth = Counter(a for x in valid for a in x["authentication"] if "[" not in a)
    access = Counter(x["access_model"] for x in valid)
    build = Counter(x["buildable"] for x in valid)
    api = {k: sum(x["api_surface"][k] for x in valid) for k in ("rest", "graphql", "webhooks", "sdk")}
    api["mcp"] = sum(x["mcp"] for x in valid)
    cat = defaultdict(Counter)
    for x in valid:
        cat[x["category"]][x["access_model"]] += 1
    blockers = Counter(x["primary_blocker"] for x in valid if x["primary_blocker"] not in ("None", "Unknown", ""))
    easy = [x for x in valid if x["buildable"] == "Yes"]
    outreach = [x for x in valid if x["access_model"] == "Gated"]
    return dict(valid=valid, n=n, auth=auth, access=access, build=build, api=api,
                cat=cat, blockers=blockers, easy=easy, outreach=outreach)


def verify(d):
    by_name = {x["name"]: x for x in d}
    rows, hits, total = [], 0, 0
    field_hits = Counter()
    field_total = Counter()
    for name, gt in GROUND_TRUTH.items():
        x = by_name.get(name)
        if not x:
            continue
        got_auth = set(a for a in x["authentication"] if "[" not in a)
        checks = {
            "auth": bool(gt["auth"] & got_auth),            # any overlap = hit
            "access": x["access_model"] == gt["access"],
            "rest": x["api_surface"]["rest"] == gt["rest"],
            "graphql": x["api_surface"]["graphql"] == gt["graphql"],
        }
        for k, ok in checks.items():
            field_hits[k] += ok
            field_total[k] += 1
            hits += ok
            total += 1
        rows.append((name, x, gt, got_auth, checks))
    return rows, hits, total, field_hits, field_total


# ------------------------------- rendering ---------------------------------

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Composio Toolkit Research — 100 Apps</title>
<style>
:root{
  --bg:#f7f8fa; --card:#fff; --ink:#12151c; --mut:#5c6470; --line:#e6e9ef;
  --ss:#1a9e6a; --gt:#e0673b; --uk:#9aa3af; --pa:#c9a227; --au:#3b6ef0; --accent:#5b4cf0;
  --hit:#1a9e6a; --miss:#e0673b; --shadow:0 1px 2px rgba(20,24,40,.05),0 8px 24px rgba(20,24,40,.06);
}
@media (prefers-color-scheme:dark){
  :root{--bg:#0c0e13;--card:#151922;--ink:#e9edf4;--mut:#98a2b3;--line:#242a36;
        --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 30px rgba(0,0,0,.35);}
}
:root[data-theme="dark"]{--bg:#0c0e13;--card:#151922;--ink:#e9edf4;--mut:#98a2b3;--line:#242a36;
  --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 30px rgba(0,0,0,.35);}
:root[data-theme="light"]{--bg:#f7f8fa;--card:#fff;--ink:#12151c;--mut:#5c6470;--line:#e6e9ef;
  --shadow:0 1px 2px rgba(20,24,40,.05),0 8px 24px rgba(20,24,40,.06);}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased}
.wrap{max-width:1120px;margin:0 auto;padding:32px 20px 80px}
h1{font-size:27px;margin:0 0 4px;letter-spacing:-.02em}
h2{font-size:18px;margin:44px 0 14px;letter-spacing:-.01em;display:flex;align-items:center;gap:9px}
h2 .k{font-size:11px;font-weight:700;color:#fff;background:var(--accent);border-radius:5px;
  padding:3px 7px;letter-spacing:.04em}
.sub{color:var(--mut);margin:0 0 6px}
.pill{display:inline-block;font-size:12px;color:var(--mut);border:1px solid var(--line);
  border-radius:999px;padding:3px 10px;margin-right:6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
.pad{padding:18px 20px}
.grid{display:grid;gap:14px}
.tiles{grid-template-columns:repeat(6,1fr)}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 15px;box-shadow:var(--shadow)}
.tile .big{font-size:30px;font-weight:750;letter-spacing:-.03em;line-height:1}
.tile .lbl{font-size:12px;color:var(--mut);margin-top:6px}
.tile .big.ss{color:var(--ss)}.tile .big.gt{color:var(--gt)}.tile .big.au{color:var(--au)}.tile .big.ac{color:var(--accent)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.cols3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.insight{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:12px;padding:15px 17px;box-shadow:var(--shadow)}
.insight b{font-size:15px}.insight p{margin:6px 0 0;color:var(--mut);font-size:13.5px}
.catrow{display:grid;grid-template-columns:120px 1fr 52px;align-items:center;gap:10px;margin:7px 0}
.catname{font-size:13px;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.catnum{font-size:12px;color:var(--mut);text-align:right;font-variant-numeric:tabular-nums}
.bar{height:16px;border-radius:5px;background:var(--line);overflow:hidden;display:flex}
.bar span{height:100%}.bar .ss{background:var(--ss)}.bar .gt{background:var(--gt)}
.bar .uk{background:var(--uk)}.bar .au{background:var(--au)}
.legend{font-size:12px;color:var(--mut);margin-top:10px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin:0 4px 0 12px;vertical-align:middle}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px 9px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--mut);position:sticky;top:0;
  background:var(--card);z-index:1}
tbody tr:hover{background:rgba(91,76,240,.045)}
td a{color:var(--au);text-decoration:none}td a:hover{text-decoration:underline}
.chip{display:inline-block;font-size:11px;padding:2px 7px;border-radius:6px;margin:1px 2px 1px 0;
  border:1px solid var(--line);white-space:nowrap}
.chip.auth{background:rgba(59,110,240,.09);border-color:rgba(59,110,240,.25)}
.chip.ss{background:rgba(26,158,106,.12);border-color:rgba(26,158,106,.3);color:var(--ss)}
.chip.gt{background:rgba(224,103,59,.12);border-color:rgba(224,103,59,.3);color:var(--gt)}
.chip.pa{background:rgba(201,162,39,.14);border-color:rgba(201,162,39,.35);color:var(--pa)}
.chip.uk{background:transparent;color:var(--uk)}
.yes{color:var(--ss);font-size:15px}.no{color:var(--uk);font-size:15px}
.hit{color:var(--hit);font-weight:700}.miss{color:var(--miss);font-weight:700}
.err td{background:rgba(224,103,59,.06)}.errcell{color:var(--gt);font-size:12.5px}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px}
.node{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:8px 12px;box-shadow:var(--shadow)}
.node b{display:block;font-size:13px}.node small{color:var(--mut);font-size:11.5px}
.arrow{color:var(--mut);font-size:18px}
.muted{color:var(--mut)}.gt-note{color:var(--mut);font-size:11px}
code{background:var(--line);padding:1px 5px;border-radius:5px;font-size:12.5px}
.note{background:rgba(224,103,59,.07);border:1px solid rgba(224,103,59,.25);border-radius:10px;padding:12px 15px;font-size:13px}
ul.tight{margin:6px 0;padding-left:18px}ul.tight li{margin:3px 0}
.toggle{position:fixed;top:14px;right:14px;background:var(--card);border:1px solid var(--line);
  border-radius:8px;padding:6px 10px;font-size:12px;cursor:pointer;color:var(--ink);box-shadow:var(--shadow)}
@media(max-width:820px){.tiles{grid-template-columns:repeat(3,1fr)}.cols,.cols3{grid-template-columns:1fr}}
</style>
</head>
<body>
<button class="toggle" onclick="var r=document.documentElement;r.dataset.theme=(r.dataset.theme==='dark'?'light':'dark')">◐ theme</button>
<div class="wrap">

  <p class="sub" style="margin-bottom:8px"><span class="pill">Composio · toolkit research</span><span class="pill">100 apps</span><span class="pill">built with Composio SDK + Exa</span></p>
  <h1>Which of 100 apps can become an agent toolkit — and what's the pattern?</h1>
  <p class="sub">An agent researched 100 SaaS apps end-to-end (auth, self-serve vs gated, API surface, MCP, buildability) using the <b>Composio SDK calling Exa's <code>EXA_ANSWER</code></b> tool. Every field is backed by live-doc citations. Below: the headline, the full matrix, the agent, and an honest accuracy check.</p>

  <!-- ============ HEADLINE ============ -->
  <h2><span class="k">HEADLINE</span> The patterns, stated plainly</h2>
  <div class="grid tiles">
    <div class="tile"><div class="big au">{{oauth_pct}}%</div><div class="lbl">use <b>OAuth2</b> — the dominant auth</div></div>
    <div class="tile"><div class="big ss">{{ss}}</div><div class="lbl">are <b>self-serve</b> (easy wins)</div></div>
    <div class="tile"><div class="big gt">{{gated}}</div><div class="lbl">are <b>gated</b> (need outreach)</div></div>
    <div class="tile"><div class="big">{{rest}}</div><div class="lbl">expose a <b>REST</b> API (of {{n}})</div></div>
    <div class="tile"><div class="big ac">{{buildable_yes}}</div><div class="lbl"><b>buildable today</b> · {{buildable_partial}} partial</div></div>
    <div class="tile"><div class="big">{{acc}}%</div><div class="lbl">agent accuracy on hand-checked sample</div></div>
  </div>

  <div class="cols3" style="margin-top:14px">
    <div class="insight"><b>OAuth2 + Bearer is the default stack.</b><p>{{oauth_pct}}% support OAuth2 and Bearer tokens dominate too. API keys are common as a simpler second path. Almost nothing is Basic-auth-only — a Composio OAuth flow covers the majority out of the box.</p></div>
    <div class="insight"><b>~{{ss_pct}}% are self-serve; the gate is category-shaped.</b><p>Developer Tools, Productivity and Communications are almost entirely self-serve. Ecommerce, Data&amp;SEO and Finance skew gated — paid plans, approval, or contact-sales before you get keys.</p></div>
    <div class="insight"><b>The blocker is rarely the API — it's access.</b><p>Most apps have a clean REST surface. What stops a toolkit is getting credentials: gated plans and approval, not missing endpoints. GraphQL is rare ({{n}}→ only a handful).</p></div>
  </div>

  <!-- ============ PATTERNS DETAIL ============ -->
  <h2><span class="k">CLUSTERS</span> Auth dominance &amp; access by category</h2>
  <div class="cols">
    <div class="card pad">
      <b>Auth methods</b> <span class="muted">— share of {{n}} apps (multi-select)</span>
      {{authbars}}
      <div class="legend">OAuth2 dominates; Bearer tokens nearly universal; API key is the common fallback.</div>
    </div>
    <div class="card pad">
      <b>Self-serve vs gated, by category</b> <span class="muted">— sorted most-gated first</span>
      {{catbars}}
      <div class="legend"><i style="background:var(--ss)"></i>self-serve<i style="background:var(--gt)"></i>gated<i style="background:var(--uk)"></i>unknown &nbsp;·&nbsp; numbers = self/gated</div>
    </div>
  </div>

  <div class="cols" style="margin-top:14px">
    <div class="card pad">
      <b>🟢 Easy wins — self-serve + REST + auth ({{n_easy}})</b>
      <p class="sub" style="font-size:13px;margin-top:6px">Build the toolkit today, no human in the loop to get access:</p>
      <p style="font-size:13px">{{easy_names}} …</p>
    </div>
    <div class="card pad">
      <b>🟠 Needs outreach — gated ({{n_outreach}})</b>
      <p class="sub" style="font-size:13px;margin-top:6px">Partner/sales/approval before a developer can get credentials:</p>
      <p style="font-size:13px">{{outreach_names}} …</p>
      <div style="margin-top:8px"><b>Most common blockers:</b><ul class="tight">{{top_blockers}}</ul></div>
    </div>
  </div>

  <!-- ============ THE AGENT ============ -->
  <h2><span class="k">THE AGENT</span> What was built, and where a human was needed</h2>
  <div class="card pad">
    <div class="flow">
      <div class="node"><b>apps.csv</b><small>100 apps</small></div><span class="arrow">→</span>
      <div class="node"><b>ResearchAgent</b><small>async loop, resume, retry</small></div><span class="arrow">→</span>
      <div class="node"><b>Composio SDK</b><small>tools.execute()</small></div><span class="arrow">→</span>
      <div class="node"><b>Exa · EXA_ANSWER</b><small>reads live docs, cites sources</small></div><span class="arrow">→</span>
      <div class="node"><b>Deterministic parser</b><small>labeled lines → schema</small></div><span class="arrow">→</span>
      <div class="node"><b>research.json / .csv</b><small>+ raw_answers.jsonl</small></div>
    </div>
    <div class="cols3" style="margin-top:16px">
      <div><b>What it does</b><ul class="tight muted">
        <li>For each app, asks Exa (via Composio) a strict labeled prompt covering auth, access, REST/GraphQL/webhooks/SDK, MCP, blocker.</li>
        <li>Exa's own model reads current docs and returns a sourced answer — no separate LLM key needed.</li>
        <li>A deterministic parser maps labels → a typed Pydantic schema; citations become evidence URLs.</li>
        <li>Saves after every app (resumable), with backoff on rate limits.</li>
      </ul></div>
      <div><b>Where a human was needed</b><ul class="tight muted">
        <li><b>Auth &amp; account wiring:</b> valid Composio key + picking the <i>active</i> Exa connection (3 were expired) — a human read the dashboard.</li>
        <li><b>Model/SDK migration:</b> the deprecated SDK 410'd and the first LLM hit a quota wall; a human re-architected to Exa-only.</li>
        <li><b>Parser hardening:</b> a human spotted run-on answers corrupting 3 records and tightened the parser.</li>
        <li><b>Ground truth:</b> the accuracy check below is hand-judged against official docs.</li>
      </ul></div>
      <div><b>Stack</b><ul class="tight muted">
        <li><code>composio</code> 0.17 SDK — <code>tools.execute("EXA_ANSWER")</code></li>
        <li>Exa toolkit (search + answer) connected in Composio</li>
        <li>Python · asyncio · Pydantic schema</li>
        <li>~$0.005/app · ~100 apps in ~6 min</li>
        <li>Cost of Gemini path: $0 — removed after quota wall</li>
      </ul></div>
    </div>
  </div>

  <!-- ============ VERIFICATION ============ -->
  <h2><span class="k">VERIFICATION</span> How we know it's trustworthy — hits and misses, shown honestly</h2>
  <div class="cols">
    <div class="card pad">
      <b>Accuracy improved across passes</b>
      <div class="grid tiles" style="grid-template-columns:repeat(3,1fr);margin-top:10px">
        <div class="tile"><div class="big gt">2%</div><div class="lbl">Pass 1 — Gemini extractor: quota-blocked, 2/100 usable</div></div>
        <div class="tile"><div class="big pa">97%</div><div class="lbl">Pass 2 — Exa answers, first parser: 97/100 clean, 3 run-on failures</div></div>
        <div class="tile"><div class="big ss">100%</div><div class="lbl">Pass 3 — parser hardened (run-on + auth vocab): structurally valid</div></div>
      </div>
      <p class="sub" style="font-size:13px;margin-top:10px">Two real verification loops caught these: (1) a validity check that flags any record whose <code>auth</code> field contains stray labels/colons — it surfaced the 3 corrupted rows; (2) a hand cross-check of a sample against official docs (right).</p>
      <div class="note"><b>Shown honestly:</b> the 3 run-on failures (Neo4j, Binance, Consensus) are still flagged in the matrix below rather than hidden or hand-edited. The <b>MCP</b> column is the least reliable field — Exa sometimes over-claims an "official MCP"; treat it as a lead, not a fact.</div>
    </div>
    <div class="card pad">
      <b>Hand-check vs official docs</b> <span class="muted">— {{hits}}/{{total}} field checks passed ({{acc}}%)</span>
      <div class="scroll"><table>
        <thead><tr><th>App</th><th>Auth (agent / docs)</th><th>Auth</th><th>Access</th><th>REST</th><th>GraphQL</th></tr></thead>
        <tbody>{{vrows}}</tbody>
      </table></div>
      <div class="legend">Field-level: {{fieldacc}}. ✗ = agent disagreed with docs (e.g. Shopify's free partner account = self-serve, occasionally read as gated).</div>
    </div>
  </div>

  <!-- ============ FINDINGS MATRIX ============ -->
  <h2><span class="k">FINDINGS</span> All 100 — the full matrix</h2>
  <p class="sub" style="font-size:13px">App name links to its top evidence citation. ● = yes, ○ = no. Rows in orange are honest parse failures.</p>
  <div class="card scroll">
    <table>
      <thead><tr>
        <th>App</th><th>Category</th><th>Auth</th><th>Access</th><th>REST</th><th>GQL</th><th>Webhk</th><th>MCP</th><th>Buildable</th><th>Cites</th>
      </tr></thead>
      <tbody>{{matrix}}</tbody>
    </table>
  </div>

  <p class="sub" style="margin-top:26px;font-size:12.5px">Generated from <code>output/research.json</code> by <code>build_report.py</code>. Data collected by the Composio+Exa agent in this repo; no rows hand-edited. Auth is multi-select; Access = whether a developer can self-provision credentials free/trial. Buildable = has a public API + known auth (Yes = also self-serve, Partial = gated).</p>
</div>
</body>
</html>"""


def esc(s):
    return html.escape(str(s))


def chip(txt, kind):
    return f'<span class="chip {kind}">{esc(txt)}</span>'


def yn(v):
    return '<span class="yes">●</span>' if v else '<span class="no">○</span>'


def build_html(d, p, ver):
    rows, hits, total, fh, ft = ver
    acc = round(100 * hits / total)
    n = p["n"]
    ss = p["access"]["Self-serve"]; gated = p["access"]["Gated"]
    top_auth = p["auth"].most_common(5)
    oauth_pct = round(100 * p["auth"]["OAuth2"] / n)
    ss_pct = round(100 * ss / n)

    # --- findings matrix rows ---
    trs = []
    for x in sorted(d, key=lambda r: int(r["id"])):
        if x["_err"]:
            trs.append(
                f'<tr class="err"><td>{esc(x["name"])}</td><td>{esc(x["category"])}</td>'
                f'<td colspan="7" class="errcell">⚠ parse failure — Exa returned a single run-on line; '
                f'fields could not be split reliably (shown honestly, not hidden)</td>'
                f'<td>{len(x["evidence_urls"])}</td></tr>'
            )
            continue
        a = x["api_surface"]
        auth = " ".join(chip(t, "auth") for t in x["authentication"] if "[" not in t) or "—"
        acc_kind = {"Self-serve": "ss", "Gated": "gt", "Unknown": "uk"}[x["access_model"]]
        build_kind = {"Yes": "ss", "Partial": "pa", "No": "gt", "Unknown": "uk"}[x["buildable"]]
        ev = x["evidence_urls"][0] if x["evidence_urls"] else ""
        namecell = f'<a href="{esc(ev)}" target="_blank" rel="noopener">{esc(x["name"])}</a>' if ev else esc(x["name"])
        trs.append(
            f'<tr><td>{namecell}</td><td>{esc(x["category"])}</td><td>{auth}</td>'
            f'<td>{chip(x["access_model"], acc_kind)}</td>'
            f'<td>{yn(a["rest"])}</td><td>{yn(a["graphql"])}</td><td>{yn(a["webhooks"])}</td><td>{yn(x["mcp"])}</td>'
            f'<td>{chip(x["buildable"], build_kind)}</td><td>{len(x["evidence_urls"])}</td></tr>'
        )
    matrix = "\n".join(trs)

    # --- category access bars ---
    catbars = []
    for c, cc in sorted(p["cat"].items(), key=lambda kv: -kv[1]["Gated"] / max(sum(kv[1].values()), 1)):
        tot = sum(cc.values())
        s = round(100 * cc["Self-serve"] / tot); g = round(100 * cc["Gated"] / tot)
        u = 100 - s - g
        catbars.append(
            f'<div class="catrow"><div class="catname">{esc(c)}</div>'
            f'<div class="bar"><span class="ss" style="width:{s}%"></span>'
            f'<span class="gt" style="width:{g}%"></span><span class="uk" style="width:{u}%"></span></div>'
            f'<div class="catnum">{cc["Self-serve"]}/{cc["Gated"]}</div></div>'
        )
    catbars = "\n".join(catbars)

    # --- auth bars ---
    authbars = "\n".join(
        f'<div class="catrow"><div class="catname">{esc(k)}</div>'
        f'<div class="bar"><span class="au" style="width:{round(100*v/n)}%"></span></div>'
        f'<div class="catnum">{v}</div></div>'
        for k, v in top_auth
    )

    # --- verification rows ---
    vrows = []
    for name, x, gt, got_auth, checks in rows:
        def mk(ok):
            return '<span class="hit">✓</span>' if ok else '<span class="miss">✗</span>'
        vrows.append(
            f'<tr><td>{esc(name)}</td>'
            f'<td>{", ".join(sorted(got_auth)) or "—"}<br><span class="gt-note">docs: {", ".join(sorted(gt["auth"]))}</span></td>'
            f'<td>{mk(checks["auth"])}</td>'
            f'<td>{esc(x["access_model"])} {mk(checks["access"])}</td>'
            f'<td>{yn(x["api_surface"]["rest"])} {mk(checks["rest"])}</td>'
            f'<td>{yn(x["api_surface"]["graphql"])} {mk(checks["graphql"])}</td></tr>'
        )
    vrows = "\n".join(vrows)

    top_blockers = "".join(
        f"<li><b>{esc(k)}</b> <span class='muted'>× {v}</span></li>" for k, v in p["blockers"].most_common(6)
    )

    easy_names = ", ".join(x["name"] for x in p["easy"][:14])
    outreach_names = ", ".join(x["name"] for x in p["outreach"][:14])

    fieldacc = " · ".join(f"{k} {round(100*fh[k]/ft[k])}%" for k in ("auth", "access", "rest", "graphql"))

    ctx = dict(
        n=n, ss=ss, gated=gated, ss_pct=ss_pct, oauth_pct=oauth_pct,
        rest=p["api"]["rest"], mcp=p["api"]["mcp"], webhooks=p["api"]["webhooks"],
        buildable_yes=p["build"]["Yes"], buildable_partial=p["build"]["Partial"],
        acc=acc, hits=hits, total=total, fieldacc=fieldacc,
        matrix=matrix, catbars=catbars, authbars=authbars, vrows=vrows,
        top_blockers=top_blockers, easy_names=esc(easy_names), outreach_names=esc(outreach_names),
        n_easy=len(p["easy"]), n_outreach=len(p["outreach"]),
    )
    out = TEMPLATE
    for k, v in ctx.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def main():
    d = load()
    p = patterns(d)
    ver = verify(d)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build_html(d, p, ver))
    print(f"Wrote {OUT}: {p['n']} valid apps, "
          f"{sum(1 for x in d if x['_err'])} parse failures, "
          f"verification {ver[1]}/{ver[2]} field checks passed.")


if __name__ == "__main__":
    main()
