# Changelog

What changed in each release of SecondHandler, newest first. The pictures are in `docs/releases/v<version>/`;
every GitHub release takes its text from its section here.

## [SecondHandler 0.5.12](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.12)

A release about one design language for the whole app: every page follows the same rules – what needs you first,
every setting in one place, one word for one action, buttons as wide as their words, text beside every symbol – and
the pages most used were rebuilt along them, checked against drawn mockups on the desktop and the phone.

<p align="center"><img src="docs/releases/v0.5.12/hits.png" alt="The hits page: labelled filters, Swipe as the one primary button, cards with one price pill and their buttons at the foot" width="860"></p>

### Hits and chats

- **Hits**: every filter names itself (Showing, Search agent, Platform, Sort, Handover, Rating), the count is a
  badge; Swipe is the one primary button; three cards to a row with one price pill, Claude's verdict in its own line,
  the price drop and the condition; Save for later, Seen and Ignore at the card's foot, Sync in its status line;
  "still online" goes unsaid, only an ad that is gone says so; the select boxes appear after "Select". On the phone
  Filter · All seen · Swipe in equal columns, the filters behind "Filter".
- **Chats**: each live dot names its platform; what to show and the platform as labelled dropdowns, including
  "awaiting my reply"; one pill per row (Draft, or Your turn). In a chat the name stays whole, "open on willhaben" is
  a link, Info, Sync and Done carry their words on the phone too; the draft has Discard draft, Copy, Send and Revise.
- **One word per action** across the app and the Mini App: Sync (was Reload, Check availability, Update), Save for
  later, Platform (never "site"), Discard draft / Discard proposal.

### Selling

<p align="center"><img src="docs/releases/v0.5.12/ad-edit.png" alt="The edit page of an own ad: one Save naming the platforms, then Text, Price and Photos" width="860"></p>

- **One Save on an ad's edit page** for text, price and photos, named after the platforms the ad is on ("Save on
  willhaben and Vinted"); only what changed is sent, as one job. Claude's proposal and its questions in one box, the
  photos with ← Cover → and Remove in words.
- **The buyers' view shows the photos in full size**, as willhaben's own ad page does (it showed a ~10 KB preview).
- **The sale page**: the buyer in a labelled box, still changeable; "Not sold after all" a normal button.

### Search agents

<p align="center"><img src="docs/releases/v0.5.12/agent-settings.png" alt="A search agent's settings in a centered window: What is searched first, then Which ads count, Claude, notifications and buying" width="860"></p>

- **An agent's settings in a centered window**, in the order you think about it: What is searched, Which ads count,
  Claude screening, Notifications, Buy automatically. The name, its state and Pause in the head; one line under each
  switch, the long explanations behind "How it works"; Save and Delete always in sight.
- **The cards**: the state as a pill, new hits as a link, Check now, Settings and a quiet Pause in one row.
- **New agent**: one field for a search term or a search link.

### Settings

<p align="center"><img src="docs/releases/v0.5.12/settings-overview.png" alt="The settings overview: To do on top, eight groups by what you are doing, switched-off platforms folded" width="860"></p>

- **Eight groups by what you are doing**: Platforms (with quiet hours and the VPN), Buy, Selling, Chats, Shipping,
  Claude, Notifications, System. Renamed: Answers & chat list, API & webhook, Shipping & labels – the old names still
  find them in the search.
- **The overview**: "To do" on top like the start page, every section as a short row with its state; the sidebar
  shows the same states and folds the switched-off platforms too.
- A platform's VPN switch has one place, Settings → VPN; its page shows the state and "change →".

### Everywhere else

- No tiny buttons; a box has a title, never the grey uppercase label inside it.
- The collapsed sidebar has a word under every symbol.
- Product search: the options' summary as plain words, the cost in one line, "Use again". Swipe: a word under each
  button. Purchases: the empty state in the list. Simulator: labelled choices. Timeline, browser window, statistics
  and the bug report tidied along the same rules.

## [SecondHandler 0.5.11](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.11)

A release about order: an own ad's pane and the start page follow one set of rules – what needs you first, every
setting in one place, grouped by what it is about, and the view of the buyers only shows.

<p align="center"><img src="docs/releases/v0.5.11/ad-pane.png" alt="An own ad's pane: the actions in one row, where it is online, and the settings grouped by category" width="860"></p>

### My ads

- **The ad's pane in a fixed order**: the head with the price and every action in one row (Edit, Deactivate, Mark
  sold, Reserve, and Delete on the right), then **Where it is online**, then the **settings by category** –
  Shipping & payment, Photos, Term & pieces, Automatic answers – then the price check, and last **As buyers see it**.
- **As buyers see it only shows**: no button, no choice in it any more. The price is changed in the head, PayLivery
  and its carrier under Shipping & payment, the photos under Photos; Kleinanzeigen's shipping choice moved there too.
- **Choose the PayLivery carrier** (Post, DPD, Hermes) when turning PayLivery on, or change it later; the preferred one
  of Settings → Selling is preselected. Where willhaben does not offer it for the parcel size, the cheapest is taken and
  the result says so.
- **Upload photos again** sends your original photos in full resolution to Vinted, in the order of the willhaben ad.
- Right after new photos Vinted checks an item again and hides it for a while; the sync no longer shows that as an
  error.

### Start page

<p align="center"><img src="docs/releases/v0.5.11/home.png" alt="The start page: To do on top, buying beside selling, then what happened" width="860"></p>

- **To do** on top lists only what waits for you: unread messages, open drafts, expired ads and connection problems –
  or says that nothing does.
- Then **buying** (new hits, search agents, the latest hits) beside **selling** (ads online, ads that expire soon),
  what happened, and the **connections** folded into one line that opens by itself when one has a problem.

## [SecondHandler 0.5.10](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.10)

A release about selling from the phone and about search agents that need less of you: iPhone photos work everywhere,
one choice publishes on willhaben, Kleinanzeigen and Vinted, Vinted gets your original photos, eBay can run through its
official API, and an agent proposes a sharper instruction by itself.

<p align="center"><img src="docs/releases/v0.5.10/tg-swipe.png" alt="The Telegram Mini App's swipe page with discard, super like and like" width="320"></p>

### Selling

- **iPhone photos (HEIC)** work for new ads, batches and an ad's edit page: they are turned into upright JPEGs. A photo
  that still cannot be used is named instead of dropped silently.
- **Publish on willhaben, Kleinanzeigen and Vinted in one choice** on the draft's publish card; the button names the
  sites. The start page no longer asks; publishing as soon as Claude is done is a setting (Settings → My ads).
- **Choose the main image** of a draft with a tap; on an ad's edit page new photos join the grid and are moved or made
  the cover like the others.
- **Photos on every site**: saving an ad's photos updates its Vinted copy too, in the same order. Vinted gets your
  original photos instead of willhaben's compressed copies (about 100 KB), also with **Photos again** for ads already
  listed there.
- The Vinted line in My ads has **Sync**, and both copies are synced 10 minutes after a start (before, an hour – which a
  day of updates never reached). A line Vinted hid itself says so.
- Vinted uploads no longer fail on an expired login token ("HTTP 401 for catalogs").

### Search agents

- **eBay through its official API** with the keys of a free eBay developer app (Settings → eBay → Advanced): no bot
  check. Without keys the web pages are read as before.
- **An alarm for a silent site**: the watchdog's "Site searches" turns red when a site had no search through for a day.
- **The agent learns by itself**: after every 15 new swipes Claude proposes a sharper instruction, pushed with "Apply
  to agent".
- **Super likes count**: a new hit like one you super-liked is marked "★ Like your super like" and pushed first; the
  auto-buy field shows what your super likes cost.
- **Swiping in the Telegram Mini App**, with a vibration per verdict.
- **Sharper photos**: hits keep the ad's photo, not the site's small preview (willhaben, Vinted, Preisjäger, eBay).
- A seller abroad shows with its flag; with "price incl. shipping" the push says so; the simulator knows countries and
  shipping.

### Product search

- A search ranked in several batches gets one overall note again.

### Fixes

- **A renewed ad keeps PayLivery.** willhaben's "Neu veröffentlichen" gives the ad a new id and left PayLivery behind;
  after a renewal the app now turns it on again as the old ad had it (parcel size, carrier).
- A restart no longer starts the VPN server search it cut off.
- "Refine with my swipes": Discard drops a proposal for good.

### Upgrading

- A new image library for HEIC photos comes with the image; new database columns are added by themselves.

## [SecondHandler 0.5.9](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.9)

A small release: an ad willhaben took offline by itself can be put online again, and the README is short enough to
see the project at a glance.

### My ads

- **Activate a passive ad without a button.** willhaben sets some ads to "Passiv" itself (for example for wrong
  details) and offers neither *Aktivieren* nor *Neu veröffentlichen* for them; *Activate* stopped with "willhaben
  offers no reactivation". Such an ad is now placed again as a new ad: text, category, attributes, photos and shipping
  are copied, and so are the app's settings for it (automatic answers, minimum price, stock). A try that fails half-way
  is finished on the next one instead of leaving a second copy.
- **Never a second live ad.** A fresh ad still in willhaben's review (also "Passiv", no buttons, published less than
  24 hours ago) is not copied – *Activate* says to try again after the review – and neither is a sold or reserved one.
- An older passive ad shows as *Passiv* in the list instead of *In review* for good.
- Not yet tried on the live site: the first activation of such an ad is the test.

### Documentation

- The README gives the project at a glance – what it does, the supported sites, quick start, settings, integrations,
  privacy and development. The details moved, unchanged, to `docs/features.md` (every feature, the settings, what is
  live-tested), `docs/integrations.md` (Home Assistant, MCP, AI agent interface) and `docs/vpn.md`.

## [SecondHandler 0.5.8](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.8)

A small release for a dashboard behind a reverse proxy that asks for a client certificate (mTLS): Telegram gets an
address of its own, and the home-screen icon shows up on iPhones.

### Web address

- **An address for Telegram.** Settings → Web address has a second field, *Address for Telegram* (`TELEGRAM_URL` in
  `.env`). Telegram's in-app browser cannot show a client certificate: when the dashboard's address asks for one,
  enter a second address without it. Telegram's buttons, the bot's menu button and the Mini App open that one; links
  in Home Assistant notifications and in the browser keep the dashboard's address. Left empty, Telegram uses the
  dashboard's address as before.
- Without a dashboard password, a request over either address needs the Telegram login; the home network stays open.
- The Telegram settings page warns about a missing https:// address for the address Telegram actually opens.

### Home screen

- **The icon on iPhones behind mTLS.** iOS fetches the home-screen icon without the client certificate, so *Add to
  Home Screen* showed a letter instead. A page opened on another public host now takes the icon from the address for
  Telegram (or the dashboard's address), which needs no certificate.

## [SecondHandler 0.5.7](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.7)

A release about telling the app more precisely what you want: the product search takes your feedback for a second run,
swiping knows "interesting" from "I would buy this", an agent shows what Claude understood and lets you correct it, and
searches can be limited to the countries you choose and to what the shipping costs.

<p align="center"><img src="docs/releases/v0.5.7/product-search.png" alt="A finished product search with the box for feedback above Claude's understanding and the offers" width="860"></p>

### Product search

- **Search again with feedback.** A finished search has a box on top: write what the next run should do differently
  ("only the Pro model, at least 512 GB, no dealers"). Claude sees the first run's criteria, searches, best and
  rejected offers and plans new searches; the feedback also counts in the ranking and the photo check. The first run
  stays, the second links back to it.
- **Countries.** The search form has a country selector (26 European countries, none ticked = all). Sites of another
  country are not searched (willhaben and Shpock: Austria; Kleinanzeigen: Germany); on Vinted the sellers of the offers
  Claude picked are checked, and an offer from elsewhere moves to the rejected ones with "seller in …".
- Claude's note under the results speaks of all offers, not only of the first batch it ranked ("only three fit" stood
  above dozens).
- A search with a Geizhals price range no longer breaks its page when an offer has no new price.

### Swiping and refining a search agent

<p align="center"><img src="docs/releases/v0.5.7/swipe-phone.png" alt="The swipe page on a phone with the discard, super like and like buttons" width="320"></p>

- **Like and super like.** Right (♥) means *interesting, a good deal, but not one to buy*: your taste is kept, the ad
  is not saved. Up (★, ↑) is a **super like**, *I would buy this*: the ad is saved as before. Left discards.
- The card takes the screen's height and shows the whole photo; the help text sits below the buttons.
- **Refine with my swipes** now first says in plain words what Claude understood you want – what you would buy, what
  only interests you, what you rule out. Correct it or say more precisely what you are looking for, *Revise with my
  feedback* as often as needed, then *Apply to agent* stores the instruction and switches the screening on. The panel
  did not show at all before; it does now.

### Search agents

<p align="center"><img src="docs/releases/v0.5.7/agent-drawer.png" alt="An agent's settings with the country selector, the shipping limit and the price incl. shipping" width="860"></p>

- **Countries**, as in the product search: sites of another country are not searched; a Vinted hit whose seller is
  elsewhere goes to Filtered ("seller in …"). Each seller is asked once and remembered. An agent made from a product
  search takes its countries along.
- **Price incl. shipping**: the Geizhals % and the price range compare item + shipping when the ad ships and its
  shipping is known.
- **Limit the shipping**: hits whose shipping costs more go to Filtered (0 € = free shipping only). The shipping often
  shows only on the ad page read for the push; a hit is judged again once it is known.

### Chats and selling

- A new reply suggestion replaces the older ones instead of stacking them (in the app and in Telegram).
- A finished chat leaves *Open* at once; it is under *Finished* and *All*.
- PayLivery pushes name the site and the ad ("willhaben · …"), not only the step and the amount.
- **Kleinanzeigen:** the category list opens again (the site's picker changed), and an item that ships is offered as
  set under Settings → Kleinanzeigen: own shipping from Austria (pickup on the form, a note with the price for the
  parcel size in the text; the default), pickup only, or Kleinanzeigen's Hermes/DHL. My ads' List has a choice per ad.

### Upgrading

- New database columns are added by themselves.
- Ads that ship are now posted on Kleinanzeigen with own shipping from Austria. Set the amounts for small, medium and
  large parcels under Settings → Kleinanzeigen, or the note says "nach Absprache".

## [SecondHandler 0.5.6](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.6)

A release about selling on Kleinanzeigen as well and about fixing what an app-wide bug hunt found: an own willhaben ad
goes onto kleinanzeigen.de with one click or along with its publish, a pasted ad link lets you write to the seller,
Vinted's automatic login sticks, and close to thirty bugs across chats, buying, selling, search agents and Telegram are
gone.

<p align="center"><img src="docs/releases/v0.5.6/my-ads.png" alt="My ads with an ad's lines for willhaben, Vinted and Kleinanzeigen, each with its List button" width="860"></p>

### Own ads on Kleinanzeigen

- **A willhaben ad also on Kleinanzeigen.** My ads → the Kleinanzeigen line → **List**: title, text, photos and
  condition go through Kleinanzeigen's own ad form in the app's browser. The account must be logged in there
  (Settings → Platforms → Kleinanzeigen). Claude checks the category the site suggests and picks one from the site's
  own list when it does not fit; shipping is offered when the willhaben ad offers it.
- **Along with the publish.** The draft's publish card and the batch bar have *Also post on Kleinanzeigen* (off unless
  you switch the default on in Settings). A new ad is posted there once willhaben's review has it online.
- **A price of its own.** The comparable ads on Kleinanzeigen give a price with a note and the cost of shipping from
  Austria; the field can be changed and *Recalculate* reads the ads again. A price you did not type yourself never
  goes below the ad's minimum or 70 % of the willhaben price – then willhaben's price is posted.
- **The copy follows the ad.** Sold, reserved, expired, deleted or deactivated on willhaben reserves it on
  Kleinanzeigen; for sale again, it is activated again. Nothing is deleted there by itself: *Delete on Kleinanzeigen*
  does that, with a grace period. A renewed ad takes its copy along.
- **Never twice.** Anything unclear after the final click marks the ad *Check on Kleinanzeigen* instead of posting it
  again. This release has not posted on the live site yet: the first posting is the test, and the ad says where it
  got stuck.

### A shorter way to an online ad

- A written draft is prepared for willhaben by itself, so the publish card is ready when Claude is done.
- *Publish as soon as Claude is done* (off by default) puts the draft online by itself unless something needs you.
- The draft page and the batch bar have one clear order of buttons; the Telegram Mini App follows.

### Buying and chatting

- **A pasted ad link lets you write to the seller.** The price check of a pasted link has *Message the seller* (with
  the standard questions and *Claude writes*, e.g. an offer) or *Go to chat* when there is one.
- **Telegram's purchase button opens the buy dialog** with the dashboard's choices (way to buy, wish price, maximum,
  time, questions) when the web address is https; otherwise one tap starts with the defaults.
- **Vinted's automatic login sticks.** The login worked, but the check right after it handed the app's older session to
  the browser and undid it; the newer login now wins. A login that was sent but not seen is retried after 15 minutes.
- **An ad no longer online shows the copy the app kept** (text, photos, price, seller) with a note, not just "no
  longer online".
- A Kleinanzeigen buyer's first message is pushed; chats with more news than one sync reads are read again; removed or
  hidden Vinted and Kleinanzeigen chats come back when the other person writes; deleting a Kleinanzeigen chat no
  longer goes to willhaben; automatic answers work for Kleinanzeigen chats about own ads.

### Search agents and price checks

- **Screening without timeouts**: at most two Claude calls run at once over all agents, and a call that times out
  leaves its hits pending for the follow-up check instead of letting them through unjudged.
- The price-drop badge stays on Vinted, Kleinanzeigen, eBay and Shpock hits; a drop on a hit cleared by age brings it
  back and is reported; the push slots go to the drops that push.
- The price check's *Ask Claude*, *Compare again* and category keep the ad's site; *Recently checked* opens other
  sites' ads again.
- "Check now" and the follow-up check have a time limit; a Kleinanzeigen "VB" ad never comes back among the hits; a hit
  whose ad page says gone or sold is not pushed.

### Fixes

- An ad deactivated on willhaben is not for sale on Vinted and Kleinanzeigen either.
- A paid order never turns "failed"; an old cancelled order no longer blocks a manual Buy; auto-buy uses willhaben's own
  fee for the ad; a shipping label counts as paid only once the pay click went through.
- Telegram buttons open the ad or order they are about; the bot's ⭐ Keep says when the hit is gone; `/drafts` answers
  with its push kind switched off; "<site> needs you" is pushed once, not every hour.
- Settings → Claude: the token limit keeps "none" (0) and values over 50 M.

### Upgrading

- New database columns are added by themselves.
- Posting on Kleinanzeigen needs its account logged in in the app's browser and the platform switched on; the price
  analysis uses the Kleinanzeigen app credentials, as the search agents do.

## [SecondHandler 0.5.5](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.5)

A release about chats that stay connected: Kleinanzeigen's chats join willhaben's and Vinted's, Vinted keeps its login
for good (and logs in again by itself when it does lose it), the VPN no longer locks itself out, and a broad audit of
the app fixed security, reliability and correctness issues all over.

<p align="center"><img src="docs/releases/v0.5.5/chat.png" alt="The chat list with a Kleinanzeigen chat next to willhaben's, the site filter and each site's online mark" width="860"></p>

### Kleinanzeigen chats

- **Kleinanzeigen's chats are in the chat list** with everything willhaben's have: Claude's drafts, sending, the
  message push, the ad card, the site filter and the site mark.
- They go through the web inbox's own interface, called from a hidden tab of the logged-in browser – the way the
  Kleinanzeigen page itself does it. The login stays in the browser alone.
- **Close to live**: Kleinanzeigen has no push on the web, so the app checks the inbox's state every 20 seconds and
  reads the chat at once when something came. During the quiet hours the checks pause; afterwards everything that
  came meanwhile is read in one go.
- **An online mark** in the chat list, like willhaben's and Vinted's: online while the checks work, "pause" in the
  quiet hours, offline (with the reason) when logged out or failing.

### Vinted stays logged in

- **One holder of the login.** Vinted renews its login token on every refresh and refuses a token that was used
  already. The app and the browser's Vinted pages used to refresh the same token, so every login ended after a few
  hours. Now the app alone holds it; every Vinted page the browser opens borrows it and hands back what it changed.
- **Automatic re-login**: when the app finds Vinted (or willhaben) logged out and login details are stored, it logs in
  again by itself – at most once an hour, switchable (`auto_login_<site>`). Only a captcha or an e-mail code still
  needs you, and you get a push for it.
- The chat reads never go through the VPN, and the logged-in session has its own pacing, apart from the searches.
- The login check no longer takes Vinted's "session refresh" page for a login, and a refused login is never handed to
  the browser again.

### The VPN no longer locks itself out

- A VPN search could start dozens of new tunnels within minutes; afterwards no server gave a handshake for an hour,
  and the failovers kept trying. Every new tunnel now passes one budget (15 in 10 minutes), and once no server
  answers at all, no new one is tried for a pause that grows – the server in use may still start again, so requests
  come back with the network.

### Reading specs out of photos

- Listings that show their specs only in a photo (a spec sheet, a settings screen) are read with OCR before the
  screening, so Claude sees the CPU, memory or model number written there.

### Improvements

- Hits, drafts and Keep/Ignore do the same from the web, the Telegram Mini App and the bot (taste, push, photos,
  Telegram message).
- The Mini App's Send keeps the take-back window, says "Send + PayLivery" when a PayLivery step goes along and asks
  first, and asks before a draft with placeholders or a scam suspicion.
- A failed action (a click while the app restarts) shows a message instead of nothing.
- A logged-out Kleinanzeigen or Vinted account is pushed and shown in the chat list; `/status` and the Mini App home
  list connection problems.
- "Check now" says when the VPN held every search instead of "nothing new".
- The weekly summary can go to Telegram.
- The timeline page is faster; the database gives freed space back at night.
- Faster screening (photos side by side), similar-ad picks by Claude kept for a day, agent checks read only the hits
  on the page.
- Browser recordings are compressed and capped at 2 GB.

### Fixes

- A finished chat's leftover draft no longer shows under "Awaiting my reply" and "Draft ready".
- The Geizhals check no longer asks about the same rejected hits on every run.
- An unreadable Vinted or Shpock page no longer marks the ad as gone for good; an empty willhaben or Kleinanzeigen
  answer is an error, not "nothing new".
- A Cancel on the order page while an auto-buy reads the ad again now stops the buy.
- willhaben's login check keeps its state on a server error; a failed Kleinanzeigen place lookup no longer searches
  all of Germany.
- A pause after a site's block survives a restart; a refusing VPN server is asked fewer times.
- A restart closes the browser cleanly and waits long enough for it.

### Security

- Wrong passwords over the API count toward the login lockout, with a cap over all addresses.
- The Claude subprocess no longer sees the app's passwords and tokens, and stops with its call.
- The dashboard can be framed only by itself and Telegram; the debug login is read-only.
- Confirmation before removing the payment card, resetting a playbook or deleting a simulation run.

### Upgrading

- **Behind a reverse proxy** set `FORWARDED_ALLOW_IPS` to the proxy's network (e.g. `172.18.0.0/16`), so the login
  lockout counts each visitor's own address instead of the proxy's.
- `compose.yaml` now gives the app 40 seconds to stop; pull it along with the image.
- The image now includes Tesseract (OCR); rebuild or pull it.
- Automatic re-login is on wherever login details are stored; turn it off with the setting `auto_login_vinted` or
  `auto_login_willhaben` = `0`.

## [SecondHandler 0.5.4](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.4)

A release about talking to the sites through their apps' own interfaces: willhaben's account now runs through its
app API instead of the browser, Vinted's chat actions go through its messaging API, the platform settings pages share
one layout with a single clear login, and an AI-agent interface opens events, purchases and sales over an API and MCP.

### willhaben through its app interface

The browser is no longer willhaben's main way in. SecondHandler now speaks to willhaben the way its Android app does.

- **The account runs on the app API**: login (with the one-time code willhaben sends a new device), the login check,
  account reads, your ads and their actions (activate, deactivate, edit, delete a chat), chat messages and read
  receipts, the live chat (over the app's own socket), the insertion form and photo uploads.
- **Anonymous searches and ad details** go through the app API too, each as its own app install, with an anonymous
  identity per VPN server.
- **The app key** that signs the app's token request comes from `WILLHABEN_APP_KEY` in `.env` (which wins) or from
  Settings; none is built in.
- **The browser stays only for PayLivery** (the buyer fee, buying and selling steps), which keeps its own login.

### Vinted: chat actions through the messaging API

- **Sending a message** now calls Vinted's reply endpoint from inside the logged-in page, instead of typing into the
  field and clicking send. Offers, order actions and listings already worked this way.
- **Vinted's machine translation is turned off per conversation**, so the original foreign text reaches the app and
  the app shows the original with its own translation in one bubble — like willhaben and Kleinanzeigen. Older
  German-only messages are replaced by the original the next time the chat loads.

### Kleinanzeigen: no bundled credentials

- The Kleinanzeigen app's credentials are no longer baked into the code. Set them in `KLEINANZEIGEN_API_AUTH` in
  `.env` (which wins) or in Settings → Platforms; without them the agents stay off and say so.

### Settings: one layout, one login

- **Every platform page shares the same layout**: the primary login card, the pace card (budget, gap, product
  search, statistics), a folded Advanced box, then the VPN switch.
- **One login per platform, labelled with its method**: willhaben "via the app interface", the others "via the
  browser". The secondary logins and keys (willhaben's app key, diagnostics and PayLivery browser login,
  Kleinanzeigen's search credentials, Vinted's session reset) move into Advanced.
- **A field set by `.env`** shows its value read-only, outlined in yellow, with a hint that the environment sets it.

### Chats and the ad viewer

- **"Message the seller"** on the ad pane starts a chat on willhaben, with standard questions and a "Claude writes"
  draft; a new chat goes through the app's contact form.
- **The ad detail pane** opens from a chat in three places — a clear Details button, the ad name in the header, and
  the ad card in the context column — instead of linking out to the site.
- **Reload shows a spinner** while a chat refetches, and "Edit" shows one while the edit page loads.
- **The swipe card** no longer stretches to the full height of a desktop screen.

### An interface for an AI agent

- **Events, purchases and sales over an API and MCP**: an AI agent can read what happens, receive a webhook, make
  PayLivery purchases from chats and act on sales, and change settings — all through a JSON API and MCP over HTTP,
  behind the agent's own bearer token (Settings → AI agent).

### Batch publishing and a self-healing browser

- **Publishing without a category asks willhaben first** for the category, during a batch publish.
- **The browser heals a page that closed under the app**, coming back without waiting for the next request.

## [SecondHandler 0.5.3](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.3)

A release about chats across languages and sites: messages in another language come with a translation, Claude
answers in the other person's own language, finished conversations step aside, Vinted's messages and shipping
updates arrive as pushes – and a PayLivery sale of one piece puts the ad online again.

### Chats in every language

<p align="center"><img src="docs/releases/v0.5.3/chat-translated.png" alt="A Vinted chat in Italian: each message with its German translation in the same bubble, Claude's draft in Italian with its translation below" width="860"></p>

- **The original and the translation in one bubble**: a message in another language than the app's shows Claude's
  translation under it, marked with the language – on the dashboard and in the Mini App. Each message is asked once,
  in the background when the chat is opened (Settings → Chats → "Translate foreign messages").
- **Claude answers in the other person's language**: the language their messages are in, else their country's,
  else the one they last wrote – never the language of the site's notices. A draft in another language shows its
  translation for you below it.
- **Vinted's own translation is not the original**: where Vinted delivers the original beside its machine
  translation, the app keeps the original (the field names it sends are now logged, to find it).

### Finished chats step aside

<p align="center"><img src="docs/releases/v0.5.3/chats-phone.png" alt="The chat list on a phone: the filters Open, Unread, Awaiting my reply, Draft ready, Finished, All" width="320"></p>

- **The list shows the open chats** by default; "Finished" and "All" show the others, a finished chat carries a mark.
- **Finished by themselves**: a notice that the package was delivered or the deal is complete (Vinted, PayLivery),
  or Claude's look every half hour at chats with something new – a deal done, cancelled, or a goodbye with nothing
  open (Settings → Chats → "Mark finished chats automatically"). A new message opens the chat again.

### Vinted: messages and parcels on time

- **A new Vinted message is pushed** – before, the live event stored it first and no push ever went out.
- **Shipping updates are read and pushed**: an order's chat is read again every 30 minutes (its updates do not change
  the inbox), a chat page that does not answer gets a second try, each new order event ("shipped", "delivered") is
  pushed once.

### PayLivery: one piece sold, the ad goes online again

- A piece of an ad with several pieces bought with PayLivery is **recorded by itself**; a cancelled purchase gives it
  back. willhaben takes the ad offline after such a sale: with pieces left the app puts it online again – in place
  when willhaben offers it, otherwise as a new ad copied from it (title, text, price, category, photos, shipping and
  PayLivery option) – and sends a push. Reserved ads and ads you took offline yourself are left alone.
  Contributed in [#25](https://github.com/lumascet/SecondHandler/pull/25); **not yet tried against a real PayLivery
  sale** – watch the first one.

### Telegram Mini App

- **The Send button comes with the draft**: while Claude wrote, the page reloaded only its lower part and Telegram's
  Send button stayed off once the draft came – "Sent manually", which sends nothing, looked like the way to send.
  The composer declares the button now, and "Sent manually" is gone (on the dashboard too).

### Lighter browser

- **Vinted's live tab loads no ads**: its inbox page carried ad frames (Amazon, Criteo …), each a Chrome process of
  its own – most of the browser's memory. The idle remote view parks every page it shows and closes stray tabs;
  working pages (API, live chat, Vinted's live tab) stay.
- The hourly status check of recent hits leaves Facebook alone (its ad pages tripped Facebook's login block).

### Upgrading

Nothing to do: new database fields are added at start. Translations and the finished-chat check use Claude
(Settings → Claude, purpose "Chat replies"); both can be switched off under Settings → Chats.

## [SecondHandler 0.5.2](https://github.com/lumascet/SecondHandler/releases/tag/v0.5.2)

A release about trust and speed: an audit of the whole app (security, auto-buy, chats, product search), Claude
correcting wrong Geizhals products, a price rating by similar ads with limits you set, new prices for self-built
PCs, a product search that can spread a site's searches over several VPN servers, and hit cards that are easier to
read.

### Hit cards, redone

<p align="center"><img src="docs/releases/v0.5.2/hits.png" alt="The hit list with the new cards: each photo carries its site's mark, the ratings sit in one row" width="860"></p>

- **Every ad shows its site** – a coloured mark in the corner of the photo (willhaben, Kleinanzeigen, Vinted, Shpock,
  eBay, Preisjäger, Facebook), on the hit cards, the home page and the product search.
- **A calmer card**, worked out on cards with every label at once: the ratings in one row, each a pill with its
  source's icon (% for the Geizhals new price, the sparkle for Claude); a price drop reads "€ 31 −€ 6"; place,
  distance, dealer and time in one line; "still online" a small green dot.
- **On phones** only title and price sit beside the photo, everything else uses the card's full width.

<p align="center"><img src="docs/releases/v0.5.2/hits-phone.png" alt="A hit card on a phone" width="320"></p>

### Geizhals new prices you can trust

- **Claude corrects a wrong product.** "Check price closely" now also tells whether the Geizhals product is the ad's.
  When it is another one – a "NUC 16 go ram" ad matched to the new ASUS NUC 16 – its price is dropped, the product
  Claude names is looked up instead and the price bar is placed again; the hit keeps it, and the wrong one does not
  come back.
- **Self-built PCs and sets** are priced as the sum of their parts (processor, graphics card, RAM, SSD, monitor …),
  each listed with its new price. A part never takes a whole PC's price, and with fewer than half the parts priced
  there is no total.
- **Graphics card variants count:** "RX 6600" no longer matches the dearer "RX 6600 XT" (XT, XTX, Ti, Super).
- **Product search:** Claude names each offer's product while ranking; "Discount" can always be pressed and says why
  when there is nothing to sort (e.g. every offer with a new price is above the search's Geizhals limit).

### Rated by similar ads – with your limits

<p align="center"><img src="docs/releases/v0.5.2/price-similar.png" alt="The price box rated by similar ads: a striped bar, the median as a dashed line, a note that the Geizhals product is probably wrong" width="420"></p>

- **A bar of its own** when there is no Geizhals new price, when the similar ads contradict it (probably another
  product) or for a used item with 5 or more comparable ads: striped zones, the median (Ø) as a dashed line, the
  limits in euros, and a line above it: "Rated by 12 similar ads – not by a new price".
- **You set what counts as cheap, fair or expensive:** Settings → Price rating → Similar ads, as a share of their
  median (default 70 / 90 / 115 / 135 %). It replaces the fixed rule "the middle half is fair"; the buy dialog,
  the product-search badges and the Mini App use the same limits.
- **A doubtful Geizhals product is said plainly:** a warning that it is not used, and its link reads "probably
  another product, not used".
- **Fewer wrong products in the first place:** "M.2", "Gen4", "2280" and the like are no model numbers any more
  (an "SSD NVMe M.2 … 512 Go" ad was matched to a 1 TB SSD of another brand); a product found automatically is
  dropped when its storage size or brand does not fit the ad; when an agent's check found no fitting product, the
  price check does not look one up by itself.

### Similar ads chosen by Claude

- **Claude names the product and the variant that sets the price** (generation, size, model number, fold count)
  and writes the searches; after them it picks the ads that are this product and variant, sold alone. Before, rules
  guessed from the title's words: an "EliteDesk 800 G6" was compared with G2 and G3 ads, a HomePod mini was searched
  as its colour. The rules stay the fallback; Settings → Price rating → "Similar ads chosen by Claude".
- **Sold or taken down recently**: a quiet hourly check reads the ads of recent hits; the price check shows what the
  agents' hits of this product went for (their last price), apart from the asking prices.
- **Agents' price range for hits without a new price**: judged by their similar ads first, then Claude's verdict.
- **Your own ads** (My ads): the price check of the ad, with the seller's view – where "fair" lies and what sells
  faster.
- **Buying**: the "cheap" suggestion is where the fair range starts; a draft to a seller knows the rating.

### Who you deal with

- **Young accounts and accounts without ratings are flagged**: under 90 days old (red under 30), or not a single
  rating. willhaben: the sign-up date from the ad, the PayLivery ratings and usual reply time from the public
  profile; Vinted: the seller's ratings; eBay: "member since" and the rating count. In the ad viewer under the
  seller, and in a chat next to the other person's online state (read once, again after a week).
- **Auto-buy only from trustworthy accounts** (Settings → Purchases, on): no automatic purchase from an account
  younger than 90 days or without a PayLivery rating.
- **The same photo in another ad**: re-listed ads are marked, a photo from another site or place (a classic scam
  pattern) is a warning; manufacturer pictures many sellers use are left alone.

### Price check, faster and more helpful

- **The bar shows at once**: the Geizhals new price is drawn while the comparable ads are still loading.
- **Slow sites rest**: a site that failed is not asked again within the same check, and one that did not answer in
  time is left out for 2 minutes; the price box names the sites left out.
- **"Price the components on Geizhals"**: Claude names the parts of a device sold whole (a mini PC's barebone, RAM,
  SSD …) and the new prices are summed.

<p align="center"><img src="docs/releases/v0.5.2/geizhals-cache.png" alt="The Geizhals cache page: entries, size, share answered from the cache, requests saved, the last 7 days" width="560"></p>

- **Geizhals cache page with figures**: entries, size, the share of lookups answered from the cache, requests saved,
  the last 7 days, the most used entries, and the list filtered by kind.

### Faster product search

- **"Discount" always sorts**: when every offer with a new price is above your Geizhals limit, they are sorted into
  the list (marked) instead of a note that there is nothing to sort.

- **Several VPN servers per site** (Settings → VPN → Parallel, 1–8, off by default): a site's searches spread over
  that many servers, each paced on its own; extra servers start for the search and stop after 5 idle minutes; a
  server a site refuses drops out. Only for sites with their VPN switch on.
- Claude ranks up to **5 batches at once** (was 3); the shipping prices of the best offers load per site in parallel.
- Opening an older search looks its new prices up **without blocking** new searches.

### Safer auto-buy

- No purchase **on a guess**: a hit Claude did not judge, or one without a checked Geizhals price under a Geizhals
  limit, is not bought; nothing while purchases are switched off.
- **One at a time** per agent, the switch goes off after a purchase, a cancelled ad is not bought again.
- A successful buy is recognised at once (it ended as "paused" before); a cancel during the payment is honoured
  right before the pay click.

### Security

- The Telegram Mini App only listens to Telegram's own frame (another page could press its main button before).
- State-changing requests from another site are refused (CSRF), with or without a password.
- **Without a dashboard password** the public web address needs the Telegram login; the home network stays open.
- The Mini App stays logged in on **Telegram Web** in a desktop browser.

### Also

- **Weekly summary** on Mondays at 8 (Settings → Chats).
- **Kleinanzeigen and Vinted stay logged in** across updates of the app (their session cookies are kept).
- Home counts what the lists show: own ads that are online, expired ads of the last 30 days (the My-ads
  setting), chats with a draft and unread messages as in the chat list; the tiles open the matching filter.
- The ad viewer has a **Back** button after you open one of the comparable ads from the price check.
- A willhaben notice that turns unread again (e.g. "item shipped") is no longer pushed as a message from the buyer,
  no answer is drafted for it, and the chat's "1" no longer comes back after opening it.
- Chats: "Send + PayLivery" says honestly that neither can be taken back; a revise never offers a second answer
  after a send; deleting a renewed ad's old copy keeps its sales and chats together.
- Counters show what the list shows (pickup radius), saved hits are never hidden by distance; Claude's reason is
  kept on cleared hits; "1 comparable ad" instead of "1 comparable ads".
- README with new screenshots, made by `scripts/demo_screenshots.py` from made-up data.

### Upgrading

Nothing to do: new database fields are added at start; Pillow is a new dependency of the image. Log in to
Kleinanzeigen once more after the update – from then on the login is kept. Ads without a new price are now rated by your limits for
similar ads; check them once under Settings → Price rating. To try the parallel search, set Settings → VPN → Parallel
to 3 and run a product search.
