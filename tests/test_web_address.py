"""Settings → Web address: stored in the app, it wins over PUBLIC_URL in .env for every link (no restart)."""
from app.config import address_check, for_telegram, get_settings, telegram_base
from app.db import SETTING_PUBLIC_URL, SETTING_TELEGRAM_URL, apply_public_url, get_setting, set_setting
from tests.test_dashboard import client  # noqa: F401  (client fixture)


def test_address_check():
    assert address_check("http://localhost:8000") == {"reachable": False, "https": False}
    assert address_check("http://127.0.0.1:8000") == {"reachable": False, "https": False}
    assert address_check("http://homeserver:8000") == {"reachable": True, "https": False}
    assert address_check("https://wh.example.com") == {"reachable": True, "https": True}
    assert address_check("") == {"reachable": False, "https": False}


def test_saved_address_wins_and_reset_falls_back(client):  # noqa: F811
    env = type(get_settings())().public_url
    try:
        page = client.get("/settings/web").text
        assert 'name="public_url"' in page and 'href="/settings/web"' in page
        client.post("/settings/web", data={"public_url": "http://localhost:8000"})
        page = client.get("/settings/web").text
        assert "only works on this computer" in page and 'rounded-full bg-warning' in page  # warning dot in the nav
        r = client.post("/settings/web", data={"public_url": " https://wh.example.com/ "}, follow_redirects=False)
        assert r.status_code == 303 and "saved" in r.headers["location"]
        assert get_setting(SETTING_PUBLIC_URL) == "https://wh.example.com"
        assert get_settings().public_url == "https://wh.example.com"     # every link builder sees it at once
        from app.services import purchase
        assert purchase._base() == "https://wh.example.com"
        assert "Links in notifications open https://wh.example.com." in client.get("/settings/web").text
        assert "only with an https://" not in client.get("/settings/telegram").text
        client.post("/settings/web", data={"public_url": ""})
        assert get_setting(SETTING_PUBLIC_URL) == "" and get_settings().public_url == env
    finally:
        set_setting(SETTING_PUBLIC_URL, "")
        apply_public_url()


def test_invalid_address_is_refused(client):  # noqa: F811
    for bad in ("homeserver:8000", "ftp://x", "https://wh.example.com?x=1", "https://has space.at"):
        r = client.post("/settings/web", data={"public_url": bad}, follow_redirects=False)
        assert "http%3A%2F%2F" in r.headers["location"] or "http://" in r.headers["location"]
        assert get_setting(SETTING_PUBLIC_URL) == ""


def test_stored_address_applies_at_startup():
    try:
        set_setting(SETTING_PUBLIC_URL, "http://homeserver:8000")
        assert apply_public_url() == "http://homeserver:8000" == get_settings().public_url
    finally:
        set_setting(SETTING_PUBLIC_URL, "")
        apply_public_url()


def test_telegram_and_ha_sections_point_to_the_setting(client):  # noqa: F811
    assert 'href="/settings/web"' in client.get("/settings/telegram").text
    assert 'href="/settings/web"' in client.get("/settings/ha").text


def test_the_address_for_telegram_is_saved_and_falls_back(client):  # noqa: F811
    """Settings → Web address → Address for Telegram: stored, it wins over TELEGRAM_URL; empty, Telegram uses the
    dashboard's address; a form without the field (an older page, a script) leaves it alone; a bad one is refused."""
    try:
        r = client.post("/settings/web", data={"public_url": "https://wh.example.com",
                                               "telegram_url": " https://tg.wh.example.com/ "}, follow_redirects=False)
        assert r.status_code == 303 and "saved" in r.headers["location"]
        assert get_setting(SETTING_TELEGRAM_URL) == "https://tg.wh.example.com"
        assert get_settings().telegram_url == "https://tg.wh.example.com" == telegram_base()
        page = client.get("/settings/web").text
        assert 'name="telegram_url"' in page and 'value="https://tg.wh.example.com"' in page
        assert "the Mini App open https://tg.wh.example.com." in page
        assert "Links in notifications open https://wh.example.com." in page
        client.post("/settings/web", data={"public_url": "https://wh.example.com"})
        assert get_setting(SETTING_TELEGRAM_URL) == "https://tg.wh.example.com"
        r = client.post("/settings/web", data={"public_url": "https://wh.example.com", "telegram_url": "ftp://x"},
                        follow_redirects=False)
        assert "http%3A%2F%2F" in r.headers["location"] or "http://" in r.headers["location"]
        assert get_setting(SETTING_TELEGRAM_URL) == "https://tg.wh.example.com"
        client.post("/settings/web", data={"public_url": "https://wh.example.com", "telegram_url": "http://tg.lan:8000"})
        page = client.get("/settings/web").text
        assert "http://tg.lan:8000 is not an https:// address" in page
        assert "only with an https://" in client.get("/settings/telegram").text     # Telegram's own page warns too
        client.post("/settings/web", data={"public_url": "https://wh.example.com", "telegram_url": ""})
        assert get_setting(SETTING_TELEGRAM_URL) == "" and telegram_base() == "https://wh.example.com"
        assert "the Mini App open https://" not in client.get("/settings/web").text
        assert "only with an https://" not in client.get("/settings/telegram").text
    finally:
        set_setting(SETTING_PUBLIC_URL, "")
        set_setting(SETTING_TELEGRAM_URL, "")
        apply_public_url()


def test_the_stored_address_for_telegram_applies_at_startup():
    try:
        set_setting(SETTING_TELEGRAM_URL, "https://tg.wh.example.com")
        apply_public_url()
        assert get_settings().telegram_url == "https://tg.wh.example.com"
    finally:
        set_setting(SETTING_TELEGRAM_URL, "")
        apply_public_url()
    assert get_settings().telegram_url == ""


def test_telegram_opens_dashboard_links_at_its_own_address(monkeypatch):
    """Links built from the dashboard's address (pushes, chats, purchases) open at the address for Telegram in
    Telegram's buttons, the Mini App and the bot's menu button; other links stay; either address is an app page."""
    from app import tg_web
    from app.services import notify, telegram
    monkeypatch.setattr(get_settings(), "public_url", "https://wh.example.com")
    monkeypatch.setattr(get_settings(), "telegram_url", "https://tg.wh.example.com")
    monkeypatch.setattr(telegram, "chat_id", lambda: 42)
    assert for_telegram("https://wh.example.com/chats/c1") == "https://tg.wh.example.com/chats/c1"
    assert for_telegram("https://wh.example.com") == "https://tg.wh.example.com"
    for other in ("https://www.willhaben.at/iad/x", "https://wh.example.com.evil.at/x"):
        assert for_telegram(other) == other
    button = telegram.open_button("Open", "https://wh.example.com/hits?view=555")
    assert button == {"text": "Open", "web_app": {"url": "https://tg.wh.example.com/tg/ad/555"}}
    ad = "https://www.willhaben.at/iad/x"
    assert telegram.open_button("Ad", ad) == {"text": "Ad", "url": ad}
    assert tg_web.menu_url() == "https://tg.wh.example.com/tg"
    assert notify.app_path("message", "https://tg.wh.example.com/chats/c1") == "/chats/c1"
    assert notify.app_path("message", "https://wh.example.com/chats/c1") == "/chats/c1"
    monkeypatch.setattr(get_settings(), "telegram_url", "")                 # none: the dashboard's address
    assert telegram_base() == "https://wh.example.com"
    assert for_telegram("https://wh.example.com/x") == "https://wh.example.com/x"
    assert tg_web.menu_url() == "https://wh.example.com/tg"


def test_without_a_password_both_public_addresses_need_the_login(monkeypatch):
    from app import auth
    monkeypatch.setattr(get_settings(), "dashboard_password", None)
    monkeypatch.setattr(get_settings(), "public_url", "https://wh.example.com")
    monkeypatch.setattr(get_settings(), "telegram_url", "https://tg.wh.example.com")
    assert auth.public_hosts() == {"wh.example.com", "tg.wh.example.com"}
    for host in ("wh.example.com", "tg.wh.example.com:443"):
        assert auth.login_needed({"host": host}), host
    assert not auth.login_needed({"host": "10.0.0.8:8010"})
