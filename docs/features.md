# Features in detail

What each part of SecondHandler does, in full. The [README](../README.md) has the overview.

- **Search agents**: build a search with willhaben's own filters, or paste a search link or type a search term for
  another supported site (kleinanzeigen.de, Shpock, Vinted, Preisjäger, eBay, Facebook Marketplace; see "Supported platforms"); one agent can
  watch several sites at once (the same search term and price range on each) and several search terms (add them and
  tick the sites in the agent's settings), and get notified about new listings and price drops, usually much faster
  than the sites' e-mail alerts. Hits open in a detail view inside the dashboard.
  Optionally Claude screens every new hit against a description of what you're looking for (right item? good deal?
  predefined reasons such as "accessory only" or "wrong variant"), a rule-based scam check flags suspicious offers,
  and an agent can push only ads at least a chosen percentage below the lowest new price on Geizhals;
  only hits that pass reach your phone, the others go to their own "Filtered out" list instead of New. Agents check
  at irregular, human-like intervals and slow down at night.
  A search agent can also be created from a finished product search: it then runs all of that search's keyword
  searches on every check and drops new ads over the plan's budget or with an exclusion word before they are stored.
  **Auto-buy** (opt-in per agent, willhaben PayLivery "buy now"): a hit that passes the agent and costs at most your
  maximum (item, shipping and buyer protection) is bought after a two-minute countdown that a Telegram button or the
  jobs list cancels; the price is checked again right before buying. The **search agent simulator** replays an
  agent's past hits and test ads Claude writes for it, and shows whether each would have been a hit, pushed and bought.
- **Chats**: your willhaben conversations, synced live. Claude drafts replies in your style and nothing is sent
  until you click. A draft answers exactly what the buyer asked (it never asks back what they already said, and ends
  with a question only when the next step needs their decision), and your rules are boundaries, not text to recite:
  "no warranty, private sale" is said only when a buyer asks for a warranty or a return. Your style comes from the
  messages you typed yourself: a profile Claude derives from them on request (Settings → Selling → My rules → Writing
  style, editable) plus the most characteristic ones as examples. What you told the other buyers of the same ad
  ("works fine", "only this one") is known in every chat of that ad; prices and agreements with others stay private.
  For your own ads you can opt in to automatic answers to simple questions, with a minimum price
  Claude never goes below, human-like timing and read receipts; your thumbs-up/down feedback goes into later answers. Chats you are done with can
  be hidden (they come back when the other person writes again) or deleted, which deletes them on willhaben too
  (Vinted chats are only removed from the app).
  Claude knows how many pieces of an ad are left and follows your selling preferences (both described below).
- **Create ads quickly**: drop in notes and photos and Claude writes the title, description and category. You also get
  a price suggestion from comparable listings and the product's spec sheet from Geizhals. Upload photos of several
  items at once and Claude sorts them into one draft per item. Publish directly on willhaben (free private ads; the
  category comes from willhaben's suggestion or your own pick). Claude also reads how many identical items you sell
  ("3 Stück" in the notes, identical items on the photos; the batch sorter counts them per group) and estimates the
  packed parcel size. A Pcs. field on every draft card corrects the count (yours wins; empty or 1 = one item).
  Publishing copies the count and the size to My ads; the size stays an estimate, and an automatic label purchase
  waits, until you confirm it in a shipment. A published draft links to its My ads entry and the sold page.
- **Kleinanzeigen too**: an own willhaben ad can also be posted on kleinanzeigen.de (My ads → List, or ticked when you
  publish). The copy there is reserved and activated with the willhaben ad; nothing is deleted on Kleinanzeigen by itself –
  the copy is deleted in My ads, and it stays listed there when the willhaben ad is gone. Posting runs through Kleinanzeigen's
  own ad form in the app's browser, once your Kleinanzeigen account is logged in (Settings → Platforms → Kleinanzeigen).
  The copy gets a price of its own: comparable ads on Kleinanzeigen are read when Claude writes the draft, and the
  card shows their range, Claude's price for the German market and what shipping from Austria to Germany costs.
- **Product search** (tab "Produktsuche"): describe what you need (item, size, budget, condition, location) and
  Claude plans a few searches, the app runs them anonymously on willhaben and on every other site switched on for it
  (Settings → Platforms), page after page up to the number of ads per site you choose (30 / 100 / 200 / 500), and
  Claude ranks every candidate in batches; the best offers appear while the next batch is still being ranked, each
  with a fit score, a short reason, red flags, the price bar and the scam check, and the offers Claude found unfitting
  stay folded below. The options (depth, ads per site, order, new/used, how far over the budget, a Geizhals limit,
  the sites and Claude's switches) fold behind a one-line summary under the description. While ranking, Claude also
  names each offer's product as one searches it on Geizhals – or, for an ad made of several products such as a
  self-built PC, its parts – and the app looks up the new price (for parts: their sum), so the list can sort by the
  discount on the new price ("Rabatt") and offers above a Geizhals limit fold away; a search agent created from the
  search (offered at the top of the result) keeps that limit. An optional photo check (on by default)
  shows Claude the photos of the best offers (at most 10) and weighs damage, wear, wrong variants, stock photos or a
  different item against what you care about (a scratch barely counts if you prefer the lower price). When the
  description leaves something open (e.g. whether scratches are fine for a lower price), Claude may ask up to three
  short questions; the searches already run meanwhile, and the answers steer the ranking, the photo check and a
  search agent created from the search. Toggles for unusual names (misspellings, nicknames, generic descriptions) and other categories
  (mis-categorised ads, bundles) dig for hidden deals; the depth (≈3 / 6 / 12 searches) is the number of willhaben
  requests, Claude is called two or three times (plan, ranking, photo check).
- **Purchase orders** ("Buy" on a product search result or in the ad viewer opens the buy dialog): the ad on the
  left, on the right a three-step buy dialog (step chips: how to buy, the maximum, start): how to buy (PayLivery with
  the ad's shipping price, a bank transfer or pickup, the PayLivery card is preselected when the setting asks for it),
  the maximum including shipping and, with PayLivery, willhaben's buyer protection fee of 4.5 % (min. € 0.99, max.
  € 49.99; the field always holds the asking price plus the shipping and fee of the chosen mode
  until you change it, a cleared field is refilled; one pill next to the field rates it as percent and level, and below
  it one price-fairness hint as on the product search card: the deal bar with the asking price and the maximum, whose
  ring you can drag to set the price, the cheapest and the most expensive comparable price at its ends, the level, the
  distance to the median of the comparable ads, and at most three chips for the cheapest, the lower-quartile and the
  median price when they lie below the asking price), and a summary with the start button. Explanations are tooltips. A
  preferred pickup time is asked only for pickup. The agent contacts the seller,
  negotiates as a buyer within your maximum and your rules, and then sends a PayLivery offer, your shipping address
  (bank transfer) or agrees a pickup appointment (added to your calendar if connected). When payment is due you get a
  push and a "Pay now!" card in the chat, and every order is listed under Purchases. **Nothing is paid automatically:**
  you pay in the willhaben app or with the PayLivery button, where the 3-D Secure approval happens on your phone, or you
  transfer the amount yourself and press Paid.
- **Direct search and price check** (same tab, "Direct search" next to the AI search): a search text lists the ads of
  every ticked site with their price position; paste an ad link of any supported site and see whether the price is cheap or expensive: a
  bar rated by the comparable listings of the **same item** (searched by its model on willhaben and on the ad's own
  site; same model, variant and generation by their titles, in any category, without accessories, extreme prices and
  ads in another condition; you can pick a category) when a used item has 5 or more, else by the ad's share of the
  Geizhals new price per your zones for used and new items (Settings → Search & prices; the condition the site states picks
  the zones), with the comparables' usual range drawn under the bar, and, on click, Claude's verdict. "Ask Claude"
  also finds the right Geizhals product when the automatic lookup has none; an ad made of several products (a
  self-built PC, a console with games) is priced as the sum of its parts, each listed with its new price. Also in the hit
  viewer, with the zone label and Claude's screening verdict on hit cards.
- **Your ads**: imported from your account, with a reminder before they expire. A list with a detail pane per ad and
  three toggles (Active, Deactivated, Sold / reserved, each with its count). Per ad: auto-renew when it expires,
  automatic answers with an instruction and a minimum price (switches and text save as you type), the number of pieces
  (next bullet), edit text and photos (Claude can propose a better text), deactivate, delete, mark sold or reserved
  in one click: here and on willhaben together, from the ad or from the buyer's chat (the sale page keeps the stock
  ledger and the notice drafts for the other buyers; a mark made on willhaben itself is picked up by the next update).
  Ads that expired longer ago than a cutoff (Settings → Selling → My ads, 30 days by default) move to Deactivated; the old copy
  of a renewed ad is never listed again and its chats use the new ad's settings.
- **Stock per ad** ("Lagerstand"): in My ads → detail pane → Pieces you enter how many identical items an ad offers
  (empty = one item; the list then shows "2/3 pcs", the pane "1 sold · 2 available"). Every sale is recorded on the sold
  page (from My ads or a chat): pieces, an optional total price (prefilled with the price agreed in the chat) and the
  buyer from your chats. Each sale has an Undo there, and the chat page shows what a buyer took. While pieces are
  left, the ad stays online on willhaben and keeps answering buyers as before, and the other buyers hear nothing. With
  the last piece the usual sold steps open: mark the ad sold on willhaben, notice drafts to the other buyers,
  automatic answers off, each on your click. Claude sees the remaining stock in chat drafts and automatic
  answers ("noch 2 von 3 Stück verfügbar", the price counts per piece), and an automatic answer that names more pieces
  than are left is held back for your approval. The stock lives only in the app, because willhaben has no quantity
  field: a new ad's text says "N Stück verfügbar, Preis pro Stück", but when the count changes you edit the live text
  yourself. A reservation stays ad-wide. Undoing the sale that sold an ad out lifts only the local sold status (willhaben
  cannot undo "sold"). A renewed ad keeps its stock, minimum price and parcel size, and sales on any of its copies count.
  A piece bought with PayLivery is recorded by itself once the buyer has paid (a cancelled purchase gives it back).
  willhaben takes the ad offline after a PayLivery sale; with pieces left the app puts it online again in the
  background – in place when willhaben offers that, otherwise as a new ad copied from it (title, text, price, category,
  photos, shipping and PayLivery option) – and sends a push. A reserved ad is left alone (it is still listed), and an
  ad you deactivate or delete in the app is never put back; after 48 h without the ad going offline nothing happens.
- **Selling preferences** (Settings → Selling → Selling preferences): your usual handover (pickup, shipping or both),
  who pays the shipping (the buyer, or included in the price), preferred delivery (parcel shop or locker, front door)
  and carrier, the payment ways you accept (bank transfer, PayLivery, cash) and free notes. Claude gets them as lines in
  every reply to a buyer of your ads (manual and automatic) and in every new or revised ad text, naming only what fits
  the handover: no shipping lines with pickup only, PayLivery only with shipping, cash only with pickup. They are sent
  with their defaults (pickup only, the buyer pays, all three payment ways) even if you never open the page, which
  shows what Claude gets. With PayLivery the buyer pays the shipping at willhaben, so "included in the price" applies
  to bank transfers. Your free-text rules (Settings → AI → My rules), the ad's own text and your instruction for
  an ad still apply on top and win where they disagree. The shipping card on a chat page starts with the preferred
  carrier and delivery, then the cheapest (in the default price sort), so its primary button follows the preference;
  the app's automatic choice of a shipping option and the publish form's handover start from it too.
  **Always on, no setting:**
  willhaben censors e-mail addresses and links in chat messages and ads, so Claude is told never to write one, even on
  request; an automatic answer containing one is held back, the chat composer warns about one in the open draft
  ("Check before sending"), and publishing an ad with one in its title or description is refused. Phone numbers are
  not treated as censored.
- **Shipping**: when a buyer sends an address, the app compares parcel prices of Post, GLS, Hermes and DPD and shows
  the nearest drop-off points. The label is bought only after the buyer has paid: you mark the payment (a buyer's
  "I have paid" only becomes a reminder to check your account), then approve the purchase on the chat page or with a
  push button, or let the app buy automatically under your rules (ad marked sold to this buyer, confirmed parcel size,
  price cap of 10 € unless you change it, chosen carriers, a stored payment card, a grace period to cancel, a daily
  limit; never an option against your delivery preference). A "→ Shop" option delivers to a parcel shop or locker near
  the buyer: the chat page lists the carrier's shops around the buyer's address, you pick one (the nearest unless you
  choose another) and it goes into the carrier's form; such labels are never bought automatically until the shop choice
  in the carrier's form is confirmed live. The purchase runs in the app's own browser with
  your stored payment card, a per-carrier playbook learned from the first run, code guards (price check, never
  insurance/newsletter/account changes) and a stop for bank confirmations. The label goes to a label printer
  (100×150 / 100×200 mm) or a normal printer over IPP, per carrier, with tray and crop settings; the carrier form in the
  remote browser stays as the manual fallback. One switch prints every label automatically (bought, downloaded from
  a carrier form, or from willhaben PayLivery), or none.
- **PayLivery**: willhaben's own notices in a chat (paid, label, shipped, delivered, payout, offers) are tracked for
  both roles, the willhaben label is downloaded (and printed when automatic printing is on), and each PayLivery step (accept or decline an offer, confirm receipt,
  buy or make an offer as a buyer, only with your confirmation) runs in the browser window with the API recording on,
  since willhaben's PayLivery calls are not documented yet.
- **Google Calendar** (optional): free times go into reply drafts, agreed appointments become calendar entries on a tap.
- **Telegram Mini App** (`/tg`, opened from the bot's menu button): the dashboard on the phone inside Telegram –
  hits with filters and bulk actions, chats with drafts, my ads and the sale page, new ads, product search and price
  check, purchases, search agents, the notification inbox and background jobs – in Telegram's own look and colours,
  signed in with your Telegram account (only the owner's chat id is let in).
- **Notifications** through Home Assistant (events always, phone pushes with action buttons: send / revise with Claude /
  discard) and/or a **Telegram bot** with the same buttons, feedback buttons, commands and a typing indicator. One
  Telegram message per matter: the draft, Claude's progress and the result are edited into the notification; a
  swipe-reply answers the chat without any button, Claude's alternative decisions for the situation (accept,
  counter-offer, hold the price …) are one-tap buttons, and a search hit can become a purchase order with one tap.
- **Connection watchdog**: tiles on the home page and a warning push when the willhaben login, Claude, Home Assistant,
  Telegram, live chat or disk space fails.
- **Polite by design**: every willhaben request goes through one shared rate limiter (minimum gap plus an
  hourly budget). Quiet hours slow the agents down at night. Nothing is ever written to willhaben without your click,
  and no confirm dialogs: every willhaben action is queued, shows a **Cancel** until it runs, and the irreversible ones
  (delete, sold, send a message, publish) wait a few seconds in the queue first, with an **Undo** notice.
- **Timeline** (opt-in, Settings → Timeline): what happened, for which ad, chat, search agent, product search or
  purchase. Every Claude call with its full prompt and answer, your actions (also via Telegram, Home Assistant, the API
  and MCP), background jobs, agent runs and notifications, each with its errors and duration; jobs and agent runs open
  up into their steps. A second switch records every willhaben request with its answer (cookies and tokens left out),
  for the timeline, an offline replay mode (`WH_REPLAY=1`) and redacted test fixtures. Both are off by default and kept
  until you switch on automatic deletion (days and/or a size). Neither ever goes into a bug report.
- **MCP server**, so Claude Desktop or Claude Code can use the agent as a tool.
- **Interface**: a collapsible sidebar with badges (new hits, unread chats, payments due), a notification inbox, live
  meters for Claude tokens this month and willhaben requests in the last hour (each with a popup: per task / per
  channel, the last 6 hours, the hourly budget), a command palette (Ctrl K or `/`), light and dark theme, and a phone
  layout with a bottom tab bar and list → detail screens.
- **Swiping and an agent's taste** (Hits → Swipe): right (♥) is a like – interesting, a good deal, but not one to
  buy: the verdict is kept for the agent's taste, the ad is not saved. Up (★) is a super like – you would buy it: the
  ad is saved. Left discards. "Refine with my swipes" in an agent's settings says in plain words what Claude understood
  you want, takes your correction as often as needed and, on "Apply to agent", stores the instruction for the
  screening.
- **Countries**: agents and the product search take a list of European countries (none = all). Sites of another
  country are not searched (willhaben, Shpock: Austria; Kleinanzeigen: Germany); on Vinted each seller's country is
  asked once and remembered, and an ad from elsewhere is held back (agents: Filtered; product search: passed over).
- **Shipping in an agent's rules**: "Price incl. shipping" lets the Geizhals % and the price range compare item +
  shipping; "Limit the shipping" holds back hits whose shipping costs more than a maximum.
- **Search again with feedback**: a finished product search takes feedback ("only the Pro model, no dealers") and
  runs a second time, planned from the first run's results and the feedback.

## Settings worth knowing

Settings → Selling → Selling preferences records how you usually sell (pickup or shipping, who pays the shipping,
preferred carrier and delivery, payment ways); Claude follows it in answers to your buyers and in new ad texts. The
free-text rules stay under Settings → AI → My rules; the same page holds your writing style: "Derive from my
messages" lets Claude describe how you write (address, length, tone, greetings, punctuation, dialect, emojis, typical
phrases) from at least five messages you typed yourself on willhaben, and every reply draft follows the profile (a
purchase order's negotiation keeps its own buyer persona), which you can edit like the rules.

Settings → Claude & usage shows the token usage per task, lets you pick a model per task (default: Opus for writing
listings, Sonnet for chat replies, screening, the product search and the style profile) and sets a monthly token limit (10 M by default)
for the sidebar meter. When the limit is reached the app can pause hit screening, switch every task to Haiku or only
notify you; chat drafts you ask for are never blocked. Your subscription is not billed per token either way.

The interface follows your browser's language (English or German). You can switch it in the account menu (the
avatar at the bottom of the sidebar) or under Settings → Language & appearance.

**Settings → Backup & restore** downloads everything (database, tokens, ad photos, optionally the willhaben login) as one
ZIP, optionally encrypted with a passphrase, and restores such a file after a preview and a confirm click. The file
contains your logins: keep it private. With the timeline or the willhaben recording switched on, the database also
holds Claude prompts and willhaben answers (chat texts, addresses).

**Requests to the sites:** the willhaben meter in the sidebar opens a summary (last hour per channel, the last 6 hours, the
hourly budget, which you can change right there) and links to `/stats/willhaben`. `/stats/requests` charts every request
the app sent in the last 1 h / 6 h / 24 h / 7 days: all sites together (bars by type, a row per site with its last hour
against its own budget, blocked answers, cache hits and a trend line) or one site (bars by type: search, ad detail,
other, on willhaben also chats & messages and my ads & account; willhaben also by channel: anonymous vs. logged-in
account vs. live chat), blocked answers highlighted. Only counts per minute are stored (no addresses, ids or texts), for
8 days. Home Assistant can read the same numbers from `GET /api/stats/requests?platform=all|willhaben|kleinanzeigen|…&range=24h`
(`&by=type|channel`); `GET /api/stats/willhaben?range=24h` keeps its shape. The meter leaves out failed live-chat
reconnects, which the rate limit does not pace; on the account channel a 403 ("blocked") is often just an expired login,
and on eBay a new visitor's first 403s are its bot protection warming up.

## Optional configuration (`.env`)

Every variable is optional. Values set in the dashboard win over the environment.

| Variable | Purpose |
|---|---|
| `DASHBOARD_PASSWORD`, `DASHBOARD_USER` | Login page for the dashboard (session cookie, optionally 30 days); API clients and the MCP server use HTTP basic auth with the same credentials (recommended) |
| `DASHBOARD_PORT` | Host port of the dashboard (default 8000) |
| `CLAUDE_CODE_OAUTH_TOKEN` | Claude token from `claude setup-token`, instead of signing in through the dashboard |
| `HA_URL`, `HA_TOKEN`, `HA_NOTIFY_SERVICE` | Home Assistant without the connect flow |
| `REQUEST_MIN_GAP_S`, `REQUESTS_PER_HOUR` | Rate limit for all willhaben requests (defaults 3 s, 240/h) |
| `PLATFORMS_ENABLED`, `PLATFORM_KLEINANZEIGEN_MIN_GAP_S`, `PLATFORM_KLEINANZEIGEN_PER_HOUR`, `KLEINANZEIGEN_API_AUTH` | Which other sites exist (default `willhaben,kleinanzeigen,shpock,vinted,preisjaeger,ebay,facebook`), kleinanzeigen's pacing (3 s, 120/h) and, in case the bundled ones stop working, the Kleinanzeigen app's API credentials (`user:password`); all also in Settings → Platforms |
| `PLATFORM_SHPOCK_MIN_GAP_S`, `PLATFORM_SHPOCK_PER_HOUR`, `PLATFORM_VINTED_MIN_GAP_S`, `PLATFORM_VINTED_PER_HOUR`, `PLATFORM_PREISJAEGER_MIN_GAP_S`, `PLATFORM_PREISJAEGER_PER_HOUR`, `PLATFORM_EBAY_MIN_GAP_S`, `PLATFORM_EBAY_PER_HOUR`, `PLATFORM_FACEBOOK_MIN_GAP_S`, `PLATFORM_FACEBOOK_PER_HOUR` | Pacing of the other sites (Shpock 4 s, 90/h; Vinted 8 s, 40/h; Preisjäger 4 s, 60/h; eBay 8 s, 40/h; Facebook 8 s, 60/h); also in Settings → Platforms |
| `DEFAULT_AGENT_INTERVAL_S`, `MIN_AGENT_INTERVAL_S`, `CHAT_POLL_INTERVAL_S` | Polling intervals |
| `VNC_PASSWORD`, `NOVNC_URL` | Optional noVNC view of the login browser (port 6080, LAN only). Without `VNC_PASSWORD` a random one is generated into `data/vnc-password` |
| `PROXY_VIA`, `PROXY_HOSTS` | Map hostnames (e.g. your HA domain) to a reverse-proxy container on a shared network |
| `WIREPROXY_BIN` | The wireproxy binary for the VPN of the anonymous requests (default `wireproxy`, part of the image); the configs are uploaded in Settings → VPN |
| `WH_REPLAY` | `1`: answer willhaben requests from the recorded ones (Settings → Timeline); unknown requests still go to willhaben. With `BROWSER_ENABLED=0` the app runs without any willhaben access for what was recorded |

See `.env.example` for all of them. Host-specific compose additions (extra networks, proxy settings) belong in
a `compose.override.yaml`. Compose merges it automatically, and it is git-ignored.

## Reporting a bug

**Report a bug** in the account menu opens a page where you describe what happened and click **Create report**. The app
builds an anonymised report from its own state: version, connection states, counts, recent warnings and errors
(with tracebacks) and, optionally, harmless settings. Tokens, passwords, e-mail addresses, phone numbers, IP addresses,
your server's host names (including other subdomains of your domain), people's names, carrier logins, chat
messages, addresses, ad titles (also from willhaben URLs) are removed, and ids become placeholders such as `ad#1`. Creating it costs no willhaben or Claude request, and the app never sends it anywhere: copy it or download
it as `.txt`/`.json` and share it yourself. Read it before sharing.

## Status

| Feature | Status |
|---|---|
| Search agents, hits, price drops, quiet hours, human pace | done |
| Search agent simulator (past hits and Claude's test ads) | done |
| Auto-buy (PayLivery buy-now after a countdown, per-agent maximum) | built and tested with fakes; **no real purchase yet** (Vinted not yet) |
| Search agents on kleinanzeigen.de (platform adapter framework) | built; the API answers were checked once live, **no agent has run against it for days yet** |
| Search agents on Shpock, Vinted and Preisjäger | built; searches and ad pages were checked once live (2026-10-12), **no agent has run against them for days yet** |
| Search agents on Facebook Marketplace (logged out, newest ~24 per search) | built; searches and listing pages were checked live (2026-10-15), **no agent has run against it for days yet** |
| Search agents on eBay (ebay.at, Buy It Now, located in Austria) | built; searches were checked live (2026-10-13), **no agent has run against it for days yet** |
| Claude screening of hits (with reasons), scam check | done (thresholds still being tuned on real hits) |
| willhaben login in the dashboard, session check, silent re-login | done |
| Chat sync (live), history, Claude reply drafts, sending, read receipts | done |
| Automatic replies (opt-in per ad, limits, minimum price, feedback) | done |
| Own ads: import, expiry reminders, deactivate, delete | done |
| Own ads: auto-renew (activate / republish) | built from willhaben's web app; the first real renewal is still to be observed |
| Own ads: edit text and photos, sold / reserved | built; saving is **not yet live-tested** |
| Ad drafts with Claude, comparable prices, Geizhals specs, batch upload | done |
| Publishing ads directly | done for free private ads with pickup (batch cards and single draft page, category picker); shipping/PayLivery built from the bundle but **not yet live-tested** (also when Selling preferences preset it) |
| Stock per ad: pieces on My ads and new ads, sales ledger with undo, selling piece by piece, stock in Claude's answers | built and tested with fakes; the stock is local to the app, so only the existing sold step on willhaben ("sold / reserved" above) is unverified |
| Stock per ad: PayLivery sales counted, the ad put online again (as a new ad) while pieces are left | built and tested with fakes; **not yet live-tested** (which status willhaben shows after a PayLivery sale, and copying a sold ad) |
| Selling preferences (handover, shipping costs, carrier, payment, notes) and the e-mail/link rule | done |
| Price check and product search (Produktsuche) | done (comparables of the same item by title, category selectable; Geizhals new price per offer, sums of parts) |
| Home Assistant events, pushes with action buttons | done |
| Telegram bot and Telegram Mini App | done (in daily use) |
| Google Calendar, parcel labels | built and tested with fakes; **not yet live-tested** |
| Paid status, label purchase approval and auto rules, label purchase in the browser, printing over IPP | built and tested with fakes and a fake IPP printer; **no live carrier checkout or real printer yet**; the parcel shop for "→ Shop" labels is looked up and passed to the form, but whether the carrier form takes it is **not live-tested** (so shop labels stay manual) |
| Purchase orders (buyer side): contact, negotiation, PayLivery offer, pay-now push, pickup appointments | built and tested with fakes; **not yet live-tested** |
| PayLivery notices and process (both roles) | built from the chat message types only; notice wording, label links and every action **unverified** – record them once (Settings → Platforms → willhaben → Advanced → API recording) |
| Connection watchdog, backup, bug report, request statistics | done |
| Timeline (Claude prompts and answers, actions, jobs), willhaben request recording, offline replay, fixture export | built and tested with fakes; **not yet used against live willhaben** |
| MCP server | done |

willhaben's interfaces used by the app are documented in `docs/willhaben-api.md`. To check a response shape, the
dashboard can record the built-in browser's requests (Settings → Platforms → willhaben → Advanced → API recording).

