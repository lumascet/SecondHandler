"""Swipe hits, keep the verdicts, refine the agent's instruction from them (services/taste.py)."""
from fastapi.testclient import TestClient

from app.db import Hit, HitVote, SearchAgent, session
from app.llm.base import LLMResult
from app.services import taste


def _agent_with_hits(n=6):
    with session() as db:
        a = SearchAgent(name="Mini PC", source_url="https://www.willhaben.at/iad/x", webapi_url="/webapi/x",
                        screen=True, screen_brief="Mini-PC mit mindestens 16 GB",
                        queries=[{"keyword": "mini pc", "platform": "willhaben"}])
        db.add(a)
        db.commit()
        db.refresh(a)
        for i in range(n):
            db.add(Hit(agent_id=a.id, ad_id=str(100 + i), heading=f"Mini PC {i}", price=100 + i * 10, url=f"https://x/{i}",
                       item_condition_label="Gebraucht", location="Wien", body="i5, 16 GB" if i % 2 else "Celeron"))
        db.commit()
        return a.id


def test_a_swipe_likes_super_likes_or_discards_and_is_remembered():
    """Right (like): a good deal, not one to buy – the taste keeps it, the hit is only marked seen, not saved. Up
    (super like): one the owner would buy – saved. Left: ignored. The plain Save button counts as liked."""
    aid = _agent_with_hits()
    from app.main import app
    with TestClient(app) as c:
        page = c.get(f"/hits/swipe?agent_id={aid}").text
        assert page.count("data-swipe-card data-id") == 6 and "Mini PC 5" in page
        assert 'data-swipe-btn="super"' in page and "data-swipe-super" in page
        with session() as db:
            ids = [h.id for h in db.query(Hit).order_by(Hit.id)]
        assert c.post(f"/hits/{ids[0]}/vote", data={"vote": "like"}).json()["state"] == "seen"
        assert c.post(f"/hits/{ids[1]}/vote", data={"vote": "dislike"}).json()["state"] == "ignored"
        assert c.post(f"/hits/{ids[2]}/vote", data={"vote": "super"}).json()["state"] == "saved"
        assert c.post(f"/hits/{ids[3]}/vote", data={"liked": "1"}).json()["state"] == "seen"   # an older page: a like
        c.post(f"/hits/{ids[4]}/state", data={"state": "saved"})             # the plain Save button counts too
        assert c.get(f"/hits/swipe?agent_id={aid}").text.count("data-swipe-card data-id") == 1
        saved = c.get(f"/hits?agent_id={aid}&state=saved").text
        assert "Mini PC 2" in saved and "Mini PC 0" not in saved             # a like is not kept as an ad
    with session() as db:
        votes = {v.ad_id: (v.liked, v.would_buy) for v in db.query(HitVote)}
        db.delete(db.get(Hit, ids[2]))                                       # a cleared hit: its verdict stays
        db.commit()
    assert votes == {"100": (True, False), "101": (False, None), "102": (True, True), "103": (True, False),
                     "104": (True, None)}
    assert taste.counts(aid) == {"liked": 4, "super": 1, "disliked": 1}


def test_the_latest_verdicts_balanced():
    aid = _agent_with_hits(0)
    with session() as db:
        for i in range(30):
            db.add(HitVote(agent_id=aid, ad_id=str(i), heading=f"x{i}", liked=i < 25))
        db.commit()
    vs = taste.votes(aid, limit=10)
    assert len(vs) == 10 and sum(not v.liked for v in vs) == 5                 # half each when both have enough


async def test_claude_proposes_a_sharper_instruction(monkeypatch):
    aid = _agent_with_hits()
    with session() as db:
        for h in db.query(Hit):
            taste.record(h, liked="16 GB" in (h.body or ""), would_buy=h.ad_id == "101")
    seen = []

    class Fake:
        async def complete(self, *, system, prompt, schema, images=None):
            seen.append(prompt)
            revised = "Rückmeldung des Besitzers" in prompt
            return LLMResult(data={"understanding": "Du suchst einen Mini-PC mit i5 und 16 GB"
                                                    + (", nur mit 32 GB." if revised else "."),
                                   "brief": "Mini-PC mit i5 und " + ("32 GB" if revised else "16 GB") + ", kein Celeron",
                                   "changes": ["Celeron raus"]}, model="f")
    monkeypatch.setattr(taste, "get_backend", lambda *a: Fake())
    p = await taste.suggest(aid)
    assert p["brief"].startswith("Mini-PC mit i5") and p["liked"] == 3 and p["super"] == 1 and p["disliked"] == 3
    assert "Bisherige Anweisung: Mini-PC mit mindestens 16 GB" in seen[0] and "Celeron" in seen[0]
    assert "- [würde kaufen] Mini PC 1" in seen[0] and "- [interessant] Mini PC 3" in seen[0]
    assert "- Mini PC 0" in seen[0]                                          # a discarded one: no mark
    from app.main import app
    with TestClient(app) as c:
        frag = c.post(f"/agents/{aid}/refine").text
        assert "data-refine-proposal" in frag and "kein Celeron" in frag and "Apply to agent" in frag
        assert "This is how Claude understands you" in frag and "Du suchst einen Mini-PC mit i5 und 16 GB." in frag
        assert 'name="refine_feedback"' in frag and "Revise with my feedback" in frag
        page = c.get("/agents").text
        assert f'hx-post="/agents/{aid}/refine"' in page and "3 liked (1 would buy), 3 discarded" in page

        # the owner corrects it: the feedback goes back with the previous proposal, and wins
        frag = c.post(f"/agents/{aid}/refine", data={"refine_feedback": "  nur mit\n 32 GB ",
                                                     "refine_understanding": "Du suchst einen Mini-PC mit i5 und 16 GB.",
                                                     "refine_brief": "Mini-PC mit i5 und 16 GB, kein Celeron"}).text
        assert "nur mit 32 GB." in frag and "Mini-PC mit i5 und 32 GB, kein Celeron" in frag
        assert 'Rückmeldung des Besitzers dazu (hat Vorrang): "nur mit 32 GB"' in seen[-1]
        assert "Verständnis: Du suchst einen Mini-PC mit i5 und 16 GB." in seen[-1]

        # applied: the agent's instruction, the screening on
        with session() as db:
            a = db.get(SearchAgent, aid)
            a.screen = False
            db.add(a)
            db.commit()
        frag = c.post(f"/agents/{aid}/refine/apply", data={"refine_brief": "Mini-PC mit i5 und 32 GB, kein Celeron"}).text
        assert "data-refine-applied" in frag
        with session() as db:
            a = db.get(SearchAgent, aid)
            assert a.screen and a.screen_brief == "Mini-PC mit i5 und 32 GB, kein Celeron"
        assert "data-refine-error" in c.post(f"/agents/{aid}/refine/apply", data={"refine_brief": " "}).text


async def test_too_few_verdicts_say_so():
    aid = _agent_with_hits(0)
    try:
        await taste.suggest(aid)
        raise AssertionError("no error")
    except ValueError as e:
        assert "at least 5" in str(e)


async def test_check_availability_of_the_hits_shown(monkeypatch):
    """10-29: a button to read every hit shown again (still online, sold, gone) – not one card at a time."""
    from types import SimpleNamespace

    from app.services import search_agents as sa
    aid = _agent_with_hits(3)
    with session() as db:
        hits = list(db.query(Hit).order_by(Hit.id))
        db.add(Hit(agent_id=aid, platform="facebook", ad_id="fb1", heading="FB", url="https://x/fb"))
        db.commit()
        ids = [h.id for h in db.query(Hit)]
    asked, recorded = [], []

    class Site:
        name = "willhaben"

        def can(self, what):
            return True

        async def detail(self, ad_id, url=None):
            asked.append(ad_id)
            if ad_id == "102":
                raise RuntimeError("slow")
            return SimpleNamespace(status="sold" if ad_id == "101" else "active")
    monkeypatch.setattr(sa, "_site", lambda p: Site())
    monkeypatch.setattr(sa, "site_status", lambda d: d.status)
    monkeypatch.setattr(sa, "record_status", lambda p, ad, st, d: recorded.append((ad, st)))
    r = await sa.check_hits(ids)
    assert sorted(asked) == ["100", "101", "102"]                     # Facebook left out, each ad once
    assert r == {"checked": 2, "online": 1, "gone": 1, "failed": 1} and len(hits) == 3
    from app.main import app
    with TestClient(app) as c:
        page = c.get(f"/hits?agent_id={aid}&state=all").text
        assert 'hx-post="/hits/check-status"' in page and 'data-refresh-on-lane="agents"' in page


async def test_after_enough_new_swipes_claude_proposes_by_itself(monkeypatch):
    """Every AUTO_EVERY new verdicts: a proposal is kept for the agent's drawer and pushed with "Apply", which stores
    it in the agent; nothing again until the next AUTO_EVERY verdicts."""
    from app.services import ha_actions
    from app.services import notify as notify_mod
    aid = _agent_with_hits()
    monkeypatch.setattr(taste, "AUTO_EVERY", 6)
    pushed = []

    async def fake_notify(kind, title, message, **kw):
        pushed.append((kind, title, message, kw))
        return True
    monkeypatch.setattr(notify_mod, "notify", fake_notify)

    async def no_clear(tag, telegram_buttons=True):
        pass
    monkeypatch.setattr(notify_mod, "clear_push", no_clear)

    class Fake:
        async def complete(self, *, system, prompt, schema, images=None):
            return LLMResult(data={"understanding": "Du suchst einen i5 mit 16 GB.", "brief": "i5, 16 GB, kein Celeron",
                                   "changes": []}, model="f")
    monkeypatch.setattr(taste, "get_backend", lambda *a: Fake())
    with session() as db:
        hits = list(db.query(Hit).order_by(Hit.id))
    for h in hits[:5]:
        taste.record(h, liked=True)
    assert await taste.propose_if_due(aid) is None and not pushed        # 5 verdicts: not yet
    taste.record(hits[5], liked=False)
    p = await taste.propose_if_due(aid)
    assert p["brief"] == "i5, 16 GB, kein Celeron" and taste.pending(aid)["brief"] == p["brief"]
    kind, title, message, kw = pushed[-1]
    assert kind == "agent_refine" and "Mini PC" in title and message == "Du suchst einen i5 mit 16 GB."
    assert kw["url"].endswith(f"/agents?refine={aid}") and kw["actions"][0]["title"] == "Apply to agent"
    assert await taste.propose_if_due(aid) is None                        # no new verdicts since
    from app.main import app
    with TestClient(app) as c:
        page = c.get(f"/agents?refine={aid}").text
        assert "Claude proposed this by itself" in page and "showModal()" in page
    assert await ha_actions.handle({"action": kw["actions"][0]["action"]}) == "taste applied"
    with session() as db:
        a = db.get(SearchAgent, aid)
        assert a.screen and a.screen_brief == "i5, 16 GB, kein Celeron"
    assert taste.pending(aid) is None and await ha_actions.handle({"action": kw["actions"][0]["action"]}) is None


def test_a_dismissed_proposal_stays_away():
    aid = _agent_with_hits(0)
    from app.db import set_setting
    set_setting(f"taste_proposal_{aid}", '{"brief": "x", "understanding": "y", "liked": 1, "disliked": 1}')
    from app.main import app
    with TestClient(app) as c:
        assert "data-refine-proposal" in c.get("/agents").text
        c.post(f"/agents/{aid}/refine/dismiss")
        assert "data-refine-proposal" not in c.get("/agents").text


def test_the_mini_app_swipes_too():
    """/tg/hits/swipe: the new hits as cards with the three verdicts (the dashboard's vote endpoint), Telegram's
    swipe-to-close switched off; the hits list links to it."""
    aid = _agent_with_hits(3)
    from app.main import app
    with TestClient(app) as c:
        page = c.get(f"/tg/hits/swipe?agent_id={aid}").text
        assert page.count("data-swipe-card data-id") == 3 and 'data-swipe-btn="super"' in page
        assert "web_app_setup_swipe_behavior" in page and "/hits/${card.dataset.id}/vote" in page
        assert 'href="/tg/hits/swipe?agent_id=' in c.get(f"/tg/hits?agent_id={aid}").text
        with session() as db:
            hid = db.query(Hit).order_by(Hit.id).first().id
        assert c.post(f"/hits/{hid}/vote", data={"vote": "super"}).json()["state"] == "saved"
        assert c.get(f"/tg/hits/swipe?agent_id={aid}").text.count("data-swipe-card data-id") == 2


async def test_a_hit_like_a_super_like_is_marked_and_pushed_first(monkeypatch):
    """A new hit that names the same item as one of the agent's super likes (the price check's title match) is marked,
    takes the push slot first and says so; the drawer's auto-buy names what the super likes cost."""
    from sqlmodel import select as _select

    from app import platforms
    from app.services import search_agents
    from app.services.search_agents import create_agent, run_agent
    from tests.fake_platform import FakePlatform, listing
    p = FakePlatform()
    platforms.set_platform("fake", p)
    try:
        sent = []

        async def notify(kind, title, text="", **kw):
            sent.append((kind, title, text, kw.get("push", True), (kw.get("data") or {}).get("ad_id")))
        monkeypatch.setattr(search_agents, "notify", notify)
        monkeypatch.setattr(search_agents, "MAX_PUSH_PER_RUN", 1)
        a = create_agent("https://fake.example/s/pi")
        p.pages = [[]]
        await run_agent(a.id)
        with session() as db:
            for n, (title, price) in enumerate([("Raspberry Pi 5 8GB", 80.0), ("Raspberry Pi 5 8GB mit Gehäuse", 95.0)]):
                db.add(HitVote(agent_id=a.id, ad_id=f"old{n}", heading=title, price=price, liked=True, would_buy=True))
            db.add(HitVote(agent_id=a.id, ad_id="old9", heading="Raspberry Pi 400", price=60.0, liked=True, would_buy=False))
            db.commit()
        assert taste.super_prices(a.id) == {"n": 2, "low": 80.0, "high": 95.0, "median": 88}
        p.pages = [[listing("1", "Raspberry Pi 4 4GB", 40.0), listing("2", "Raspberry Pi 5 8GB neu OVP", 85.0)]]
        await run_agent(a.id)
        with session() as db:
            hits = {h.ad_id: h for h in db.exec(_select(Hit).where(Hit.agent_id == a.id))}
        assert hits["2"].super_match and not hits["1"].super_match
        pushed = [s for s in sent if s[0] == "hit" and s[3] and s[4]]          # one ad each ("+1 more" has none)
        assert [s[4] for s in pushed] == ["2"] and pushed[0][1].startswith("⭐")      # the one slot: the super like's
        assert "Like your super like: Raspberry Pi 5 8GB" in pushed[0][2]
        from app.main import app
        with TestClient(app) as c:
            assert "data-super-match" in c.get(f"/hits?agent_id={a.id}").text
            assert "Your 2 super likes cost" in c.get("/agents").text
    finally:
        platforms.reset()
