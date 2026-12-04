"""Where ads may come from (services/region.py): a country limit for search agents and the product search."""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app import platforms
from app.db import Hit, SearchAgent, session
from app.services import product_search as ps
from app.services import region, search_agents
from app.services.search_agents import create_agent, run_agent
from tests.fake_platform import FakePlatform, listing


def test_choices_and_the_site_rule():
    assert region.normalize(["de", "AT", "xx", ""]) == ["AT", "DE"]          # the list's order, unknown codes out
    assert region.normalize([]) is None and region.normalize(region.CODES) is None   # all = no limit
    at, de, multi = (type("S", (), {"home_country": c, "country_per_ad": m}) for c, m in
                     (("AT", False), ("DE", False), ("AT", True)))
    assert region.site_allowed(at, ["AT"]) and not region.site_allowed(de, ["AT"]) and region.site_allowed(de, None)
    assert region.site_allowed(multi, ["DE"])                                # asked per ad
    assert region.passes(["AT"], "AT") and not region.passes(["AT"], "DE") and region.passes(["AT"], None)
    assert region.label(["AT", "DE"]) == "Austria, Germany" and region.label(None) == "All countries"


async def test_a_seller_is_asked_once(monkeypatch):
    asked = []

    async def member(pid, sid):
        asked.append(sid)
        if sid == "bad":
            raise RuntimeError("blocked")
        return {"1": "AT", "2": "DE"}.get(sid)
    monkeypatch.setattr(region, "_member_country", member)
    got = await region.countries_of([("vinted", "1"), ("vinted", "2"), ("vinted", "3"), ("vinted", "bad")])
    assert got == {("vinted", "1"): "AT", ("vinted", "2"): "DE", ("vinted", "3"): None}   # a failed one: unknown
    assert await region.countries_of([("vinted", "1"), ("vinted", "2")]) == {("vinted", "1"): "AT",
                                                                               ("vinted", "2"): "DE"}
    assert asked == ["1", "2", "3", "bad"]                                   # the second time from memory
    await region.countries_of([("vinted", "bad"), ("vinted", "x"), ("vinted", "y")], limit=1)
    assert asked[-1] == "bad" and "x" not in asked                           # at most `limit` pages per call


@pytest.fixture
def multi_site(monkeypatch):
    p = FakePlatform()
    p.country_per_ad = True                                                   # like Vinted: sellers from everywhere
    platforms.set_platform("fake", p)

    async def member(pid, sid):
        return {"7": "AT", "9": "DE"}.get(sid)
    monkeypatch.setattr(region, "_member_country", member)
    sent = []

    async def notify(kind, title, text="", **kw):
        sent.append(((kw.get("data") or {}).get("ad_id"), kw.get("push", True)))
    monkeypatch.setattr(search_agents, "notify", notify)
    yield p, sent
    platforms.reset()


async def test_an_agent_holds_back_a_seller_from_elsewhere(multi_site):
    p, sent = multi_site
    a = create_agent("https://fake.example/s/rad")
    p.pages = [[]]
    await run_agent(a.id)
    with session() as db:
        row = db.get(SearchAgent, a.id)
        row.countries = ["AT"]
        db.add(row)
        db.commit()
    p.pages = [[listing("1", "Rad", 100.0, seller_id="7"), listing("2", "Rad", 90.0, seller_id="9"),
                listing("3", "Rad", 80.0)]]                                  # no seller id: unknown, passes
    await run_agent(a.id)
    with session() as db:
        hits = {h.ad_id: h for h in db.exec(select(Hit).where(Hit.agent_id == a.id))}
        agent = db.get(SearchAgent, a.id)
    assert {k: h.state for k, h in hits.items()} == {"1": "new", "2": "filtered", "3": "new"}
    assert hits["1"].seller_country == "AT" and hits["2"].seller_country == "DE"
    assert ("2", True) not in sent and ("1", True) in sent
    assert search_agents.held_back_reasons(agent, hits["2"]) == ["seller in Germany"]


async def test_a_site_of_another_country_is_not_searched(monkeypatch):
    p = FakePlatform()                                                        # one country's site (Germany)
    platforms.set_platform("fake", p)
    try:
        a = create_agent("https://fake.example/s/rad")
        with session() as db:
            row = db.get(SearchAgent, a.id)
            row.countries = ["AT"]
            db.add(row)
            db.commit()
        p.pages = [[listing("1", "Rad", 100.0)]]
        res = await run_agent(a.id)
        assert res.error and "not in the chosen countries (Austria)" in res.error
        with session() as db:
            assert not db.exec(select(Hit).where(Hit.agent_id == a.id)).first()      # nothing searched
    finally:
        platforms.reset()


async def test_the_product_search_moves_offers_from_elsewhere_to_passed(monkeypatch):
    async def member(pid, sid):
        return {"7": "AT", "9": "DE"}.get(sid)
    monkeypatch.setattr(region, "_member_country", member)
    results = [{"ad_id": "1", "platform": "vinted", "seller_id": "7", "fit": 90},
               {"ad_id": "2", "platform": "vinted", "seller_id": "9", "fit": 80},
               {"ad_id": "3", "platform": "willhaben", "fit": 70}]
    keep, passed = await ps.region_filter(results, [], {"countries": ["AT"]})
    assert [r["ad_id"] for r in keep] == ["1", "3"] and keep[0]["seller_country"] == "AT"
    assert passed[0]["ad_id"] == "2" and passed[0]["reason"] == "seller in Germany" and passed[0]["fit"] is None
    assert await ps.region_filter(results, [], {}) == (results, [])           # no limit: unchanged
    st = ps.make_settings(sites=["willhaben", "kleinanzeigen"], countries=["AT"])
    assert st["countries"] == ["AT"] and "countries" not in ps.make_settings()
    assert [s.id for s in ps.run_sites({**st, "platforms": ["willhaben", "kleinanzeigen", "vinted"]})
            if s.id != "vinted" or platforms.enabled("vinted")] == \
        [s for s in ["willhaben", "vinted"] if s == "willhaben" or platforms.enabled("vinted")]


def test_the_forms_save_the_countries():
    from app.main import app
    a = create_agent("https://www.willhaben.at/iad/kaufen-und-verkaufen/marktplatz?keyword=rad")
    form = {"name": "Rad", "interval_min": "30"}
    with TestClient(app) as c:
        c.post(f"/agents/{a.id}/edit", data={**form, "countries_shown": "1", "countries": ["DE", "AT"]})
        with session() as db:
            assert db.get(SearchAgent, a.id).countries == ["AT", "DE"]
        c.post(f"/agents/{a.id}/edit", data=form)                            # a form without the chips
        with session() as db:
            assert db.get(SearchAgent, a.id).countries == ["AT", "DE"]
        page = c.get("/agents").text
        assert 'name="countries" value="AT" checked' in page and "Austria, Germany" in page
        assert 'name="countries" value="CZ"' in c.get("/deals").text
        assert 'name="countries" value="AT" checked' in c.get(f"/tg/agents/{a.id}").text
        c.post(f"/agents/{a.id}/edit", data={**form, "countries_shown": "1"})   # none ticked: all countries
        with session() as db:
            assert db.get(SearchAgent, a.id).countries is None


def test_a_foreign_seller_shows_with_the_flag():
    assert region.flag("DE") == "🇩🇪" and region.flag("") == "" and region.flag("1") == ""
    assert region.abroad("DE") == "🇩🇪 Germany" and region.abroad("AT") == "" and region.abroad(None) == ""
    from app.services.search_agents import _hit_text
    h = Hit(agent_id=1, ad_id="1", heading="Echo Show 8", url="x", location=None, seller_country="IT")
    assert _hit_text(h).startswith("Echo Show 8 (🇮🇹 Italy)")


async def test_pushed_hits_get_their_sellers_country_without_a_limit(multi_site):
    """Without a country limit the sellers of the hits about to be pushed are asked too (once each): the card and the
    push say where a seller is."""
    p, sent = multi_site
    a = create_agent("https://fake.example/s/rad")
    p.pages = [[]]
    await run_agent(a.id)
    p.pages = [[listing("1", "Rad", 100.0, seller_id="9")]]
    await run_agent(a.id)
    with session() as db:
        h = db.exec(select(Hit).where(Hit.agent_id == a.id)).one()
    assert h.state == "new" and h.seller_country == "DE"
