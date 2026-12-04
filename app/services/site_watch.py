"""Do a site's searches still go through? Every agent and product search records its outcome per site (ok / failed,
with the error; a search the VPN holds back counts as failed: nothing came back). The connection watchdog
(services/health.py, "Site searches") reports a site whose searches all failed for SILENT_H – 11-19 to 12-01 every
eBay search failed at its bot check on every VPN server and nothing said so for two weeks.

Kept in memory and saved in the setting STATE_KEY at most every SAVE_EVERY_S (the watchdog's tick saves too), so a
restart keeps the picture. Only counts and times, no search terms.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from app.db import get_setting, set_setting
from app.i18n import t

log = logging.getLogger(__name__)

STATE_KEY = "site_watch"
SILENT_H = 24             # no search through for this long, with failures meanwhile: a problem
MIN_FAILS = 5             # and at least this many failed searches (a site seldom asked is not "silent")
SAVE_EVERY_S = 60
_state: dict[str, dict[str, Any]] | None = None
_saved_at = 0.0


def _load() -> dict[str, dict[str, Any]]:
    global _state
    if _state is None:
        try:
            data = json.loads(get_setting(STATE_KEY) or "{}")
        except ValueError:
            data = {}
        _state = data if isinstance(data, dict) else {}
    return _state


def save(force: bool = False) -> None:
    global _saved_at
    if _state is None or (not force and time.time() - _saved_at < SAVE_EVERY_S):
        return
    _saved_at = time.time()
    try:
        set_setting(STATE_KEY, json.dumps(_state, separators=(",", ":")))
    except Exception as e:  # noqa: BLE001 - the watch never breaks a search
        log.warning("site watch not saved: %s", e)


def ok(pid: str) -> None:
    """A search on the site came back (any number of results)."""
    row = _load().setdefault(pid, {})
    row.update(last_ok=time.time(), fails=0, first_fail=None, error=None)
    save()


def failed(pid: str, error: Any) -> None:
    """A search on the site failed (an error, a block, held by the VPN)."""
    row = _load().setdefault(pid, {})
    now = time.time()
    row["fails"] = int(row.get("fails") or 0) + 1
    row["first_fail"] = row.get("first_fail") or now
    row["error"] = str(error)[:200]
    row["last_fail"] = now
    save()


def silent(pid: str, now: float | None = None) -> dict[str, Any] | None:
    """{hours, fails, error} when no search on the site went through for SILENT_H while MIN_FAILS failed; else None."""
    row = _load().get(pid) or {}
    fails = int(row.get("fails") or 0)
    if fails < MIN_FAILS:
        return None
    now = now or time.time()
    since = row.get("last_ok") or row.get("first_fail")
    if not since or now - float(since) < SILENT_H * 3600:
        return None
    return {"hours": int((now - float(since)) // 3600), "fails": fails, "error": row.get("error") or ""}


def status() -> tuple[str, str]:
    """(state, reason) over the switched-on sites, for the watchdog: problem with the silent ones named; unknown
    before any search."""
    from app import platforms

    sites = [p for p in platforms.all() if p.can("keyword_search")]
    state = _load()
    bad = [(p, s) for p in sites if (s := silent(p.id))]
    if bad:
        return "problem", "; ".join(
            t("{site}: no search went through for {h} h ({n} failed: {error})", site=p.name, h=s["hours"], n=s["fails"],
              error=s["error"][:90]) for p, s in bad)
    if not any(p.id in state for p in sites):
        return "unknown", ""
    return "ok", t("Searches go through on every site")
