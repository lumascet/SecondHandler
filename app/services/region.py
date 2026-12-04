"""Where ads may come from: a country limit (ISO codes) for search agents (SearchAgent.countries) and the product
search (settings["countries"]).

Most sites are one country's (willhaben, Shpock: Austria; Kleinanzeigen: Germany): with a limit they are searched
only when their country is chosen (site_allowed). eBay's search already asks for items located in Austria. Vinted
shows sellers from all over Europe and neither its list nor its ad page names a place: only the seller's profile
page says the country (vinted.member_country), so the country is asked per seller – for an agent's new hits and the
offers a product search ranked, not for every result – and kept here, so a seller is asked once (fill). An ad whose
country is not known passes, as the other limits let an unknown pass.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from app.db import get_setting, set_setting
from app.i18n import t

log = logging.getLogger(__name__)

# the European countries offered, the neighbours first; names through t() (the UI's language)
COUNTRIES: tuple[tuple[str, str], ...] = (
    ("AT", "Austria"), ("DE", "Germany"), ("CH", "Switzerland"), ("IT", "Italy"), ("CZ", "Czechia"),
    ("SK", "Slovakia"), ("HU", "Hungary"), ("SI", "Slovenia"), ("HR", "Croatia"), ("PL", "Poland"),
    ("FR", "France"), ("NL", "Netherlands"), ("BE", "Belgium"), ("LU", "Luxembourg"), ("ES", "Spain"),
    ("PT", "Portugal"), ("DK", "Denmark"), ("SE", "Sweden"), ("FI", "Finland"), ("IE", "Ireland"),
    ("GR", "Greece"), ("RO", "Romania"), ("LT", "Lithuania"), ("LV", "Latvia"), ("EE", "Estonia"),
    ("GB", "United Kingdom"),
)
CODES = tuple(c for c, _ in COUNTRIES)
CACHE_KEY = "seller_countries"       # {"vinted:<id>": [code or "", unix time]}
CACHE_MAX = 5000                     # sellers remembered (the oldest go)
CACHE_DAYS = 90                      # a seller seldom moves
MAX_LOOKUPS = 30                     # profile pages per call (an agent's check, a product search's results)


def normalize(codes: Any) -> list[str] | None:
    """The chosen countries in the list's order; None for none chosen or all of them (= no limit)."""
    chosen = {str(c).strip().upper() for c in codes or [] if str(c).strip()}
    out = [c for c in CODES if c in chosen]
    return out if out and len(out) < len(CODES) else None


def name(code: str | None) -> str:
    return t(dict(COUNTRIES).get(str(code or "").upper(), str(code or "?")))


def flag(code: str | None) -> str:
    """The country's flag emoji ("DE" -> 🇩🇪); "" without a two-letter code."""
    c = str(code or "").upper()
    return "".join(chr(0x1F1E6 + ord(x) - 65) for x in c) if len(c) == 2 and c.isalpha() else ""


def abroad(code: str | None, home: str = "AT") -> str:
    """"🇩🇪 Germany" for a seller in another country than `home`; "" for home or unknown (cards, push lines)."""
    return f"{flag(code)} {name(code)}" if code and code.upper() != home else ""


def choices() -> list[tuple[str, str]]:
    return [(c, t(n)) for c, n in COUNTRIES]


def label(codes: list[str] | None) -> str:
    """"Austria, Germany" / "All countries" for a form's summary and an agent's line."""
    return ", ".join(name(c) for c in codes) if codes else t("All countries")


def site_allowed(site: Any, codes: list[str] | None) -> bool:
    """Is the site searched under the limit: no limit, a site of several countries (asked per ad), or its country."""
    return not codes or bool(getattr(site, "country_per_ad", False)) or getattr(site, "home_country", None) in codes


def passes(codes: list[str] | None, country: str | None) -> bool:
    """An ad's country under the limit; an unknown one passes."""
    return not codes or not country or country in codes


def _cache() -> dict[str, list[Any]]:
    try:
        data = json.loads(get_setting(CACHE_KEY) or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def cached(platform: str, seller_id: str) -> tuple[bool, str | None]:
    """(known, country): a seller asked before, within CACHE_DAYS; country None when the profile named none."""
    row = _cache().get(f"{platform}:{seller_id}")
    if not row or time.time() - float(row[1]) > CACHE_DAYS * 86400:
        return False, None
    return True, row[0] or None


def _remember(found: dict[str, str | None]) -> None:
    data = _cache()
    now = time.time()
    data.update({k: [v or "", now] for k, v in found.items()})
    if len(data) > CACHE_MAX:
        data = dict(sorted(data.items(), key=lambda kv: kv[1][1])[-CACHE_MAX:])
    set_setting(CACHE_KEY, json.dumps(data, separators=(",", ":")))


async def _member_country(platform: str, seller_id: str) -> str | None:
    """The seller's country from the site's profile page (only Vinted needs it)."""
    if platform != "vinted":
        return None
    from app.platforms import vinted
    return await vinted.get_client().member_country(seller_id)


async def countries_of(sellers: list[tuple[str, str]], limit: int = MAX_LOOKUPS) -> dict[tuple[str, str], str | None]:
    """The countries of (platform, seller id) pairs: remembered ones at once, up to `limit` others from their profile
    pages (the site's limiter and VPN). A seller whose page fails is left out (unknown: passes)."""
    out: dict[tuple[str, str], str | None] = {}
    todo = []
    for key in dict.fromkeys(sellers):
        known, country = cached(*key)
        if known:
            out[key] = country
        else:
            todo.append(key)
    found: dict[str, str | None] = {}
    for pid, sid in todo[:limit]:
        try:
            country = await _member_country(pid, sid)
        except Exception as e:  # noqa: BLE001 - unknown: the ad passes, asked again next time
            log.info("country of %s seller %s not known: %s", pid, sid, e)
            continue
        out[(pid, sid)] = found[f"{pid}:{sid}"] = (country or "").upper() or None
    if found:
        _remember(found)
    if len(todo) > limit:
        log.info("seller countries: %d of %d asked, the rest next time", limit, len(todo))
    return out
