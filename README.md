# SecondHandler

A self-hosted, Claude-powered assistant for second-hand marketplaces – willhaben.at first, plus Kleinanzeigen,
Vinted, Shpock, eBay, Preisjäger and Facebook Marketplace. It watches searches, judges which offers are good deals,
writes your ads and chat replies, and helps you buy and sell – from a web dashboard (English or German), a Telegram
Mini App and Home Assistant.

> [!WARNING]
> **Written entirely by AI (Claude).** It is tested, but correctness and safety are not guaranteed. It acts in your
> name: it can send chat messages and publish, edit and delete ads. Listings and messages from strangers reach
> Claude's prompts (**prompt injection**), so keep automatic replies to ads you are comfortable with and review what
> is sent. Use at your own risk.

| | |
|---|---|
| ![Home page with counters, connection status, latest hits and activity](docs/images/dashboard.png) | ![Search agents with their newest hits](docs/images/search-agents.png) |
| **Home**: counters, connection watchdog, latest hits | **Search agents**: screening, Geizhals limit, auto-buy |
| ![Hits with Claude's verdict, the Geizhals price zone and price drops](docs/images/hits.png) | ![Product search result with Claude's criteria, sorting and ranked offers](docs/images/product-search.png) |
| **Hits**: Claude's verdict, price zone, price drops | **Product search**: Claude plans, searches and ranks |
| ![Chat with a reply drafted by Claude](docs/images/chat.png) | ![Telegram Mini App: the hits list on a phone](docs/images/telegram.png) |
| **Chats**: Claude drafts, you send | **Telegram Mini App**: the dashboard on the phone |

*Demo data – all names, ads and photos are made up.*

## What it does

**Finding**
- **Search agents** watch searches on any supported site (willhaben's own filters, a pasted link or a keyword; one
  agent can cover several sites and terms) and push new ads and price drops, at human-like intervals.
- **Claude screening** judges every new hit against what you want; a **scam check**, a **Geizhals price rule**,
  **countries**, **distance** and **shipping limits** hold back the rest. Swipe hits to teach an agent your taste.
- **Product search**: describe what you need; Claude plans the searches, the app runs them on every site, Claude ranks
  the offers (with a photo check and the Geizhals new price) – and runs again with your feedback.
- **Price check** of any ad link against comparable listings and the new price.

**Buying**
- **Purchase orders**: the agent contacts the seller and negotiates within your maximum; you pay yourself
  (PayLivery, transfer or pickup). Optional **auto-buy** per agent, after a cancellable countdown.

**Selling**
- **Ads in minutes**: notes and photos in, Claude writes title, text and category, with a price suggestion; publish
  on willhaben and, if you like, on Kleinanzeigen too.
- **My ads**: auto-renew, edit, deactivate, mark sold or reserved, stock per ad, automatic answers with a minimum price.
- **Chats** (willhaben, Vinted, Kleinanzeigen) synced live; Claude drafts replies in your style, nothing goes out
  without your click unless you opt in per ad.
- **Shipping and PayLivery**: parcel prices and drop-off points, label purchase and printing, PayLivery steps tracked.

**Around it**
- Pushes through **Telegram** (with buttons and a Mini App) and/or **Home Assistant**; Google Calendar; an MCP server
  and a JSON/webhook API for AI agents; a timeline of every Claude call and action; backup, bug report, request stats.
- **Polite by design**: one rate limiter for all requests, quiet hours, every willhaben action queued with Cancel/Undo.

The full description of every feature, the settings and what is live-tested are in [docs/features.md](docs/features.md); what changed per release in
[CHANGELOG.md](CHANGELOG.md). Claude runs through the Claude Code CLI with your Claude subscription – no API key.

## Supported sites

| Site | Country | Search agents | Price check | Chats | Own ads | Live-tested |
|---|---|---|---|---|---|---|
| willhaben.at | AT | filters, link, keyword | yes | yes | yes | yes |
| kleinanzeigen.de | DE | link, keyword | yes | yes | posting a willhaben ad there | search yes, posting not yet |
| vinted.at / .de | EU | link, keyword | yes | yes | crosspost | search yes |
| shpock.com | AT | link, keyword | yes | – | – | search once |
| ebay.at | AT | link, keyword (Buy It Now, located in Austria) | yes | – | – | search once |
| preisjaeger.at | AT | link, keyword (shop deals) | yes | – | – | search once |
| facebook.com/marketplace | AT | link, keyword (logged out, newest ~24) | yes | – | – | search once |

Sites other than willhaben are off until switched on in Settings → Platforms, each with its own pacing. Adding a
site: [docs/platforms.md](docs/platforms.md).

## Quick start

Docker with Compose on a machine with a **home internet connection** (willhaben blocks datacenter IPs):

```bash
mkdir secondhandler && cd secondhandler
curl -fsSLO https://raw.githubusercontent.com/lumascet/secondhandler/master/compose.yaml
docker compose up -d
```

Open `http://<your-server>:8000`, then in Settings:

1. **Platforms → willhaben → Log in** in the app's own browser (the session is kept in `data/`).
2. **Claude → Sign in with Claude** and paste the code back.
3. Optional: **Telegram** (a bot from @BotFather) and/or **Home Assistant → Connect** for pushes.
4. **Search agents → New search agent.**

Set a dashboard password (`DASHBOARD_PASSWORD` in `.env`) – the app can write in your name. Update with
`docker compose pull && docker compose up -d`; build from source with `docker compose up -d --build`.

### Configuration

Everything is set in the dashboard; an optional `.env` (see [`.env.example`](.env.example)) overrides it. The common ones:

| Variable | Purpose |
|---|---|
| `DASHBOARD_PASSWORD`, `DASHBOARD_USER` | Login for the dashboard; API and MCP clients use the same credentials |
| `DASHBOARD_PORT` | Host port (default 8000) |
| `CLAUDE_CODE_OAUTH_TOKEN` | Claude token from `claude setup-token` instead of the dashboard sign-in |
| `HA_URL`, `HA_TOKEN`, `HA_NOTIFY_SERVICE` | Home Assistant without the connect flow |
| `REQUEST_MIN_GAP_S`, `REQUESTS_PER_HOUR` | willhaben's rate limit (3 s, 240/h) |
| `PLATFORMS_ENABLED`, `PLATFORM_<SITE>_MIN_GAP_S`, `PLATFORM_<SITE>_PER_HOUR` | Which sites exist and their pacing |
| `PROXY_VIA`, `PROXY_HOSTS` | Reach host names through a reverse-proxy container |

Host-specific additions belong in a git-ignored `compose.override.yaml`.

## Integrations

- **Home Assistant**: events `willhaben_hit`, `willhaben_price_drop`, `willhaben_message`, `willhaben_purchase`,
  `willhaben_sale`, `willhaben_paylivery`, … with `title`, `message`, `url`, `app_url`, `image` and the item's data;
  pushes with action buttons when a phone is picked in Settings.
- **MCP** (Claude Desktop / Claude Code): the app serves `/mcp`; create a token under Settings → AI agent, then
  `claude mcp add --transport http secondhandler https://<your-host>/mcp --header "Authorization: Bearer <token>"`.
  A local stdio variant runs `python -m app.mcp_server`.
- **AI agents**: events by pull (`/api/events`), stream or signed webhook; see [docs/agent-api.md](docs/agent-api.md).

Examples and every event and tool: [docs/integrations.md](docs/integrations.md).

## Privacy and safety

- **Reading never uses your login**: search agents, screening, price check and product search run as an anonymous
  visitor with their own cookies; only chats, your ads, publishing and buying use the logged-in browser.
- **VPN**: the anonymous requests can leave through WireGuard (e.g. a Mullvad config collection), per site, failing
  closed. Details: [docs/vpn.md](docs/vpn.md).
- **Nothing written without your click** (or your per-ad opt-in); nothing is paid automatically except an auto-buy
  you switched on.
- The bug report is anonymised and never sent anywhere by the app.

## Development

```bash
uv sync && uv run playwright install chromium
uv run pytest
uv run python -m app
```

- Source strings are English, German in `app/i18n/de/*.json` (`t("…")`, `{{ _("…") }}`); prompts stay German.
- Fixtures are real, redacted responses (`tests/redact_fixture.py`); never commit `data/`, `.env` or
  `compose.override.yaml`.
- `scripts/demo_screenshots.py` makes the screenshots from demo data, offline.
- **Releases**: raise the version in `app/__init__.py` and `pyproject.toml`, add its section on top of
  [CHANGELOG.md](CHANGELOG.md), push to master: CI tests, builds `ghcr.io/lumascet/secondhandler`, tags `vX.Y.Z` and
  publishes the release.
- willhaben's interfaces: [docs/willhaben-api.md](docs/willhaben-api.md); UI conventions: [docs/ui-guide.md](docs/ui-guide.md).

## Risks

- willhaben's terms forbid automated access; the app is sparing and backs off, but your account can be suspended.
- The sites' internal endpoints change without notice; errors show per agent.
- `claude -p` with a subscription token is meant for personal use.

---

SecondHandler is an independent project by lumascet and is not affiliated with willhaben, Vinted or any other site it talks to.
