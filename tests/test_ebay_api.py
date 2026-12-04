"""eBay through the Browse API when the owner set the keys of an eBay developer app (app/platforms/ebay_api.py)."""
import httpx
import pytest

from app import platforms
from app.db import set_setting
from app.platforms import ebay_api

ITEM = {"itemId": "v1|366123456789|0", "legacyItemId": "366123456789", "title": "Apple Mac mini M4 16/256",
        "price": {"value": "649.00", "currency": "EUR"}, "marketingPrice": {"originalPrice": {"value": "699.00"}},
        "condition": "Gebraucht", "conditionId": "3000", "image": {"imageUrl": "https://i.ebayimg.com/images/g/x/s-l225.jpg"},
        "itemLocation": {"postalCode": "1070", "country": "AT"}, "itemCreationDate": "2026-12-01T10:00:00.000Z",
        "seller": {"username": "demo_seller", "feedbackScore": 42},
        "shippingOptions": [{"shippingCost": {"value": "6.90"}}, {"shippingCost": {"value": "4.99"}}]}


@pytest.fixture
def api(monkeypatch):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/oauth2/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 7200})
        if request.url.path.endswith("/item_summary/search"):
            return httpx.Response(200, json={"total": 1, "itemSummaries": [ITEM, {"title": "no id"}]})
        if request.url.path.endswith("/get_item_by_legacy_id"):
            if request.url.params["legacy_item_id"] == "1":
                return httpx.Response(404, json={})
            return httpx.Response(200, json={**ITEM, "description": "<p>Wie neu.</p><p>Mit OVP</p>",
                                             "additionalImages": [{"imageUrl": "https://i.ebayimg.com/2/s-l225.jpg"}],
                                             "localizedAspects": [{"name": "Arbeitsspeicher", "value": "16 GB"}],
                                             "seller": {"username": "demo_seller", "feedbackScore": 42,
                                                        "sellerAccountType": "INDIVIDUAL"},
                                             "categoryPath": "Computer|Desktops"})
        return httpx.Response(500)
    monkeypatch.setattr(ebay_api, "_transport", httpx.MockTransport(handler))
    from app.platforms import ebay
    from app.platforms.ratelimit import RateLimiter
    monkeypatch.setattr(ebay, "_limiter", RateLimiter(0, name="eBay test"))      # no pacing in tests
    ebay_api.forget_token()
    set_setting("ebay_app_id", "demo-app")
    set_setting("ebay_cert_id", "demo-cert")
    yield seen
    ebay_api.forget_token()


async def test_a_search_goes_through_the_api_with_the_sites_filters(api):
    p = platforms.get("ebay")
    spec = p.keyword_search("mac mini m4", 300, 900)
    page = await p.search(spec, rows=50)
    assert [a.ad_id for a in page.ads] == ["366123456789"] and page.rows_found == 1
    ad = page.ads[0]
    assert (ad.price, ad.old_price, ad.shipping_price, ad.shipping) == (649.0, 699.0, 4.99, "ship")
    assert ad.item_condition == "used" and ad.location == "1070" and ad.url == "https://www.ebay.at/itm/366123456789"
    assert ad.image_url.endswith("s-l960.jpg")
    search = next(r for r in api if r.url.path.endswith("/search"))
    q = search.url.params
    assert q["q"] == "mac mini m4" and q["sort"] == "newlyListed" and q["limit"] == "50"
    assert "buyingOptions:{FIXED_PRICE}" in q["filter"] and "itemLocationCountry:AT" in q["filter"]
    assert "price:[300..900]" in q["filter"] and search.headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_AT"
    assert search.headers["Authorization"] == "Bearer tok"
    await p.search(spec, rows=50)
    assert sum(r.url.path.endswith("/token") for r in api) == 1                 # the token is kept


async def test_an_item_through_the_api(api):
    p = platforms.get("ebay")
    d = await p.detail("366123456789")
    assert d.heading == "Apple Mac mini M4 16/256" and d.is_private is True and d.seller_name == "demo_seller"
    assert "Wie neu." in d.description and "Arbeitsspeicher: 16 GB" in d.description
    assert len(d.images) == 2 and d.category_path == ["Computer", "Desktops"] and d.status == "active"
    assert await p.detail("1") is None                                          # unknown to eBay


async def test_refused_keys_say_so(api, monkeypatch):
    monkeypatch.setattr(ebay_api, "_transport", httpx.MockTransport(lambda r: httpx.Response(401)))
    ebay_api.forget_token()
    with pytest.raises(platforms.PlatformError) as e:
        await platforms.get("ebay").search(platforms.get("ebay").keyword_search("x"))
    assert "refused the API keys" in str(e.value)


def test_without_keys_the_web_pages_are_read():
    set_setting("ebay_app_id", "")
    set_setting("ebay_cert_id", "")
    assert not ebay_api.available() and ebay_api.source() is None
    assert ebay_api.api_params({"_nkw": "x", "LH_PrefLoc": "3", "_sop": "12", "LH_ItemCondition": "1000|3000"}, 60, 2) == \
        {"limit": 60, "offset": 60, "filter": "buyingOptions:{FIXED_PRICE},conditionIds:{1000|3000}", "q": "x"}


def test_the_settings_page_stores_the_keys(api):
    from fastapi.testclient import TestClient

    from app.main import app
    with TestClient(app) as c:
        r = c.post("/settings/platform/ebay/api", data={"app_id": "app-2", "cert_id": "cert-2"}, follow_redirects=False)
        assert "API%20keys%20saved" in r.headers["location"] or "API keys saved" in r.headers["location"]
        assert ebay_api.keys() == ("app-2", "cert-2")
        page = c.get("/settings/ebay").text
        assert 'action="/settings/platform/ebay/api"' in page and 'value="app-2"' in page and "cert-2" not in page
        c.post("/settings/platform/ebay/api", data={"op": "forget"})
        assert not ebay_api.available()
