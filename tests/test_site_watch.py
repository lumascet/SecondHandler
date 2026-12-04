"""A site whose searches all fail for a day is reported by the connection watchdog (services/site_watch.py)."""
import pytest

from app.services import health, site_watch


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(site_watch, "_state", {})
    yield


def test_a_site_is_silent_after_a_day_of_failures(monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(site_watch.time, "time", lambda: clock[0])
    site_watch.ok("ebay")
    for _ in range(6):
        site_watch.failed("ebay", "Gerade antwortet kein VPN-Server für eBay")
    assert site_watch.silent("ebay") is None                         # failures, but not for a day yet
    clock[0] += 25 * 3600
    got = site_watch.silent("ebay")
    assert got == {"hours": 25, "fails": 6, "error": "Gerade antwortet kein VPN-Server für eBay"}
    site_watch.ok("ebay")                                             # one search through: fine again
    assert site_watch.silent("ebay") is None


def test_a_few_failures_of_a_seldom_asked_site_are_no_alarm(monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(site_watch.time, "time", lambda: clock[0])
    for _ in range(site_watch.MIN_FAILS - 1):
        site_watch.failed("shpock", "HTTP 500")
    clock[0] += 48 * 3600
    assert site_watch.silent("shpock") is None


def test_the_watchdog_names_the_silent_site(monkeypatch):
    from app import platforms
    clock = [1_000_000.0]
    monkeypatch.setattr(site_watch.time, "time", lambda: clock[0])
    monkeypatch.setattr(platforms, "all", lambda enabled_only=True: [platforms.get("willhaben"), platforms.get("ebay")])
    assert site_watch.status()[0] == "unknown"                       # no search yet
    site_watch.ok("willhaben")
    assert site_watch.status() == ("ok", "Searches go through on every site")
    for _ in range(10):
        site_watch.failed("ebay", "bot check")
    clock[0] += 30 * 3600
    st = next(s for s in health.collect() if s.key == "site_searches")
    assert st.state == "problem" and "eBay: no search went through for 30 h (10 failed: bot check)" in st.reason
