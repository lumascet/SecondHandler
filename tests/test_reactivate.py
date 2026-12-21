"""Auto-renew: ACTIVATE / REPUBLISH from the ad's action links, settings carried to the republished ad."""
import pytest

from app.db import MyAd, session
from app.services import my_ads
from app.willhaben import account
from app.willhaben.account import AccountClient, EndpointUnknown, OwnAdvert

LINKS = {"contextLink": [{"id": "selfLinkSave", "relativePath": "/bap/save", "serviceName": "iad"},
                         {"id": "imageList", "relativePath": "/atz/2/images", "serviceName": "iad"}]}


def _own(status, actions):
    return OwnAdvert(ad_id="1000000001", heading="Max Muster Rad", status=status, status_label=status, price_display="50",
                     start=None, end=None, url="u", image_url=None,
                     actions={a: {"id": a, "relativePath": f"/bap/{a}/1000000001", "serviceName": "iad"} for a in actions})


class FakeSession:
    def __init__(self):
        self.calls = []

    async def api_json(self, method, path, body=None):
        self.calls.append((method, path))
        if path == "/webapi/iad/bap/6/1000000001":
            return {"adId": 1000000002, "adTypeId": 67}
        if path == "/webapi/iad/bap/1000000002":
            return {"adId": 1000000002, "adUuid": "u2", "heading": "Max Muster Rad", "price": 50, "contextLinkList": LINKS}
        if path.endswith("/save"):
            assert body["heading"] == "Max Muster Rad" and body["price"] == 50   # full editor JSON, not a stub
            return {"adId": 1000000002, "adUuid": "u2"}
        if path.endswith("/carts"):
            return {"shoppingCartId": "c1"}
        if path.endswith("/items"):
            return {"totalPrice": 0}
        if path.endswith("/checkout"):
            return {"status": "ACTIVATED"}
        return None


def _client(monkeypatch, own):
    s = FakeSession()
    c = AccountClient(s)

    async def my_adverts():
        return [own]

    monkeypatch.setattr(c, "my_adverts", my_adverts)
    return c, s


async def test_deactivated_ad_is_activated_in_place(monkeypatch):
    c, s = _client(monkeypatch, _own("deactivated", ["4"]))
    assert await c.reactivate("1000000001") == "1000000001"
    assert s.calls == [("PUT", "/webapi/iad/bap/4/1000000001")]


async def test_expired_ad_is_republished_and_finished(monkeypatch):
    c, s = _client(monkeypatch, _own("expired", ["6"]))
    assert await c.reactivate("1000000001") == "1000000002"
    paths = [p for _, p in s.calls]
    assert paths[0] == "/webapi/iad/bap/6/1000000001" and s.calls[0][0] == "POST"
    assert paths[-1].endswith("/checkout") and "/webapi/iad/bap/1000000002" in paths


async def test_passive_ad_is_republished(monkeypatch):
    """Live 2026-10-09: "Passiv" ads offer only Neu veröffentlichen (6), Rechnung anfordern and Löschen, no 4."""
    own = _own("passive", [])
    own.actions = {"6": {"id": "6", "description": "Neu veröffentlichen", "relativePath": "/bap/6/1000000001",
                         "serviceName": "iad"},
                   "requestBillLink": {"id": "requestBillLink", "relativePath": "/payment/all/1000000001",
                                       "serviceName": "iad"},
                   "3": {"id": "3", "description": "Löschen", "relativePath": "/bap/1000000001", "serviceName": "myatz"}}
    c, s = _client(monkeypatch, own)
    assert await c.reactivate("1000000001", [own]) == "1000000002"
    assert s.calls[0] == ("POST", "/webapi/iad/bap/6/1000000001") and s.calls[-1][1].endswith("/checkout")


async def test_passive_ad_deactivated_by_hand_is_activated_in_place(monkeypatch):
    c, s = _client(monkeypatch, _own("passive", ["4", "6"]))   # "Passiv" after Deaktivieren: Aktivieren wins
    assert await c.reactivate("1000000001") == "1000000001"
    assert s.calls == [("PUT", "/webapi/iad/bap/4/1000000001")]


class DraftSession(FakeSession):
    """The ad itself is the unfinished draft (id 1000000001)."""
    async def api_json(self, method, path, body=None):
        if path == "/webapi/iad/bap/1000000001":
            self.calls.append((method, path))
            return {"adId": 1000000001, "adUuid": "u1", "heading": "Max Muster Rad", "price": 50, "contextLinkList": LINKS}
        if path.endswith("/save"):
            self.calls.append((method, path))
            assert body["adId"] == 1000000001 and body["heading"] == "Max Muster Rad"
            return {"adId": 1000000001, "adUuid": "u1"}
        return await super().api_json(method, path, body)


async def test_unfinished_draft_is_finished_under_its_own_id(monkeypatch):
    """willhaben shows only "Fertigstellen" (link 5) for an insertion that was never completed: no call of its own,
    the draft is finished like a new ad - before any republish, which would leave yet another copy behind."""
    own = _own("passive", ["5", "6", "3"])
    s = DraftSession()
    c = AccountClient(s)
    assert await c.reactivate("1000000001", [own]) == "1000000001"
    paths = [p for _, p in s.calls]
    assert paths[0] == "/webapi/iad/bap/1000000001" and paths[-1].endswith("/checkout")
    assert not any("/bap/6/" in p or "/bap/5/" in p for p in paths)


async def test_finalize_link_without_path_survives_the_list(monkeypatch):
    """The page builds "Fertigstellen" from the ad id, so the link needs no relativePath: it must not be dropped."""
    from app.willhaben.account import parse_my_adverts

    entry = {"id": "1000000001", "description": "Max Muster Rad", "adTypeId": 67, "verticalId": 5,
             "advertStatus": {"id": "passive", "description": "Passiv"},
             "advertEditStatusActionsList": {"contextLinkList": {"contextLink": [
                 {"id": "5", "description": "Fertigstellen"},
                 {"id": "3", "description": "Löschen", "relativePath": "/bap/1000000001", "serviceName": "myatz"},
                 {"id": "7", "description": "ohne Pfad"}]}}}
    nd = {"props": {"pageProps": {"initialUserAdsList": {"verticalList": [{"advertDetails": [entry]}]}}}}
    own = parse_my_adverts(nd)[0]
    assert set(own.actions) == {"5", "3"}
    s = DraftSession()
    assert await AccountClient(s).reactivate("1000000001", [own]) == "1000000001"
    assert s.calls[-1][1].endswith("/checkout")


async def test_active_ad_is_never_republished(monkeypatch):
    c, s = _client(monkeypatch, _own("active", ["6"]))
    with pytest.raises(EndpointUnknown):
        await c.reactivate("1000000001")
    assert s.calls == []


async def test_republish_copies_settings_and_keeps_old_row(monkeypatch):
    with session() as db:
        db.add(MyAd(ad_id="1000000001", heading="Max Muster Rad", status="expired", auto_renew=True,
                    auto_reply=True, auto_reply_instructions="Preis fix"))
        db.commit()

    async def reactivate(self, ad_id):
        return "1000000002"

    sent = []

    async def notify(kind, title, message, **kw):
        sent.append(kind)

    async def check(ad_id):
        raise AssertionError("a just republished ad is not public yet: the public page would call it expired")

    async def import_from_account():
        return {"1000000002"}

    monkeypatch.setattr(account.AccountClient, "reactivate", reactivate)
    monkeypatch.setattr(my_ads, "notify", notify)
    monkeypatch.setattr(my_ads, "check", check)
    monkeypatch.setattr(my_ads, "import_from_account", import_from_account)
    monkeypatch.setattr(my_ads, "get_session", lambda: None)
    with session() as db:
        row = db.get(MyAd, "1000000001")
    await my_ads._reactivate(row)

    with session() as db:
        old, new = db.get(MyAd, "1000000001"), db.get(MyAd, "1000000002")
    assert (new.auto_renew, new.auto_reply, new.auto_reply_instructions, new.status) == (True, True, "Preis fix", "active")
    assert (old.replaced_by, old.auto_renew, old.auto_reply) == ("1000000002", False, True)   # old chats keep working
    assert sent == ["ad_renewed"]


async def test_api_json_names_a_web_page_instead_of_failing_to_parse(monkeypatch):
    """willhaben may answer a webapi call with one of its pages (text/html, e.g. after a redirect): a readable
    RuntimeError, which the callers already catch, not a JSON parse error that ends the whole bulk job."""
    from app.willhaben.session import ApiResponse, BrowserSession

    s = BrowserSession()

    async def api(method, path, body=None, accept="application/json"):
        return ApiResponse(status=200, text="<!DOCTYPE html><html></html>",
                           url="https://www.willhaben.at/iad/anzeigenaufgabe/marktplatz?adId=7")
    monkeypatch.setattr(s, "api", api)
    with pytest.raises(RuntimeError, match=r"POST /webapi/x: .*web page.*HTTP 200.*anzeigenaufgabe/marktplatz\?adId=7"):
        await s.api_json("POST", "/webapi/x")


class FailingFinishSession(FakeSession):
    """REPUBLISH creates the new insertion 1000000002, then finishing it fails."""
    async def api_json(self, method, path, body=None):
        if path.endswith("/save"):
            self.calls.append((method, path))
            raise RuntimeError("HTTP 500")
        return await super().api_json(method, path, body)


async def test_a_republish_that_fails_after_the_new_insertion_names_it(monkeypatch):
    """The POST made the new ad, its publish failed: the error carries the new id (the next try finishes it)."""
    own = _own("expired", ["6"])
    with pytest.raises(account.RepublishIncomplete) as e:
        await AccountClient(FailingFinishSession()).reactivate("1000000001", [own])
    assert e.value.new_id == "1000000002"
    assert isinstance(e.value, EndpointUnknown)          # the callers' error handling takes it as before


def _renew_setup(monkeypatch, outcomes):
    """my_ads._reactivate with a scripted AccountClient: `outcomes` maps the ad id reactivate() is called with to a
    result (an id) or an exception. Returns the list of ids reactivate() was called with."""
    with session() as db:
        db.add(MyAd(ad_id="1000000001", heading="Max Muster Rad", status="expired", auto_renew=True,
                    kleinanzeigen={"id": "77", "state": "active"}))
        db.commit()
    called = []

    async def reactivate(self, ad_id, ads=None):
        called.append(ad_id)
        out = outcomes[ad_id]
        if isinstance(out, BaseException):
            raise out
        return out

    async def my_adverts(self):
        return [OwnAdvert(ad_id="1000000002", heading="Max Muster Rad", status="passive", status_label="Passiv",
                          price_display="50", start=None, end=None, url="u", image_url=None,
                          actions={"5": {"id": "5"}, "3": {"id": "3", "relativePath": "/bap/1000000002"}})]

    async def notify(*a, **kw):
        return None

    async def import_from_account(*a, **kw):
        return set()

    monkeypatch.setattr(account.AccountClient, "reactivate", reactivate)
    monkeypatch.setattr(account.AccountClient, "my_adverts", my_adverts)
    monkeypatch.setattr(my_ads, "notify", notify)
    monkeypatch.setattr(my_ads, "import_from_account", import_from_account)
    monkeypatch.setattr(my_ads, "get_session", lambda: None)
    monkeypatch.setattr(my_ads, "_keep_paylivery", lambda new_id: None)
    return called


async def test_a_half_done_renewal_keeps_the_links_and_the_next_try_finishes_its_draft(monkeypatch):
    """12-21: the new insertion existed but was not published. The links stay on the old ad (nothing is live under the
    new id yet); the next renewal finishes that draft instead of pressing "Neu veröffentlichen" again, and only then
    do the copies on the other sites move to it."""
    called = _renew_setup(monkeypatch, {
        "1000000001": account.RepublishIncomplete("1000000002", RuntimeError("HTTP 500")),
        "1000000002": "1000000002"})
    with session() as db:
        row = db.get(MyAd, "1000000001")
    await my_ads._reactivate(row)
    with session() as db:
        old = db.get(MyAd, "1000000001")
        assert old.replaced_by is None and old.kleinanzeigen["id"] == "77"
        assert old.pending_payload == {"republish_draft": "1000000002"}
        assert db.get(MyAd, "1000000002") is None or not db.get(MyAd, "1000000002").kleinanzeigen

    with session() as db:
        row = db.get(MyAd, "1000000001")
    await my_ads._reactivate(row)
    assert called == ["1000000001", "1000000002"]            # the draft finished, not a second republish
    with session() as db:
        old, new = db.get(MyAd, "1000000001"), db.get(MyAd, "1000000002")
    assert old.replaced_by == "1000000002" and old.kleinanzeigen is None and not old.pending_payload
    assert new.kleinanzeigen["id"] == "77"


async def test_a_draft_finished_by_hand_meanwhile_is_taken_as_the_new_ad(monkeypatch):
    called = _renew_setup(monkeypatch, {})
    with session() as db:
        r = db.get(MyAd, "1000000001")
        r.pending_payload = {"republish_draft": "1000000002"}
        db.add(r)
        db.commit()

    async def my_adverts(self):                 # published on willhaben itself: no "Fertigstellen" any more
        return [OwnAdvert(ad_id="1000000002", heading="Max Muster Rad", status="active", status_label="Aktiv",
                          price_display="50", start=None, end=None, url="u", image_url=None, actions={"2": {"id": "2"}})]

    monkeypatch.setattr(account.AccountClient, "my_adverts", my_adverts)
    with session() as db:
        row = db.get(MyAd, "1000000001")
    await my_ads._reactivate(row)
    assert called == []
    with session() as db:
        assert db.get(MyAd, "1000000001").replaced_by == "1000000002"
        assert db.get(MyAd, "1000000002").kleinanzeigen["id"] == "77"
