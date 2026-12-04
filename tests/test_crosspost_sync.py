"""The two-way sync of an ad's title, text and price between willhaben and Vinted: the side that changed since the
last sync wins; both changed -> willhaben wins and the owner is told."""
import pytest

from app.services import crosspost as cp


def test_decide_which_way():
    a, b = "A", "B"
    assert cp.decide(a, a, None, None) == "same"
    assert cp.decide(a, b, a, a) == "to_willhaben"            # only Vinted changed since the last sync
    assert cp.decide(b, a, a, a) == "to_vinted"               # only willhaben changed
    assert cp.decide("C", b, a, a) == "conflict"              # both changed: willhaben wins, the owner hears it
    assert cp.decide(a, b, a, None) == "keep"                 # nobody changed: a site keeps it its own way


class FakeUpload:
    session_id = "s1"

    def __init__(self, item):
        self.item, self.saved = dict(item), []

    async def open_edit(self, vid):
        return dict(self.item)

    async def save_item(self, vid, body):
        self.saved.append(body)
        self.item.update(title=body.get("title", self.item["title"]))


@pytest.fixture
def stored(monkeypatch):
    out = {}
    monkeypatch.setattr(cp, "_set", lambda ad_id, **kw: out.update(kw))
    return out


async def test_a_change_on_vinted_goes_to_willhaben(monkeypatch, stored):
    wh = ("Rad", "Gutes Rad.", 100.0)
    vin = {"title": "Rad", "description": "Gutes Rad, neu bereift.", "price": 100}
    sent = []

    async def to_wh(ad_id, title, text, price):
        sent.append((title, text, price))
        return title, text, price
    monkeypatch.setattr(cp, "_to_willhaben", to_wh)
    counts = {"to_willhaben": 0, "updated": 0}
    last = cp.content_key(*wh)
    await cp._sync_content(FakeUpload(vin), "77", {"id": "9", "synced_wh": last, "synced_vin": last}, wh, counts)
    assert sent == [("Rad", "Gutes Rad, neu bereift.", 100.0)] and counts["to_willhaben"] == 1


async def test_both_changed_willhaben_wins_and_the_owner_is_told(monkeypatch, stored):
    wh = ("Rad", "Gutes Rad, 90 €.", 90.0)
    vin = {"title": "Rad", "description": "Gutes Rad, neu bereift.", "price": 100}
    told = []

    async def notify(kind, title, text, **kw):
        told.append(kind)
    monkeypatch.setattr("app.services.notify.notify", notify)
    monkeypatch.setattr(cp.vl, "edit_body", lambda cur, sid, title, description, price: {
        "title": title, "description": description, "price": price})
    up = FakeUpload(vin)
    counts = {"to_willhaben": 0, "updated": 0}
    old = cp.content_key("Rad", "Gutes Rad.", 100.0)
    await cp._sync_content(up, "77", {"id": "9", "synced_wh": old, "synced_vin": old}, wh, counts)
    assert up.saved and up.saved[0]["description"] == "Gutes Rad, 90 €." and counts["updated"] == 1
    assert told == ["ad_renewed"] and stored["synced_wh"] == cp.content_key(*wh)


# ------------------------------------------------------------------ the original photos
def _jpeg(path, size=(3000, 2000)):
    from PIL import Image
    Image.new("RGB", size, (90, 140, 60)).save(path, "JPEG", quality=95)
    return str(path)


def _published_draft(ad_id, paths):
    from app.db import AdDraft, session
    with session() as db:
        d = AdDraft(input_text="x", title="KVM Switch", status="published", wh_ad_id=ad_id, image_paths=paths)
        db.add(d)
        db.commit()


def test_originals_are_scaled_for_vinted(tmp_path):
    """An original photo goes to Vinted upright and at most ORIGINAL_MAX_SIDE px; a URL (willhaben's copy) is fetched."""
    import asyncio

    from PIL import Image
    out = tmp_path / "out"
    out.mkdir()
    files = asyncio.run(cp._photo_files([_jpeg(tmp_path / "01.jpg")], out))
    with Image.open(files[0]) as im:
        assert im.size == (2560, 1707)


async def test_photos_again_replaces_the_vinted_photos(monkeypatch, tmp_path, stored):
    """"Photos again": the item keeps everything but its photos, which become the originals in their order."""
    from app.platforms import vinted_listing as vl
    monkeypatch.setattr(cp, "_linked", lambda only=None: {"557": {"id": "91", "state": "active"}})
    paths = [_jpeg(tmp_path / "a.jpg", (800, 600)), _jpeg(tmp_path / "b.jpg", (800, 600))]

    async def sources(ad_id):
        return paths
    monkeypatch.setattr(cp, "photo_sources", sources)
    item = {"id": 91, "title": "KVM Switch", "description": "Zwei PCs, ein Monitor.", "price": 40, "photo_ids": [1, 2, 3],
            "catalogId": 5, "isDraft": False}

    class Up(FakeUpload):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

        async def photos(self, files):
            self.sent = files
            return [71, 72]
    up = Up(item)
    monkeypatch.setattr(vl, "Upload", lambda *a, **k: up)
    synced = []
    monkeypatch.setattr(cp, "schedule_sync", synced.append)
    msg = await cp.refresh_photos("557")
    assert synced == ["557"]                       # its Vinted state is read again right after
    body = up.saved[-1]["item"]
    assert msg == "2 photos replaced on Vinted" and len(up.sent) == 2
    assert body["assigned_photos"] == [{"id": 71, "orientation": 0}, {"id": 72, "orientation": 0}]
    assert body["title"] == "KVM Switch" and body["description"] == "Zwei PCs, ein Monitor." and stored["error"] is None


def test_the_vinted_line_has_a_refresh_button(monkeypatch):
    """"Sync" on an ad's Vinted line reads its state from Vinted now, not at the next hourly sync."""
    from fastapi.testclient import TestClient

    from app.db import MyAd, session
    from app.main import app
    with session() as db:
        db.add(MyAd(ad_id="2000000001", heading="KVM", url="x", status="active",
                    vinted={"id": "91", "state": "hidden", "url": "https://www.vinted.at/items/91"}))
        db.commit()
    asked = []
    monkeypatch.setattr(cp, "schedule_sync", asked.append)
    with TestClient(app) as c:
        page = c.get("/myads?ad=2000000001").text
        assert "data-vinted-sync" in page and "data-photos-everywhere" in page      # both up in the box of the sites
        c.post("/myads/2000000001/vinted/sync")
    assert asked == ["2000000001"]


async def test_photos_to_all_sites_sits_with_the_photos(monkeypatch):
    """The original-photos button is in the box of the sites (under the site lines, not on the Vinted line); the edit page saves on all sites
    and a saved text reaches the Vinted copy at once."""
    from app.services import my_ads
    from tests.test_jobs import finish_jobs
    page = open("app/templates/myads.html").read()          # up in the box of the sites, not in the photo line
    assert "data-photos-everywhere" in page and "data-photos-everywhere" not in open("app/templates/_myad_description.html").read()
    # its answer replaces the ad's pane (without a target the whole page landed inside the pane, 12-04)
    form = page[page.index('action="/myads/{{ a.ad_id }}/vinted/photos"'):][:300]
    assert 'hx-target="#myads-detail"' in form and 'hx-select="#myads-detail"' in form
    assert 'Save on all sites' in open("app/templates/myad_edit.html").read()
    synced = []
    monkeypatch.setattr(cp, "schedule_sync", synced.append)

    async def edit(ad_id, heading, description, price):
        return None
    monkeypatch.setattr(my_ads, "edit", edit)
    from app.db import MyAd, session
    with session() as db:
        db.add(MyAd(ad_id="3000000001", heading="Dock", url="x", status="active"))
        db.commit()
    assert my_ads.enqueue_edit("3000000001", "Dock", "Ein Dock.", 50.0)
    await finish_jobs()
    assert synced == ["3000000001"]                # once: every action that went through lets the copies follow
