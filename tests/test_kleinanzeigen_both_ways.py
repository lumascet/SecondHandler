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
