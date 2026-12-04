# Account separation and the VPN

How the anonymous requests stay apart from your account and leave through WireGuard. The [README](../README.md) has the overview.

## Account separation (search agents never use your login)

Everything that only **reads** willhaben runs as an **anonymous visitor**, completely separate from your
willhaben account: search agents, the Claude screening of hits, the product search and price check (Produktsuche), the scam check
and the ad viewer. They use their own HTTP client (`app/willhaben/public.py`, `PublicClient`) with its own cookie
jar — never the cookies of the logged-in browser. That anonymous session is replaced by a fresh one every
6 hours and immediately after willhaben blocks a request (403/429), so a blocked or rate-limited search does
not touch your account. A test (`tests/test_anonymous_public.py`) fails if any of these modules imports the
logged-in session.

Only actions that need your account go through the logged-in browser (`app/willhaben/session.py`): chats and
replies, "Meine Anzeigen", publishing, reserving/sold, reactivating. Each of these happens on your click or for
ads where you switched automation on.

What is still shared: the **home IP address**, unless the anonymous requests go through the VPN (next section). That is
why *all* willhaben requests, anonymous and logged-in, go through one rate limiter with a minimum gap and an hourly
budget, and back off on 403/429.

## VPN for the anonymous requests (WireGuard)

The anonymous requests can leave through a WireGuard VPN instead of your home connection. That covers search agents,
the Claude screening, the price check, the product search and the ad viewer, with their photos. The logged-in browser
never uses it, so chats, your ads and publishing keep your own IP. Set it up in **Settings → Platforms → VPN** with one
of two uploads:

- **Config collection (.zip):** many configs, e.g. Mullvad's "all servers, Linux" download as it comes. The app uses
  one server (two when no single one suits every site) and only servers in EU countries, Austria first, then Germany
  and the neighbours, then the rest of the EU. Never one outside the EU: through a Swiss server eBay.at shows every price with Swiss VAT (+8.1 %), and
  the price checks would see drops that are none.
- **Dedicated profile (.conf):** one config, used as it is (also outside the EU: your choice).

Each site has its own switch, on its settings page and on the VPN page; Geizhals (product and new-price lookups) has
one on the VPN page, off by default. The first upload switches it on for willhaben; the others stay off until you
switch them on.

**One server for all, or two:** the sites with the switch on (and Geizhals with its switch) share one EU server.
A search in the background looks for one that every site answers: each site sends one search through a server with
its own client and checks (eBay up to 3 requests: its warm-up). When no single server answers them all, two share the
sites, each site on one that answers it (e.g. one for most sites and one for Preisjäger); when not even two cover
all, the pair that covers the most stays and the rest pause with a note until the next regular search. Searches run
every 6 hours (Settings → VPN, "Every … hours"; a regular search also changes the server now and then), on "Search
now", after an upload, when you switch a site on (it is asked through the server in use first), and when a site
refuses its server (403/429, a bot check) or gets no answer through it.

**In the background:** the search tests servers on tunnels of its own, beside the live ones, while the sites keep
working; it never starts a server that is in use. A site whose server refused it waits (its agent searches are
skipped without an error) until the search finds it one; the others go on. Every better result goes live at once
(a server found for the waiting site becomes the second connection) and the search goes on for a single server.
"Stop" ends it; what it found stays.

**Fast and frugal:** all EU servers in the collection are searched, Austria first, then the neighbours, random within
each tier; those a waiting site answered through lately first. A site is asked only while its answer can still
matter: the sites without a server first, then the one that refused most (one that has to wait for its budget lets
the next one go first). A server the pickiest site refuses costs one request; one a site refused lately (a day when
blocked, an hour for a rate limit, a bot check or no answer) is skipped without a request when that site's answer is
needed. Up to 8 tunnels start at once (no site request; a dead server shows within 5 s by its missing WireGuard
handshake) and up to 3 servers are asked at once, each site through one server at a time; a test request gives up
after 10 s, and a slow one (eBay's warm-up) stops as soon as its server can no longer help.

**Careful with failures:** a server without a handshake is marked dead for a day only at the end of a search, once
it failed again on its own and while the internet works (at most 10 per search); until then the search just leaves
it out. When three tunnels in a row (or half of the last ones) get no handshake, the search looks closer: if other
tunnels came up lately, your internet works, so a server in use that no longer gets through is dead and its sites
get another one; if none came up and the server in use does not get through either, your internet is down, so the
search stops, marks nothing and tries again 5 minutes later. Otherwise it goes on one tunnel at a time. A search
that ends with a run of servers without a handshake pauses no site for good but runs again 5 minutes later. When
nothing else is left, servers marked only for not answering are tried anyway.

Every test request counts towards the site's hourly budget: the search sends a site at
most a quarter of it an hour and never takes it past 90 % with the agents' requests; it waits for the site rather
than skipping it, and the page says for which one. Automatic searches start at least 5 minutes after the last one and
at most 3 an hour, and a site starts at most one between two regular searches. A restart resumes a search it cut
off. A dedicated profile is only tested, never swapped.

**Fail closed:** when a site's switch is on and there is no working server, or while the site waits for one, its
anonymous requests are not sent: search agents skip them without an error, a page that needs one says why, and the
connection tile on Home turns red when no search is looking for a server for it. They never fall back to your home
connection. "Forget blocks" gives every server a new chance and ends every pause.

How it works: each server in use runs as a [wireproxy](https://github.com/windtf/wireproxy) process (userspace
WireGuard, part of the image: no root, no tun device, no `NET_ADMIN`). It offers an HTTP proxy on `127.0.0.1` that
only the anonymous clients are given. Host names are resolved inside the tunnel. Before a server is tested, its
handshake and a `CONNECT` to a site check that it gets through, without sending an HTTP request to it. A switch-over
lets requests under way finish before the old server stops. A refused server does not trigger willhaben's (or
Geizhals') back-off, because those limiters are about your home IP.

Configs live in `DATA_DIR/wireguard` (readable only by the app) and are part of backups. All configs of one Mullvad
download share one key. The app never connects it twice to the same server (not even while an old connection still
finishes its requests), which would drop both connections. Connecting it to several different servers at once (the
ones in use and the ones under test) works: verified on 2026-10-15, a second wireproxy with the same key on another
server ran beside the live one for 2 min 40 s (past WireGuard's 120 s rekey), and 60 of 60 requests through the two
proxies, alternating every 5 s, were answered, each through its own exit, without disturbing the live tunnel. Give
the app its **own Mullvad device**: if the same key is also connected from another device to the same server, both
connections drop.
