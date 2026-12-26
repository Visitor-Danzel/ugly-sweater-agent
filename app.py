#!/usr/bin/env python3
"""Ugly Sweater Agent — a gloriously tacky personal agent on a Fly.io Sprite.

It reads your GitHub world through a Sprites connector (the token never
enters the Sprite; every call goes through the connector gateway), then
knits you a daily briefing: what needs attention, in what order, and how
ugly today's sweater is. Pure Python standard library, zero dependencies.
"""
import json
import os
import re
import urllib.request
import urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))

# Sprites connector gateway. Sprites 2: http://sprite.internal/v1/gateway
# Sprites 1: https://api.sprites.dev/v1/gateway . Override with GATEWAY_BASE.
GATEWAY_CANDIDATES = [
    os.environ.get("GATEWAY_BASE", "").rstrip("/"),
    "http://sprite.internal/v1/gateway",
    "https://api.sprites.dev/v1/gateway",
]
GITHUB_CONNECTION_ID = os.environ.get("GITHUB_CONNECTION_ID", "")


def http_json(url, timeout=8):
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                "User-Agent": "ugly-sweater-agent"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def discover_github():
    """Find (gateway_base, connection_id) for the GitHub connector."""
    if GITHUB_CONNECTION_ID:
        for base in GATEWAY_CANDIDATES:
            if base:
                return base, GITHUB_CONNECTION_ID
    for base in GATEWAY_CANDIDATES:
        if not base:
            continue
        for list_url in (base + "/list", base.rsplit("/gateway", 1)[0] + "/gateway/list"):
            try:
                data = http_json(list_url, timeout=5)
            except Exception:
                continue
            conns = data.get("connections") or data.get("connectors") or []
            if isinstance(data, list):
                conns = data
            for c in conns:
                provider = str(c.get("provider") or c.get("name") or "").lower()
                if "github" in provider:
                    cid = c.get("id") or c.get("connection_id") or ""
                    if cid:
                        return base, str(cid)
    return None, None


def gh(base, cid, path):
    return http_json(f"{base}/github/{cid}{path}")


def fetch_github_briefing():
    base, cid = discover_github()
    if not base:
        return None
    me = gh(base, cid, "/user")
    repos = gh(base, cid, "/user/repos?sort=pushed&per_page=30")
    login = me.get("login", "")
    issues = []
    try:
        q = f"assignee:{login}+state:open" if login else "state:open"
        found = gh(base, cid, f"/search/issues?q={q}&per_page=20")
        issues = found.get("items", []) if isinstance(found, dict) else []
    except Exception:
        issues = []
    return {"me": me, "repos": repos if isinstance(repos, list) else [],
            "issues": issues, "via": "Sprites GitHub connector"}


DEMO = {
    "me": {"login": "demo-knitter", "name": "Demo Knitter (connector not connected yet)"},
    "repos": [
        {"name": "reindeer-tracker", "full_name": "demo/reindeer-tracker",
         "open_issues_count": 3, "pushed_at": "2026-12-25T10:00:00Z",
         "description": "Tracks one very suspicious reindeer.", "stargazers_count": 12},
        {"name": "sweater-lint", "full_name": "demo/sweater-lint",
         "open_issues_count": 1, "pushed_at": "2026-12-20T10:00:00Z",
         "description": "Lints your knitwear for excessive taste.", "stargazers_count": 4},
    ],
    "issues": [
        {"title": "Pom-pom falls off on Tuesdays", "html_url": "#",
         "repository_url": "https://api.github.com/repos/demo/sweater-lint",
         "created_at": "2026-12-24T09:00:00Z", "labels": [{"name": "bug"}]},
    ],
    "via": "demo data (connect the GitHub connector to go live)",
}


def days_ago(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return max(0, (datetime.now(timezone.utc) - dt).days)
    except Exception:
        return 999


def knit_briefing(data):
    """The agent's brain: score, rank, and narrate. No LLM key required."""
    repos, issues = data["repos"], data["issues"]
    actions = []
    for it in issues:
        age = days_ago(it.get("created_at", ""))
        labels = [l.get("name", "") for l in it.get("labels", [])]
        score = 50 + min(age, 30) + (25 if "bug" in labels else 0)
        repo = it.get("repository_url", "").rstrip("/").split("/")[-1]
        actions.append({"score": score, "kind": "issue",
                        "text": f"🧶 [{repo}] {it.get('title','(untitled)')} — open {age}d"
                                + (" · labelled bug, extra itchy" if "bug" in labels else ""),
                        "url": it.get("html_url", "#")})
    for r in repos:
        stale = days_ago(r.get("pushed_at", ""))
        open_n = r.get("open_issues_count", 0)
        if open_n and stale >= 7:
            actions.append({"score": 30 + open_n * 4 + min(stale, 20), "kind": "repo",
                            "text": f"🎄 {r.get('full_name')} has {open_n} open issue(s) and "
                                    f"hasn't been touched in {stale}d — it's growing tinsel.",
                            "url": r.get("html_url", "#")})
        elif stale >= 30 and not r.get("archived"):
            actions.append({"score": 15 + min(stale // 10, 15), "kind": "repo",
                            "text": f"❄️ {r.get('full_name')} untouched for {stale}d. "
                                    f"Either knit it or gift it away.",
                            "url": r.get("html_url", "#")})
    actions.sort(key=lambda a: -a["score"])
    top = actions[:7]
    total_open = sum(r.get("open_issues_count", 0) for r in repos)
    # Sweater ugliness: deterministic from the day + workload. Tacky on purpose.
    seed = datetime.now(timezone.utc).timetuple().tm_yday + total_open * 7 + len(issues) * 13
    patterns = ["reindeer with googly eyes", "tinsel avalanche", "pom-pom explosion",
                "plaid-on-plaid crime scene", "glitter gingerbread army",
                "blinking LED snowman (batteries included, dignity not)"]
    colors = ["mustard + magenta", "lime + burgundy", "orange + teal",
              "hot pink + forest green", "purple + traffic-cone orange"]
    sweater = {"pattern": patterns[seed % len(patterns)],
               "colors": colors[seed % len(colors)],
               "ugliness": 6 + (seed % 5)}  # 6..10, never tasteful
    if not top:
        verdict = "Nothing is on fire. Your repos are cozier than this sweater. Suspicious."
    elif top[0]["score"] >= 80:
        verdict = "One item is screaming louder than the sweater. Do that one first."
    else:
        verdict = "A manageable pile. Knit through it top-down, cocoa in hand."
    return {"actions": top, "verdict": verdict, "sweater": sweater,
            "stats": {"repos": len(repos), "open_issues_total": total_open,
                      "assigned_open": len(issues)}}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>🧶 Ugly Sweater Agent</title><style>
*{box-sizing:border-box}body{margin:0;font-family:Georgia,serif;color:#fff8e7;
background:repeating-linear-gradient(45deg,#7a1020 0 28px,#14532d 28px 56px,#7a1020 56px 84px,#b45309 84px 112px)}
.wrap{max-width:820px;margin:0 auto;padding:28px 18px 60px}
.card{background:rgba(20,10,10,.88);border:6px dashed #facc15;border-radius:22px;
padding:26px 28px;box-shadow:0 0 0 6px #14532d,0 18px 50px rgba(0,0,0,.55)}
h1{margin:0;font-size:clamp(30px,6vw,52px);text-shadow:3px 3px 0 #14532d,-2px -2px 0 #b45309}
.sub{color:#fde68a;font-style:italic}
.badge{display:inline-block;background:#facc15;color:#7a1020;font-weight:bold;
padding:4px 12px;border-radius:999px;transform:rotate(-2deg)}
li{margin:12px 0;font-size:18px;line-height:1.45}a{color:#93c5fd}
.sweater{font-size:20px;background:repeating-linear-gradient(90deg,#7a1020 0 18px,#14532d 18px 36px);
border:3px dotted #fff;border-radius:14px;padding:14px 18px}
button{font:inherit;font-weight:bold;background:#facc15;color:#7a1020;border:4px solid #14532d;
border-radius:999px;padding:10px 22px;cursor:pointer}button:hover{transform:rotate(-1deg) scale(1.04)}
.foot{color:#e7e5e4;font-size:14px;margin-top:18px}
.snow{position:fixed;inset:0;pointer-events:none;overflow:hidden}
.snow i{position:absolute;top:-10px;color:#fff;animation:fall linear infinite}
@keyframes fall{to{transform:translateY(110vh) rotate(360deg)}}
</style></head><body><div class="snow" id="snow"></div><div class="wrap"><div class="card">
<span class="badge">Hack-mas 2026 · runs on a Sprite</span>
<h1>🧶 Ugly Sweater Agent</h1>
<p class="sub">A gloriously tacky personal agent. It reads your GitHub through a
Sprites connector — the token never enters the Sprite — and knits your day into
one prioritised briefing. No API keys were harmed (or purchased).</p>
<p id="who">Knitting your briefing…</p>
<div class="sweater" id="sweater">🧥 Measuring today's sweater…</div>
<h2>🎯 Do these, in this order</h2><ol id="actions"></ol>
<p id="verdict" style="font-size:19px"></p>
<button onclick="load()">↻ Re-knit briefing</button>
<p class="foot" id="foot"></p>
</div></div><script>
const snow=document.getElementById('snow');
for(let i=0;i<70;i++){const s=document.createElement('i');s.textContent='❄';
s.style.left=Math.random()*100+'vw';s.style.fontSize=(10+Math.random()*18)+'px';
s.style.animationDuration=(6+Math.random()*9)+'s';s.style.animationDelay=(-Math.random()*10)+'s';
snow.appendChild(s)}
async function load(){
 const r=await fetch('/api/briefing');const d=await r.json();
 document.getElementById('who').innerHTML='👋 <b>'+d.me+'</b> · '+d.stats.repos+
  ' repos · '+d.stats.open_issues_total+' open issues · '+d.stats.assigned_open+' assigned to you';
 document.getElementById('sweater').innerHTML='🧥 Today\\'s sweater: <b>'+d.sweater.pattern+
  '</b> in '+d.sweater.colors+' — ugliness <b>'+d.sweater.ugliness+'/10</b> '+
  '🧶'.repeat(Math.ceil(d.sweater.ugliness/2));
 const ol=document.getElementById('actions');ol.innerHTML='';
 if(!d.actions.length)ol.innerHTML='<li>Nothing. Put your feet up. 🎅</li>';
 d.actions.forEach(a=>{const li=document.createElement('li');
  li.innerHTML='<a href="'+a.url+'" target="_blank" rel="noopener"></a>';
  li.querySelector('a').textContent=a.text;ol.appendChild(li)});
 document.getElementById('verdict').textContent='🗣️ Agent says: '+d.verdict;
 document.getElementById('foot').textContent='Data via: '+d.via+' · generated '+d.generated_at+
  ' · Built during Hack-mas 2026 on Fly.io Sprites.';
}
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_body(self, body, ctype):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/api/briefing"):
            try:
                data = fetch_github_briefing()
            except Exception as e:
                data = None
                err = str(e)[:200]
            if not data:
                data = DEMO
            brief = knit_briefing(data)
            brief.update({"me": data["me"].get("login", "?"),
                          "via": data["via"],
                          "generated_at": datetime.now(timezone.utc).isoformat()})
            self.send_body(json.dumps(brief, ensure_ascii=False), "application/json")
        elif self.path.startswith("/healthz"):
            self.send_body('{"ok":true}', "application/json")
        else:
            self.send_body(PAGE, "text/html; charset=utf-8")


if __name__ == "__main__":
    print(f"Ugly Sweater Agent knitting on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
