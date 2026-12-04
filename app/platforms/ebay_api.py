"""eBay through its official Browse API (developer.ebay.com), when the owner set the keys of an eBay developer app.

The web pages (app/platforms/ebay.py) sit behind Akamai's bot manager; from 11-19 it refused every VPN exit, and eBay
returned nothing for two weeks. The API has no bot check: an application token (OAuth client credentials of the
owner's own developer app, App ID + Cert ID) opens the public catalogue.

  POST https://api.ebay.com/identity/v1/oauth2/token          grant_type=client_credentials, the public scope;
                                                               {access_token, expires_in (7200 s)}
  GET  https://api.ebay.com/buy/browse/v1/item_summary/search  q, category_ids, filter, sort, limit (≤ 200), offset
  GET  https://api.ebay.com/buy/browse/v1/item/get_item_by_legacy_id?legacy_item_id=<the number in /itm/<id>>

with X-EBAY-C-MARKETPLACE-ID: EBAY_AT (prices in EUR, German texts with Accept-Language de-AT) and
X-EBAY-C-ENDUSERCTX: contextualLocation=country=AT,zip=<the owner's postcode>, so the shipping is the cost to the
owner. The website's filters map to the API's: Buy It Now only (buyingOptions:{FIXED_PRICE}), items located in Austria
(itemLocationCountry:AT, the website's LH_PrefLoc=1), the price range, the condition ids (conditionIds), the newest
first (sort=newlyListed). The API's quota (5000 calls a day for the Browse API) is far above the site's limiter.

Not verified against the live API yet: built from eBay's documentation of these calls; the first search is the test.
"""
from __future__ import annotations

import base64
import logging
import time
from typing import Any

import httpx

from app.i18n import t
from app.platforms import condition, shipping_info
from app.platforms.base import PlatformError
from app.platforms.text import clean_text, euro, one_line, parse_iso, to_float
from app.platforms.types import AdDetail, Listing, SearchPage

log = logging.getLogger(__name__)

API = "https://api.ebay.com"
TOKEN_URL = f"{API}/identity/v1/oauth2/token"
SEARCH_URL = f"{API}/buy/browse/v1/item_summary/search"
ITEM_URL = f"{API}/buy/browse/v1/item/get_item_by_legacy_id"
SCOPE = "https://api.ebay.com/oauth/api_scope"
MARKETPLACE = "EBAY_AT"
MAX_LIMIT = 200
SORTS = {"10": "newlyListed", "15": "price", "16": "-price"}      # the website's _sop; relevance: no sort
TIMEOUT_S = 20
_token: dict[str, Any] = {}
_transport: httpx.AsyncBaseTransport | None = None     # tests: a mock transport


def keys() -> tuple[str, str]:
    """(App ID, Cert ID): EBAY_APP_ID / EBAY_CERT_ID in .env win over Settings → eBay."""
    from app.config import get_settings
    from app.db import get_setting

    s = get_settings()
    if s.ebay_app_id.strip() and s.ebay_cert_id.strip():
        return s.ebay_app_id.strip(), s.ebay_cert_id.strip()
    return (get_setting("ebay_app_id") or "").strip(), (get_setting("ebay_cert_id") or "").strip()


def source() -> str | None:
    """Where the keys come from: "env", "settings" or None (none set: the web pages are read)."""
    from app.config import get_settings

    s = get_settings()
    if s.ebay_app_id.strip() and s.ebay_cert_id.strip():
        return "env"
    return "settings" if all(keys()) else None


def available() -> bool:
    return all(keys())


def forget_token() -> None:
    _token.clear()


async def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_S, transport=_transport)


async def token() -> str:
    """The application token, fetched again shortly before it expires. PlatformError when eBay refuses the keys."""
    if _token.get("value") and _token.get("until", 0) > time.time() + 60:
        return _token["value"]
    app_id, cert_id = keys()
    basic = base64.b64encode(f"{app_id}:{cert_id}".encode()).decode()
    async with await _client() as c:
        r = await c.post(TOKEN_URL, headers={"Authorization": f"Basic {basic}",
                                             "Content-Type": "application/x-www-form-urlencoded"},
                         data={"grant_type": "client_credentials", "scope": SCOPE})
    if r.status_code != 200:
        raise PlatformError(t("eBay refused the API keys (HTTP {status}) – check App ID and Cert ID in Settings → eBay",
                              status=r.status_code))
    data = r.json()
    _token.update(value=data["access_token"], until=time.time() + int(data.get("expires_in") or 7200))
    return _token["value"]


def _headers(tok: str) -> dict[str, str]:
    from app.platforms.ebay import ship_to

    zip_code = ship_to().get("_stpos")
    h = {"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": MARKETPLACE, "Accept-Language": "de-AT"}
    if zip_code:
        h["X-EBAY-C-ENDUSERCTX"] = f"contextualLocation=country%3DAT%2Czip%3D{zip_code}"
    return h


async def _get(url: str, params: dict[str, Any]) -> httpx.Response:
    """A Browse API call through the eBay limiter (the site's pacing counts API calls too); a refused token is fetched
    once more."""
    from app.platforms.ebay import ebay_limiter

    for attempt in (1, 2):
        tok = await token()
        async with ebay_limiter():
            async with await _client() as c:
                r = await c.get(url, params=params, headers=_headers(tok))
        if r.status_code == 401 and attempt == 1:
            forget_token()
            continue
        return r
    return r


def api_params(params: dict[str, str], rows: int, page: int) -> dict[str, Any]:
    """The website's search parameters (EbayPlatform._params) as the Browse API's."""
    filters = ["buyingOptions:{FIXED_PRICE}"]
    if params.get("LH_PrefLoc", "1") == "1":
        filters.append("itemLocationCountry:AT")
    lo, hi = params.get("_udlo"), params.get("_udhi")
    if lo or hi:
        filters += [f"price:[{lo or ''}..{hi or ''}]", "priceCurrency:EUR"]
    if params.get("LH_ItemCondition"):
        ids = [c for c in str(params["LH_ItemCondition"]).replace(",", "|").split("|") if c.strip()]
        filters.append("conditionIds:{" + "|".join(ids) + "}")
    out: dict[str, Any] = {"limit": min(max(rows, 1), MAX_LIMIT), "offset": (max(page, 1) - 1) * min(max(rows, 1), MAX_LIMIT),
                           "filter": ",".join(filters)}
    if params.get("_nkw"):
        out["q"] = params["_nkw"]
    if params.get("_sacat") and params["_sacat"] != "0":
        out["category_ids"] = params["_sacat"]
    if sort := SORTS.get(str(params.get("_sop") or "")):
        out["sort"] = sort
    return out


def _amount(v: Any) -> float | None:
    return to_float((v or {}).get("value")) if isinstance(v, dict) else None


def _legacy_id(it: dict[str, Any]) -> str:
    if it.get("legacyItemId"):
        return str(it["legacyItemId"])
    parts = str(it.get("itemId") or "").split("|")
    return parts[1] if len(parts) > 1 else ""


def _shipping(it: dict[str, Any]) -> tuple[float | None, str | None]:
    """The cheapest shipping option to the owner; pickup only when the item names no shipping but local pickup."""
    costs = [c for o in it.get("shippingOptions") or [] if isinstance(o, dict)
             if (c := _amount(o.get("shippingCost"))) is not None]
    if costs:
        return min(costs), shipping_info.SHIP
    if "LOCAL_PICKUP" in (it.get("deliveryOptions") or []) and "SHIP_TO_HOME" not in (it.get("deliveryOptions") or []):
        return None, shipping_info.PICKUP
    return None, None


def _place(loc: dict[str, Any] | None) -> str | None:
    loc = loc or {}
    country = loc.get("country")
    where = " ".join(x for x in (loc.get("postalCode"), loc.get("city")) if x)
    if country and country != "AT":
        return f"{where} ({country})".strip() if where else t("from {country}", country=country)
    return where or None


def _image(url: str | None) -> str | None:
    import re
    return re.sub(r"/s-l\d+\.", "/s-l500.", url) if url else None


def listing(it: dict[str, Any]) -> Listing | None:
    """One item summary -> Listing; None without an item number."""
    ad_id = _legacy_id(it)
    if not ad_id:
        return None
    price = _amount(it.get("price"))
    before = _amount((it.get("marketingPrice") or {}).get("originalPrice"))
    ship_price, ship_kind = _shipping(it)
    item_condition, item_condition_label = condition.ebay(it.get("condition"))
    seller = it.get("seller") or {}
    facts = [it.get("condition"), shipping_info.label(ship_price, ship_kind) if ship_kind else None,
             t("Seller {name}, {rating}", name=seller["username"], rating=seller.get("feedbackScore", "?"))
             if seller.get("username") else None]
    loc = it.get("itemLocation") or {}
    return Listing(ad_id=ad_id, heading=one_line(it.get("title")) or "", body=" · ".join(f for f in facts if f) or None,
                   price=price, price_display=euro(price) if price is not None else None,
                   old_price=before if before and price is not None and before > price else None,
                   location=_place(loc), postcode=loc.get("postalCode") if loc.get("country") in (None, "AT") else None,
                   state=None, published_at=parse_iso(it.get("itemCreationDate")), changed_at=None, end_date=None,
                   url=f"https://www.ebay.at/itm/{ad_id}", image_url=_image((it.get("image") or {}).get("imageUrl")),
                   is_private=None, is_bumped=None, status="active", platform="ebay", item_condition=item_condition,
                   item_condition_label=item_condition_label, shipping_price=ship_price, shipping=ship_kind)


async def search(params: dict[str, str], rows: int, page: int = 1) -> SearchPage:
    r = await _get(SEARCH_URL, api_params(params, rows, page))
    if r.status_code != 200:
        raise PlatformError(t("eBay API search returned HTTP {status}", status=r.status_code))
    data = r.json()
    ads = [a for it in data.get("itemSummaries") or [] if isinstance(it, dict) and (a := listing(it))]
    return SearchPage(rows_found=int(data.get("total") or len(ads)), ads=ads)


def detail(it: dict[str, Any], ad_id: str) -> AdDetail:
    """An item (get_item_by_legacy_id) -> AdDetail."""
    price = _amount(it.get("price"))
    ship_price, ship_kind = _shipping(it)
    item_condition, item_condition_label = condition.ebay(it.get("condition"))
    seller = it.get("seller") or {}
    aspects = " · ".join(f"{a.get('name')}: {a.get('value')}" for a in it.get("localizedAspects") or []
                         if isinstance(a, dict) and a.get("name") and a.get("value"))
    text = "\n\n".join(x for x in (clean_text(it.get("description")), it.get("conditionDescription"), aspects) if x)
    images = [u for u in [(it.get("image") or {}).get("imageUrl")] +
              [(i or {}).get("imageUrl") for i in it.get("additionalImages") or []] if u]
    stock = [a.get("estimatedAvailabilityStatus") for a in it.get("estimatedAvailabilities") or [] if isinstance(a, dict)]
    ended = bool(stock) and all(s == "OUT_OF_STOCK" for s in stock)
    kind = str(seller.get("sellerAccountType") or "").upper()
    start = parse_iso(it.get("itemCreationDate"))
    place = _place(it.get("itemLocation"))
    return AdDetail(ad_id=ad_id, heading=one_line(it.get("title")) or "", description=text or None, price=price,
                    price_display=euro(price) if price is not None else None,
                    status="expired" if ended else "active", published_at=start, first_published_at=start,
                    end_date=None, url=f"https://www.ebay.at/itm/{ad_id}", images=[_image(u) or u for u in images],
                    location=place, place=place, seller_name=seller.get("username"), seller_since=None,
                    seller_ratings=int(seller["feedbackScore"]) if str(seller.get("feedbackScore") or "").isdigit() else None,
                    is_private={"INDIVIDUAL": True, "BUSINESS": False}.get(kind),
                    category_path=[c for c in str(it.get("categoryPath") or "").split("|") if c], platform="ebay",
                    item_condition=item_condition, item_condition_label=item_condition_label,
                    shipping_price=ship_price, shipping=ship_kind)


async def item(ad_id: str) -> AdDetail | None:
    """The item by its number; None when eBay does not know it (ended long ago, removed)."""
    r = await _get(ITEM_URL, {"legacy_item_id": ad_id})
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise PlatformError(t("eBay API: ad {id}: HTTP {status}", id=ad_id, status=r.status_code))
    return detail(r.json(), ad_id)
