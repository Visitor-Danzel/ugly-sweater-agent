# 🧶 Ugly Sweater Agent

A gloriously tacky personal agent built during **Fly.io Hack-mas 2026**
(Dec 26, 2026 – Jan 1, 2027), running on a **Fly.io Sprite** and reading
GitHub through a **Sprites connector** — the GitHub token never enters
the Sprite; every call goes through the connector gateway.

## What it does

Open the page and the agent knits your day into one briefing:

- 👋 Who you are, how many repos / open issues / issues assigned to you
- 🧥 **Today's sweater**: a deterministic pattern + colour clash + ugliness
  rating (6–10/10, never tasteful), derived from the day and your workload
- 🎯 **Do these, in this order**: assigned issues and stale repos scored and
  ranked (age, bug labels, open-issue pile-up, staleness), each linking
  straight to GitHub
- 🗣️ A one-line verdict, plus falling snow, because of course

No LLM API key, no dependencies: the agent's brain is a small scoring
engine in pure Python standard library. If the GitHub connector is not
connected yet, it clearly-labelled demo data is shown instead.

## Run it (on a Sprite)

1. Create a Sprite on the Fly.io free plan.
2. Add the **GitHub connector** (OAuth) and grant this Sprite access.
3. Copy `app.py` onto the Sprite and run:

   ```sh
   PORT=8080 python3 app.py
   ```

   The agent auto-discovers the GitHub connection via the connector
   gateway (`http://sprite.internal/v1/gateway` on Sprites 2,
   `https://api.sprites.dev/v1/gateway` on Sprites 1). Override with
   `GATEWAY_BASE` / `GITHUB_CONNECTION_ID` if needed.
4. Open the Sprite's HTTP URL. `GET /api/briefing` returns the same
   briefing as JSON; `GET /healthz` for health checks.

## Why ugly?

Hack-mas has a $1,000 Ugliest Sweater Award for "the most gloriously
tacky agent anyone builds: interface, design, concept." This agent
commits: plaid-on-plaid knit background, dashed gold borders, rotated
badges, emoji yarn balls — wrapped around a briefing that is genuinely
useful every morning.

Built with AI assistance during Hack-mas, as the rules allow.
