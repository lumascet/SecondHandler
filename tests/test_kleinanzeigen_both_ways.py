"""willhaben and its Kleinanzeigen copy (and Vinted item) as one listing, in every direction (12-21): a renewal made on
willhaben's own site, a sale or deletion on either side, a reservation on Kleinanzeigen, changed text and price.
The browser is faked as in test_crosspost_kleinanzeigen; nothing here ran against the live sites."""
from datetime import timedelta

from app.db import MyAd, session, utcnow
from app.services import crosspost_kleinanzeigen as ka, my_ads
from app.willhaben.account import parse_my_adverts
from tests.test_crosspost_kleinanzeigen import FakeOwnAds, _ka, _set_ka, _setup


def _entry(ad_id, title, status="active", label="Aktiv", actions=()):
    return {"adTypeId": 67, "id": ad_id, "uuid": "u" + ad_id, "description": title, "productId": 67,
            "startDate": None, "endDate": None,
            "advertStatus": {"description": label, "id": status, "rejectReason": None, "statusId": 50},
            "advertEditStatusActionsList": {"contextLinkList": {"contextLink": [
                {"id": a, "description": a, "relativePath": f"/bap/{a}/{ad_id}", "serviceName": "iad"}
                for a in actions]}},
            "advertImageList": {"advertImage": []}, "attributes": {"attribute": []}, "verticalId": 5}


def _list(*entries):
    return parse_my_adverts({"props": {"pageProps": {"initialUserAdsList": {
        "totalNumberOfAdvertDetails": len(entries),
        "verticalList": [{"verticalId": 5, "verticalName": "Marktplatz", "advertDetails": list(entries)}]}}}})


def _ended(ad_id="601", **fields):
    with session() as db:
        row = db.get(MyAd, ad_id)
        row.published_at = utcnow() - timedelta(days=70)
        for k, v in fields.items():
            setattr(row, k, v)
        db.add(row)
        db.commit()


# ------------------------------------------------------------------ renewed on willhaben's own site
async def test_a_renewal_on_willhaben_itself_takes_the_kleinanzeigen_copy_along(monkeypatch, tmp_path):
    """"Neu veröffentlichen" on willhaben.at: a new id the app never saw, the old ad ended. The copy follows the new
    ad instead of staying reserved on the old one (and "List" posting a second copy)."""
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="active")
    _ended(auto_reply=True, min_price=90)
    await my_ads.import_from_account(_list(_entry("601", "Lenovo ThinkPad T14 i5", "passive", "Passiv", ["6", "3"]),
                                           _entry("602", "Lenovo ThinkPad T14 i5")))
    with session() as db:
        old, new = db.get(MyAd, "601"), db.get(MyAd, "602")
    assert old.replaced_by == "602" and old.kleinanzeigen is None
    assert new.kleinanzeigen["id"] == "9001" and new.status == "active"
    assert (new.auto_reply, new.min_price) == (True, 90)
    FakeOwnAds.listed = [{"id": "9001", "state": "active", "title": "x"}]
    assert await ka.sync() == {} and FakeOwnAds.done == []          # the copy stays online


async def test_two_new_ads_with_the_title_link_nothing(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="active")
    _ended()
    await my_ads.import_from_account(_list(_entry("601", "Lenovo ThinkPad T14 i5", "passive", "Passiv", ["6"]),
                                           _entry("602", "Lenovo ThinkPad T14 i5"),
                                           _entry("603", "Lenovo ThinkPad T14 i5")))
    with session() as db:
        assert db.get(MyAd, "601").replaced_by is None and db.get(MyAd, "601").kleinanzeigen["id"] == "9001"
        assert not db.get(MyAd, "602").kleinanzeigen and not db.get(MyAd, "603").kleinanzeigen


async def test_a_live_ad_with_the_same_title_is_another_item(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="active")
    await my_ads.import_from_account(_list(_entry("601", "Lenovo ThinkPad T14 i5"),
                                           _entry("602", "Lenovo ThinkPad T14 i5")))
    with session() as db:
        assert db.get(MyAd, "601").replaced_by is None and not db.get(MyAd, "602").kleinanzeigen


async def test_an_unfinished_renewal_draft_takes_nothing(monkeypatch, tmp_path):
    """A draft ("Fertigstellen") is not online: the copy stays with the old ad until it is published."""
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="active")
    _ended()
    await my_ads.import_from_account(_list(_entry("601", "Lenovo ThinkPad T14 i5", "passive", "Passiv", ["6"]),
                                           _entry("602", "Lenovo ThinkPad T14 i5", "passive", "Passiv", ["5", "3"])))
    with session() as db:
        assert db.get(MyAd, "601").replaced_by is None


# ------------------------------------------------------------------ sold or deleted on willhaben
async def test_a_sale_deletes_the_copy_after_the_hour(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="reserved", hidden_by="app")
    _ended(status="sold", sale_status="sold", sale_at=utcnow() - timedelta(hours=2))
    FakeOwnAds.listed = [{"id": "9001", "state": "reserved", "title": "x"}]
    assert (await ka.sync())["deleted"] == 1
    assert FakeOwnAds.done == [("delete", "9001")]
    with session() as db:
        row = db.get(MyAd, "601")
    assert row is not None and row.kleinanzeigen is None and row.sale_status == "sold"    # the sale stays recorded


async def test_a_piece_sold_with_more_left_keeps_the_copy(monkeypatch, tmp_path):
    """A PayLivery piece sale with pieces left (relist) is no sell-out: the copy is only reserved meanwhile."""
    _setup(monkeypatch, tmp_path)
    _set_ka(id="9001", state="active")
    _ended(status="sold", sale_at=utcnow() - timedelta(hours=2),
           relist={"since": utcnow().isoformat()})
    FakeOwnAds.listed = [{"id": "9001", "state": "active", "title": "x"}]
    assert (await ka.sync())["reserved"] == 1
    assert ("delete", "9001") not in FakeOwnAds.done


# ------------------------------------------------------------------ reserved on Kleinanzeigen
def _willhaben_steps(monkeypatch):
    from app.services import notify as notify_mod, sold
    steps, pushes = [], []

    def enqueue_willhaben(ad_id, kind, *, undo=False, reason_id=None):
        steps.append((ad_id, kind, undo))
        return True

    async def notify(kind, title, message, **kw):
        pushes.append(message)

    monkeypatch.setattr(sold, "enqueue_willhaben", enqueue_willhaben)
    monkeypatch.setattr(notify_mod, "notify", notify)
    return steps, pushes


async def test_a_reservation_on_kleinanzeigen_reserves_willhaben_and_lifting_it_lifts_it(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    steps, pushes = _willhaben_steps(monkeypatch)
    _set_ka(id="9001", state="active", follows=True)
    FakeOwnAds.listed = [{"id": "9001", "state": "reserved", "title": "x"}]
    assert (await ka.sync())["to_willhaben"] == 1
    assert steps == [("601", "reserved", False)] and pushes and FakeOwnAds.done == []
    with session() as db:
        assert db.get(MyAd, "601").sale_status == "reserved"
    assert _ka()["reserved_wh"] is True and _ka()["state"] == "reserved"
    with session() as db:                              # the willhaben job did its part
        db.get(MyAd, "601").status = "reserved"
        db.commit()
    assert await ka.sync() == {}                       # nothing twice, and the copy is not touched
    FakeOwnAds.listed = [{"id": "9001", "state": "active", "title": "x"}]    # the owner lifts it on Kleinanzeigen
    assert (await ka.sync())["to_willhaben"] == 1
    assert steps[-1] == ("601", "reserved", True) and FakeOwnAds.done == []   # never reserved again by the app
    with session() as db:
        assert db.get(MyAd, "601").sale_status is None
    assert not _ka().get("reserved_wh")


async def test_a_reservation_lifted_on_willhaben_activates_the_copy(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _willhaben_steps(monkeypatch)
    _set_ka(id="9001", state="reserved", follows=True, reserved_wh=True)
    FakeOwnAds.listed = [{"id": "9001", "state": "reserved", "title": "x"}]
    assert (await ka.sync())["activated"] == 1                # willhaben is for sale (the owner lifted it there)
    assert FakeOwnAds.done == [("activate", "9001")] and not _ka().get("reserved_wh")


async def test_the_first_sync_after_the_update_reserves_nothing_on_willhaben(monkeypatch, tmp_path):
    """A copy left reserved by the app before (12-21) without its marker: recorded, willhaben untouched."""
    _setup(monkeypatch, tmp_path)
    steps, _ = _willhaben_steps(monkeypatch)
    _set_ka(id="9001", state="active")
    FakeOwnAds.listed = [{"id": "9001", "state": "reserved", "title": "x"}]
    await ka.sync()
    assert steps == [] and _ka()["state"] == "reserved" and _ka()["follows"] is True
    with session() as db:
        assert db.get(MyAd, "601").sale_status is None


# ------------------------------------------------------------------ deleted (sold) elsewhere: offline on willhaben
def _deactivations(monkeypatch):
    from app.services import notify as notify_mod
    queued = []

    def enqueue(action, ad_ids):
        queued.append((action, list(ad_ids)))
        return len(ad_ids)

    async def notify(*a, **kw):
        return None

    monkeypatch.setattr(my_ads, "enqueue", enqueue)
    monkeypatch.setattr(notify_mod, "notify", notify)
    return queued


async def test_a_copy_deleted_on_kleinanzeigen_takes_the_willhaben_ad_offline(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    queued = _deactivations(monkeypatch)
    _set_ka(id="9001", state="active", follows=True, at=utcnow().isoformat(),
            ends=(utcnow() + timedelta(days=50)).date().isoformat())
    FakeOwnAds.listed = [{"id": "9002", "state": "active", "title": "other"}]
    await ka.sync()
    assert (await ka.sync())["to_willhaben"] == 1                 # missing twice in a row, far from its end
    assert queued == [("deactivate", ["601"])] and _ka()["state"] == "gone"
    with session() as db:
        assert "Kleinanzeigen" in db.get(MyAd, "601").last_action


async def test_a_copy_that_ran_out_on_kleinanzeigen_leaves_willhaben_online(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    queued = _deactivations(monkeypatch)
    _set_ka(id="9001", state="active", follows=True, at=(utcnow() - timedelta(days=60)).isoformat())
    FakeOwnAds.listed = [{"id": "9002", "state": "active", "title": "other"}]
    await ka.sync()
    assert (await ka.sync())["gone"] == 1 and queued == []


def test_the_own_ads_list_reads_the_end_date():
    from app.platforms import kleinanzeigen_listing as kl
    ads = kl.parse_own_ads({"ads": [{"id": 1, "state": "active", "title": "a", "endDate": "05.10.2026"},
                                    {"id": 2, "state": "paused", "title": "b"}]})
    assert ads[0]["ends"] == "2026-10-05" and "ends" not in ads[1] and ads[1]["state"] == "reserved"


def test_a_sold_ad_is_not_taken_offline_again():
    with session() as db:
        db.add(MyAd(ad_id="700", heading="x", status="active", sale_status="sold"))
        db.commit()
    assert my_ads.off_after_other_site("700", "m") is False


# ------------------------------------------------------------------ title, text and price follow willhaben
class FakeEdit:
    text = "i5, 16 GB\n\nVersand aus Österreich nach Absprache möglich."
    saved: list = []

    def __init__(self, ad_id):
        self.ad_id = ad_id

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return None

    async def current(self):
        return "Lenovo ThinkPad T14 i5", FakeEdit.text, 120.0

    async def save(self, title, description, price):
        FakeEdit.saved.append((self.ad_id, title, description, price))


def _content(monkeypatch, wh):
    from app.platforms import kleinanzeigen_listing as kl
    from app.services import crosspost
    box = {"wh": wh}

    async def content(ad_id):
        return box["wh"]

    monkeypatch.setattr(crosspost, "_willhaben_content", content)
    monkeypatch.setattr(kl, "Edit", FakeEdit)
    FakeEdit.saved = []
    return box


async def test_a_change_on_willhaben_reaches_the_copy_once(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    box = _content(monkeypatch, ("Lenovo ThinkPad T14 i5", "i5, 16 GB", 120.0))
    _set_ka(id="9001", state="active", follows=True, price=120.0, wh_price=120.0)
    FakeOwnAds.listed = [{"id": "9001", "state": "active", "title": "x"}]
    assert await ka.sync() == {} and FakeEdit.saved == []          # the first time: recorded only
    box["wh"] = ("Lenovo ThinkPad T14 i5 – neuer Akku", "i5, 16 GB, neuer Akku", 100.0)
    assert (await ka.sync())["updated"] == 1
    assert FakeEdit.saved == [("9001", "Lenovo ThinkPad T14 i5 – neuer Akku",
                               "i5, 16 GB, neuer Akku\n\nVersand aus Österreich nach Absprache möglich.", 100.0)]
    assert _ka()["price"] == 100.0 and _ka()["wh_price"] == 100.0
    assert await ka.sync() == {} and len(FakeEdit.saved) == 1      # nothing twice


async def test_an_analysed_price_moves_by_the_same_ratio_and_a_typed_one_stays(monkeypatch, tmp_path):
    assert ka._carried_price(100.0, {"price": 90.0, "wh_price": 120.0}, False, None) == 75.0
    assert ka._carried_price(100.0, {"price": 90.0, "wh_price": 120.0}, True, None) == 90.0
    assert ka._carried_price(0, {"price": 90.0, "wh_price": 120.0}, False, None) == 0.0
    assert ka._carried_price(100.0, {"price": 120.0, "wh_price": 120.0}, False, None) == 100.0


async def test_a_reserved_copy_is_not_edited(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    _content(monkeypatch, ("Neuer Titel für das Gerät", "Text", 99.0))
    _set_ka(id="9001", state="reserved", follows=True, synced_wh="old")
    FakeOwnAds.listed = [{"id": "9001", "state": "reserved", "title": "x"}]
    await ka.sync()
    assert FakeEdit.saved == []


def test_the_shipping_note_is_found_at_the_end_of_the_text():
    from app.platforms import kleinanzeigen_listing as kl
    assert kl.ship_note_of("a\n\nVersand aus Österreich möglich: 7,50 €.") == "Versand aus Österreich möglich: 7,50 €."
    assert kl.ship_note_of("nur Abholung") is None
