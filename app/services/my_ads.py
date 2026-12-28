"""Own ads: imported from the account, expiry tracked via the public detail page, warnings, reactivation."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import col, select

from app.db import MyAd, Sale, current_ad, get_setting, session, utcnow
from app.i18n import t
from app.services import jobs, selling, stock
from app.services.notify import notify
from app.willhaben.account import (ACTION_DELETE, REPUBLISHABLE, AccountClient, AdvertList, EndpointUnknown,
                                   RepublishIncomplete, has_ended)
from app.willhaben.parse import extract_ad_id
from app.willhaben.public import Blocked, WillhabenError, get_public
from app.willhaben.session import NotLoggedIn, SessionUnavailable, get_session
from app.services import timeline

log = logging.getLogger(__name__)

MYADVERTS_URL = "https://www.willhaben.at/iad/myprofile/myadverts"


def is_expired(ad: MyAd, cutoff_days: int | None = None) -> bool:
    """Ran out and can be renewed: not a renewed ad's old copy, and (with a cutoff) ended within the last N days."""
    if ad.status != "expired" or ad.replaced_by or is_sold(ad):
        return False
    if not cutoff_days or ad.end_date is None:
        return True
    end = ad.end_date if ad.end_date.tzinfo else ad.end_date.replace(tzinfo=timezone.utc)   # SQLite: naive UTC
    return end >= utcnow() - timedelta(days=cutoff_days)


def is_sold(ad: MyAd) -> bool:
    """Sold on willhaben, given away ("Verschenkt") or marked sold in the app. An ad with a quantity is marked sold
    only with its last piece (sold.finish), so this stays false while stock is left – also while willhaben shows a
    piece sold with PayLivery as "sold" and the ad waits to go online again (relist)."""
    return (ad.status in ("sold", "Verschenkt") and not ad.relist) or ad.sale_status == "sold"


def add(ref: str, auto_renew: bool = False) -> MyAd:
    ad_id = extract_ad_id(ref)
    if not ad_id:
        raise ValueError(t("Expected an ad ID or willhaben link"))
    with session() as db:
        row = db.get(MyAd, ad_id) or MyAd(ad_id=ad_id)
        row.auto_renew = auto_renew or row.auto_renew
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def kleinanzeigen_copy_alive(row: MyAd) -> bool:
    """The ad has a copy on Kleinanzeigen that is still there: online, reserved, or a posting waiting for a check."""
    ka = row.kleinanzeigen or {}
    return ka.get("state") == "check" or bool(ka.get("id") and ka.get("state") != "gone")


def remove(ad_id: str) -> None:
    """The ad is gone from willhaben: its row goes too – except the old copy of a renewed ad, which stays (deleted,
    hidden): its buyers' chats still point at it and the renewals are chained through it (stock, minimum price,
    automatic answers, the other buyers' notices). A row with a live copy on Kleinanzeigen stays too, as "deleted"
    (the next Kleinanzeigen sync deletes the copy there, then this row)."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is None:
            return
        if row.replaced_by:
            row.status, row.hidden = "deleted", True
            db.add(row)
        else:
            if (row.vinted or {}).get("id") and (row.vinted or {}).get("state") != "gone":
                from app.services import crosspost   # also on Vinted: the ad stays, only on Vinted (10-28: lost)
                db.add(crosspost.vinted_only_row(row))
                row.vinted = None             # the Vinted item is the new row's now: the sync must not hide it
            if kleinanzeigen_copy_alive(row):
                row.status = "deleted"
                db.add(row)
            else:
                db.delete(row)
        db.commit()


def _unlink_drafts(ad_id: str) -> None:
    """The willhaben ad is gone: drafts that pointed to it start a fresh insertion when published again."""
    from app.db import AdDraft
    with session() as db:
        for d in db.exec(select(AdDraft).where(AdDraft.wh_ad_id == str(ad_id))):
            d.wh_ad_id = None
            if d.status == "published":
                d.status = "draft"
            db.add(d)
        db.commit()


def set_hidden(ad_id: str, hidden: bool) -> None:
    """Hide from the list only (nothing happens on willhaben); the daily import keeps it hidden."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.hidden = hidden or None
            db.add(row)
            db.commit()


async def deactivate(ad_id: str) -> MyAd | None:
    """Take the ad offline on willhaben (reversible). Auto-renew goes off: offline was intended."""
    await AccountClient(get_session()).deactivate_ad(ad_id)
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.auto_renew, row.last_action = False, t("deactivated on willhaben {when}", when=f"{utcnow():%d.%m. %H:%M}")
            row.relist = None                 # offline on purpose: not put online again after a PayLivery sale
            db.add(row)
            db.commit()
    await import_from_account()            # status as willhaben shows it now
    with session() as db:
        return db.get(MyAd, ad_id)


async def delete(ad_id: str) -> None:
    """Delete the ad on willhaben for good, confirm it is gone, then drop it here (so auto-renew never sees it)."""
    acct = AccountClient(get_session())
    await acct.delete_ad(ad_id)
    if any(a.ad_id == str(ad_id) for a in await acct.my_adverts()):
        raise EndpointUnknown(t("willhaben still lists the ad after deleting – please check on willhaben"))
    remove(ad_id)
    _unlink_drafts(ad_id)
    log.info("ad %s deleted on willhaben", ad_id)


ACTIONS = ("activate", "deactivate", "delete")


async def bulk(action: str, ad_ids: list[str], job: jobs.Job | None = None) -> dict[str, Any]:
    """Activate, deactivate or delete several ads, one by one with willhaben's per-ad links.

    One list request before and one after (it confirms every delete and refreshes the statuses). Activating a
    passive or expired ad republishes it under a new id (like auto-renew). Errors also land in the ad's
    `last_error`. Returns {"done": [titles], "republished": [titles], "failed": [(title, error)]}.
    """
    if action not in ACTIONS:
        raise ValueError(action)
    acct = AccountClient(get_session())
    ads = await acct.my_adverts()
    titles = {a.ad_id: a.heading or a.ad_id for a in ads}
    done: list[str] = []
    failed: dict[str, str] = {}
    moved: dict[str, str] = {}
    queue = list(dict.fromkeys(ad_ids))
    with session() as db:
        sold_here = {x for x in queue if (r := db.get(MyAd, x)) and is_sold(r)}
    step = {"delete": lambda title: t("Deleting „{title}“", title=title),
            "activate": lambda title: t("Activating „{title}“", title=title),
            "deactivate": lambda title: t("Deactivating „{title}“", title=title)}[action]
    for i, ad_id in enumerate(queue):   # strictly one after another, each request through the shared limiter
        title = titles.get(ad_id, ad_id)
        if job:
            job.progress(i, step(title), f"ad:{ad_id}")
        try:
            if action == "delete":
                await acct.delete_ad(ad_id, ads)
            elif action == "activate":
                if ad_id in sold_here:    # putting a sold ad online again would sell it twice
                    failed[ad_id] = t("sold – not put online again")
                    continue
                if (new_id := await _activate(acct, ad_id, ads, job)) != ad_id:
                    moved[ad_id] = new_id
                    _move_to_new_id(ad_id, new_id)    # at once: a later error must not leave it re-activatable
                    _keep_paylivery(new_id)
            else:
                await acct.deactivate_ad(ad_id, ads)
            done.append(ad_id)
        except (NotLoggedIn, SessionUnavailable, Blocked) as e:    # logged out / rate limited: stop right here
            failed[ad_id] = str(e)
            failed.update({x: t("not done (stopped after an error)") for x in queue[i + 1:]})
            break
        except (EndpointUnknown, RuntimeError) as e:    # InsertError of a republish is a RuntimeError
            failed[ad_id] = str(e)
    if job:
        job.progress(len(queue), t("Checking the result on willhaben"))
    if action == "delete":
        after = await acct.my_adverts()
        still = {a.ad_id for a in after}
        for ad_id in list(done):
            if ad_id in still:
                done.remove(ad_id)
                failed[ad_id] = t("willhaben still lists the ad after deleting – please check on willhaben")
            else:
                remove(ad_id)
                _unlink_drafts(ad_id)
        await import_from_account(after)    # the list just loaded: statuses up to date without another request
    else:
        with session() as db:
            for ad_id in done:
                row = db.get(MyAd, ad_id)
                if row:
                    when = f"{utcnow():%d.%m. %H:%M}"
                    if action == "deactivate":
                        row.auto_renew = False    # offline on purpose: auto-renew must not undo it
                        row.relist = None         # nor the relisting after a PayLivery sale
                        row.last_action = t("deactivated on willhaben {when}", when=when)
                    else:
                        row.last_action = t("activated on willhaben {when}", when=when)
                    db.add(row)
            db.commit()
        await import_from_account()
    _note_errors(failed)
    log.info("bulk %s: %d done (%d republished), %d failed", action, len(done), len(moved), len(failed))
    return {"done": [titles.get(i, i) for i in done], "republished": [titles.get(i, i) for i in moved],
            "failed": [(titles.get(i, i), e) for i, e in failed.items()]}


async def _activate(acct: AccountClient, ad_id: str, ads: list, job: jobs.Job | None) -> str:
    """"Activate": willhaben's own button, or – when willhaben offers none for an offline ad ("Passiv", e.g. taken
    offline for wrong details) – the ad placed again as a new ad. Never while willhaben still reviews a fresh ad
    (also "Passiv", no buttons): its copy would be a second live ad once the review is through."""
    own = next((a for a in ads if a.ad_id == str(ad_id)), None)
    if own is None or offers_reactivation(own) or own.status not in REPUBLISHABLE or not offline(own):
        return await _republish(acct, ad_id, ads)    # its own button, or willhaben's reason why there is none
    #                                                  (never a copy of a sold or reserved ad)
    if ad_id in in_review():
        raise EndpointUnknown(t("willhaben is still reviewing this ad – activate it again once the review is over"))
    with session() as db:
        row = db.get(MyAd, ad_id)
        draft = ((row.pending_payload or {}).get("copy_draft") if row else None)

    def remember(wh_id: str) -> None:                 # a failed try leaves this draft: the next one finishes it
        with session() as db:
            r = db.get(MyAd, ad_id)
            if r is not None:
                r.pending_payload = {**(r.pending_payload or {}), "copy_draft": wh_id}
                db.add(r)
                db.commit()
    new_id = await _copy_as_new(get_session(), ad_id, draft, remember, job)
    with session() as db:
        r = db.get(MyAd, ad_id)
        if r is not None and r.pending_payload:
            r.pending_payload = {k: v for k, v in r.pending_payload.items() if k != "copy_draft"} or None
            db.add(r)
            db.commit()
    return new_id


async def cleanup_candidates() -> list[dict[str, Any]]:
    """Old ads worth deleting on willhaben: offline without photos (cannot be put online again), sold or given
    away, and the old copy of a republished ad. Never an active or reserved one.

    Read from the live account list: the app keeps the last known photo, willhaben drops them from old ads.
    """
    ads = await AccountClient(get_session()).my_adverts()
    with session() as db:
        rows = {r.ad_id: r for r in db.exec(select(MyAd))}
    out = []
    for a in ads:
        if a.status in ("active", "reserved"):
            continue
        row = rows.get(a.ad_id)
        reasons = []
        if row and row.replaced_by:
            reasons.append(t("republished as {id}", id=row.replaced_by))
        if a.status in ("sold", "given_away") or (row and is_sold(row)):
            reasons.append(t("sold or given away"))
        if not a.image_url:
            reasons.append(t("no photo"))
        if reasons:
            out.append({"ad_id": a.ad_id, "heading": a.heading or a.ad_id, "url": a.url,
                        "status": a.status_label or a.status, "reasons": reasons,
                        "deletable": ACTION_DELETE in (a.actions or {})})
    return out


async def cleanup(ad_ids: list[str], job: jobs.Job | None = None) -> dict[str, Any]:
    """Delete the picked candidates on willhaben; ones willhaben offers no deleting for are only hidden here.

    The candidates are fetched again, so nothing outside them (an active ad, say) is ever deleted.
    Returns bulk()'s result plus {"hidden": [titles]}.
    """
    if job:
        job.progress(0, t("Loading the ad list from willhaben"))
    cands = {c["ad_id"]: c for c in await cleanup_candidates()}
    picked = [i for i in dict.fromkeys(ad_ids) if i in cands]
    hide = [i for i in picked if not cands[i]["deletable"]]
    for ad_id in hide:
        set_hidden(ad_id, True)
    delete = [i for i in picked if cands[i]["deletable"]]
    if job:
        job.total = len(delete)
    res = await bulk("delete", delete, job) if delete else {"done": [], "failed": []}
    res["hidden"] = [cands[i]["heading"] for i in hide]
    return res


def enqueue_cleanup(ad_ids: list[str]) -> int:
    """"Clean up" as a background job: the picked ads are marked at once (the page returns right away), the job
    checks them against the fresh candidate list and deletes them one after another. Returns how many were queued."""
    ids = []                      # only the ads this call marked: a marker set by another queued job stays its own
    with session() as db:
        for ad_id in dict.fromkeys(ad_ids):
            row = db.get(MyAd, ad_id)
            if row and not row.pending_action and not row.replaced_by:
                row.pending_action, row.last_error = "delete", None
                db.add(row)
                ids.append(ad_id)
        db.commit()
    if not ids:
        return 0

    async def run(job: jobs.Job) -> str:
        try:
            res = await cleanup(ids, job)
        except Exception as e:
            _note_errors({ad_id: str(e) for ad_id in ids})
            raise
        finally:
            _clear_pending(ids)
        job.problems = len(res["failed"])
        line = t("Deleted on willhaben: {n}", n=len(res["done"]))
        if res["hidden"]:
            line += " · " + t("{n} only hidden here", n=len(res["hidden"]))
        return line + (" · " + t("{n} failed (see the ads)", n=len(res["failed"])) if res["failed"] else "")

    jobs.submit("myads-cleanup", t("Clean up {n} old ads", n=len(ids)), run, total=len(ids),
                keys=[f"ad:{i}" for i in ids], on_cancel=lambda: _clear_pending(ids), grace=True, quiet=True)
    return len(ids)


def _note_errors(errors: dict[str, str]) -> None:
    with session() as db:
        for ad_id, err in errors.items():
            row = db.get(MyAd, ad_id)
            if row:
                row.last_error = err
                db.add(row)
        db.commit()


def enqueue(action: str, ad_ids: list[str]) -> int:
    """Mark the ads right away and work through them as a background job. Returns how many were queued.

    Ads already waiting for an action are left out (no double delete).
    """
    if action not in ACTIONS:
        raise ValueError(action)
    queued, titles = [], []
    with session() as db:
        for ad_id in dict.fromkeys(ad_ids):
            row = db.get(MyAd, ad_id)
            if row is None or row.pending_action or row.replaced_by:
                continue
            row.pending_action, row.last_error = action, None
            db.add(row)
            queued.append(ad_id)
            titles.append(row.heading or ad_id)
        db.commit()
    if not queued:
        return 0
    if len(queued) == 1:
        label = {"delete": t("Delete „{title}“ on willhaben", title=titles[0]),
                 "activate": t("Activate „{title}“ on willhaben", title=titles[0]),
                 "deactivate": t("Deactivate „{title}“ on willhaben", title=titles[0])}[action]
    else:
        label = {"delete": t("Delete {n} ads on willhaben", n=len(queued)),
                 "activate": t("Activate {n} ads on willhaben", n=len(queued)),
                 "deactivate": t("Deactivate {n} ads on willhaben", n=len(queued))}[action]
    # delete cannot be undone on willhaben, and activating an expired ad republishes it under a new id: both wait the
    # grace period in the queue (cancel instead of a confirm); deactivate is reversible on the same id
    jobs.submit(f"myads-{action}", label, lambda job: _run_bulk(job, action, queued), total=len(queued),
                keys=[f"ad:{i}" for i in queued], on_cancel=lambda: _clear_pending(queued),
                grace=action in ("delete", "activate"), quiet=True)
    return len(queued)


async def _run_bulk(job: jobs.Job, action: str, ad_ids: list[str]) -> str:
    try:
        res = await bulk(action, ad_ids, job)
    except Exception as e:    # e.g. logged out before the first request: every ad says why
        _note_errors({ad_id: str(e) for ad_id in ad_ids})
        raise
    finally:
        _clear_pending(ad_ids)
    job.problems = len(res["failed"])
    line = {"delete": t("Deleted on willhaben: {n}", n=len(res["done"])),
            "activate": t("Activated on willhaben: {n}", n=len(res["done"])),
            "deactivate": t("Deactivated on willhaben: {n}", n=len(res["done"]))}[action]
    return line + (" · " + t("{n} failed (see the ads)", n=len(res["failed"])) if res["failed"] else "")


def _sites_follow(ad_ids: list[str]) -> None:
    """An ad the app just changed on willhaben: its Vinted item and its Kleinanzeigen copy follow (quiet jobs; nothing
    without a link)."""
    from app.services import crosspost, crosspost_kleinanzeigen
    for ad_id in ad_ids:
        for follow in (crosspost.schedule_sync, crosspost_kleinanzeigen.schedule_sync):
            try:
                follow(ad_id)
            except RuntimeError:              # no running event loop (a test calling it directly)
                pass


_vinted_follows = _sites_follow               # the name the callers used before (sold.py, the lists)


def off_after_other_site(ad_id: str, message: str) -> bool:
    """Sold or deleted on another site (Kleinanzeigen, Vinted): the willhaben ad goes offline – deactivated, which
    can be undone ("Activate"), as a background job; its other copies follow it. Only an ad that is for sale here
    (active, no sale recorded, nothing else under way). `message`: the line on the ad and in the push."""
    with session() as db:
        row = db.get(MyAd, str(ad_id))
        if row is None or row.replaced_by or row.status != "active" or row.sale_status or row.pending_action:
            return False
        row.last_action = message
        title, image = row.heading or ad_id, row.image_url
        db.add(row)
        db.commit()
    if not enqueue("deactivate", [str(ad_id)]):
        return False
    from app.services.notify import notify_later
    notify_later("ad_expired", t("Taken offline on willhaben"), f"{title}: {message}", image=image,
                 data={"ad_id": str(ad_id)})
    return True


def _clear_pending(ad_ids: list[str]) -> None:
    _sites_follow(ad_ids)
    with session() as db:
        for ad_id in ad_ids:
            row = db.get(MyAd, ad_id)
            if row and row.pending_action:
                row.pending_action = None
                db.add(row)
        db.commit()


def by_kleinanzeigen_id(ka_id: str) -> MyAd | None:
    """The own ad whose Kleinanzeigen copy has this id (a chat on kleinanzeigen.de is about it), None when no ad here."""
    with session() as db:
        rows = db.exec(select(MyAd).where(col(MyAd.kleinanzeigen).is_not(None))).all()
    return next((r for r in rows if str((r.kleinanzeigen or {}).get("id") or "") == str(ka_id) and not r.replaced_by),
                None)


def recover() -> None:
    """After a restart the queue is gone: ads still marked were not (or not surely) changed on willhaben.
    An interrupted edit keeps its text (the edit page offers it again); photos waiting for upload are dropped."""
    import shutil
    with session() as db:
        for row in db.exec(select(MyAd).where(col(MyAd.pending_action).is_not(None))):
            if row.pending_action == "edit":
                row.pending_payload = {"unsaved": (row.pending_payload or {}).get("edit")}
            elif row.pending_action == "photos":
                row.pending_payload = None
            row.pending_action, row.last_error = None, t("Interrupted by a restart – please try again")
            db.add(row)
        db.commit()
    from app.services import crosspost_kleinanzeigen
    crosspost_kleinanzeigen.recover()             # the Kleinanzeigen copies: the same for their steps
    shutil.rmtree(_photo_dir(), ignore_errors=True)


def _photo_dir(ad_id: str | None = None):
    from app.config import get_settings
    base = get_settings().data_dir / "pending-photos"
    return base / ad_id if ad_id else base


def _mark(ad_id: str, action: str, payload: dict[str, Any] | None = None) -> MyAd | None:
    """Mark one ad for a queued action; None when it is already waiting for one (never two at once)."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is None or row.pending_action:
            return None
        keep = {} if action == "edit" else {k: v for k, v in (row.pending_payload or {}).items() if k == "unsaved"}
        row.pending_action, row.pending_payload, row.last_error = action, ({**keep, **payload} if payload else keep or None), None
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def _unmark(ad_id: str, error: str | None = None, payload: Any = False) -> None:
    if error is None:
        _sites_follow([ad_id])
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is not None:
            row.pending_action = None
            if payload is not False:
                row.pending_payload = payload
            elif row.pending_payload:          # job done: what it needed goes, an unsaved edit text stays
                row.pending_payload = {k: v for k, v in row.pending_payload.items() if k == "unsaved"} or None
            if error is not None:
                row.last_error = error
            db.add(row)
            db.commit()


def enqueue_edit(ad_id: str, heading: str, description: str, price: float | None) -> bool:
    """Save title / description / price on willhaben as a background job. The text waits in the database, so a
    restart cannot lose it. False: the ad already waits for another action."""
    from app.willhaben.insert import InsertError
    if not heading.strip() or not description.strip():
        raise InsertError(t("Title and description must not be empty"))
    row = _mark(ad_id, "edit", {"edit": {"heading": heading, "description": description, "price": price}})
    if row is None:
        return False

    async def run(job: jobs.Job) -> str:
        try:
            r = await edit(ad_id, heading, description, price)
        except Exception as e:
            _unmark(ad_id, t("Saving failed: {error}", error=e),
                    {"unsaved": {"heading": heading, "description": description, "price": price}})
            raise
        _unmark(ad_id, payload=None)
        return t("Saved on willhaben – status now: {status}", status=(r.status if r else "") or "")

    unsaved = {"unsaved": {"heading": heading, "description": description, "price": price}}
    jobs.submit("myads-edit", t("Save „{title}“ on all sites", title=(heading or ad_id)[:60]), run,
                current=f"ad:{ad_id}", on_cancel=lambda: _unmark(ad_id, payload=unsaved), quiet=True)   # the text is kept
    return True


def enqueue_price(ad_id: str, price: float) -> bool:
    """Save a new price on willhaben as a background job; title and text stay as willhaben has them (loaded inside
    the job). False: the ad already waits for another action."""
    row = _mark(ad_id, "edit", {"edit": {"price": price}})
    if row is None:
        return False

    async def run(job: jobs.Job) -> str:
        from app.willhaben import insert
        try:
            ad = await insert.get_own_ad(get_session(), ad_id)
            r = await edit(ad_id, ad.get("heading") or "", insert.description_text(ad.get("description")), price)
        except Exception as e:
            _unmark(ad_id, t("Saving failed: {error}", error=e))
            raise
        _unmark(ad_id, payload=None)
        return t("Saved on willhaben – status now: {status}", status=(r.status if r else "") or "")

    jobs.submit("myads-edit", t("Save the price of „{title}“ on willhaben", title=(row.heading or ad_id)[:60]), run,
                current=f"ad:{ad_id}", on_cancel=lambda: _unmark(ad_id), quiet=True)
    return True


def _photo_ok(name: str, data: bytes) -> tuple[str, bytes]:
    """An upload as the sites take it: (name, bytes); HEIC/HEIF turned into JPEG (ad_creator.accepted). InsertError
    for another format or an unreadable file."""
    from pathlib import Path

    from app.services import ad_creator
    from app.willhaben.insert import InsertError
    kept = ad_creator.accepted(name, data)
    if kept is None or PHOTO_MIMES.get(kept[0]) is None:
        raise InsertError(t("Unsupported photo format: {name} (JPG, PNG, WebP, HEIC)", name=name))
    return Path(name).stem + kept[0], kept[1]


def _originals_dir(ad_id: str):
    from app.config import get_settings
    return get_settings().data_dir / "ad-originals" / str(ad_id)


def originals_map(ad_id: str, refs: list[str]) -> dict[str, str]:
    """{willhaben photo reference: original file} for the ad's photos in `refs` (its order now): what was recorded
    (MyAd.photo_originals), else – an ad published from a draft, not changed since – the draft's photos by position."""
    from pathlib import Path

    from sqlmodel import col

    from app.db import AdDraft
    with session() as db:
        row = db.get(MyAd, str(ad_id))
        stored = dict((row.photo_originals or {}) if row else {})
        d = db.exec(select(AdDraft).where(AdDraft.wh_ad_id == str(ad_id), AdDraft.status == "published")
                    .order_by(col(AdDraft.id).desc())).first()
        draft = list(d.image_paths or []) if d is not None else []
    if not stored and draft and len(draft) == len(refs):
        stored = dict(zip(refs, draft, strict=True))
    return {r: p for r, p in stored.items() if r in refs and Path(p).is_file()}


def enqueue_photos(ad_id: str, order: list[str], new_photos: list[tuple[str, bytes]]) -> bool:
    """Reorder / remove / add photos as a background job, on willhaben and then on the other sites the ad is on
    (Vinted: the same photos, the originals where known). New photos wait as files in the data folder until the
    upload; HEIC is turned into JPEG. False: the ad already waits for another action."""
    from pathlib import Path

    new_photos = [_photo_ok(name, data) for name, data in new_photos]
    row = _mark(ad_id, "photos")
    if row is None:
        return False
    folder = _photo_dir(ad_id)
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for i, (name, data) in enumerate(new_photos):
        path = folder / f"{i:02d}{Path(name).suffix.lower()}"
        path.write_bytes(data)
        files.append((name, path))

    async def run(job: jobs.Job) -> str:
        import shutil
        try:
            r = await set_photos(ad_id, order, [(name, path.read_bytes()) for name, path in files],
                                 originals=[path for _, path in files])
        except Exception as e:
            _unmark(ad_id, t("Saving the photos failed: {error}", error=e))
            raise
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        _unmark(ad_id)
        done = t("Photos saved on willhaben – status now: {status}", status=(r.status if r else "") or "")
        return done + (f" · {more}" if (more := await _photos_elsewhere(ad_id)) else "")

    def cancelled() -> None:
        import shutil
        _unmark(ad_id)
        shutil.rmtree(folder, ignore_errors=True)

    jobs.submit("myads-photos", t("Save the photos of „{title}“ on all sites", title=(row.heading or ad_id)[:60]), run,
                current=f"ad:{ad_id}", on_cancel=cancelled, quiet=True)
    return True


def enqueue_save(ad_id: str, heading: str, description: str, price: float | None, *, text: bool = True,
                 order: list[str] | None = None, new_photos: list[tuple[str, bytes]] = ()) -> bool:
    """The edit page's one "Save" (12-06): text and price and/or the photos as ONE background job – willhaben first,
    then the photos on the other sites. `text`: title, description or price changed; `order` (None: photos
    unchanged): the photos as the page has them. The result names each platform. False: the ad already waits."""
    from pathlib import Path

    from app.willhaben.insert import InsertError
    if order is None and not new_photos:
        return enqueue_edit(ad_id, heading, description, price) if text else False
    if not text:
        return enqueue_photos(ad_id, order or [], list(new_photos))
    if not heading.strip() or not description.strip():
        raise InsertError(t("Title and description must not be empty"))
    new_photos = [_photo_ok(name, data) for name, data in new_photos]
    unsaved = {"unsaved": {"heading": heading, "description": description, "price": price}}
    row = _mark(ad_id, "edit", {"edit": {"heading": heading, "description": description, "price": price}})
    if row is None:
        return False
    folder = _photo_dir(ad_id)
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for i, (name, data) in enumerate(new_photos):
        path = folder / f"{i:02d}{Path(name).suffix.lower()}"
        path.write_bytes(data)
        files.append((name, path))

    async def run(job: jobs.Job) -> str:
        import shutil
        try:
            try:
                await edit(ad_id, heading, description, price)
            except Exception as e:
                _unmark(ad_id, t("Saving failed: {error}", error=e), unsaved)
                raise
            try:
                r = await set_photos(ad_id, order or [], [(name, path.read_bytes()) for name, path in files],
                                     originals=[path for _, path in files])
            except Exception as e:      # the text is on willhaben; only the photos failed
                _unmark(ad_id, t("Saving the photos failed: {error}", error=e))
                raise
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        _unmark(ad_id, payload=None)
        done = t("willhaben: text and photos saved – status now: {status}", status=(r.status if r else "") or "")
        return done + (f" · {more}" if (more := await _photos_elsewhere(ad_id)) else "")

    def cancelled() -> None:
        import shutil
        _unmark(ad_id, payload=unsaved)
        shutil.rmtree(folder, ignore_errors=True)

    jobs.submit("myads-edit", t("Save „{title}“ on all sites", title=(heading or ad_id)[:60]), run,
                current=f"ad:{ad_id}", on_cancel=cancelled, quiet=True)
    return True


async def load_for_edit(ad_id: str) -> dict[str, Any]:
    """Current title, description (plain text) and price as willhaben has them."""
    from app.willhaben import insert
    s = get_session()
    ad = await insert.get_own_ad(s, ad_id)
    try:
        images = [{"reference": i["reference"], "thumb": insert.image_thumb(i)}
                  for i in (await insert.get_own_images(s, ad))["advertImage"]]
        images_error = None
    except (insert.InsertError, RuntimeError, ValueError) as e:      # text editing still works without photos
        log.info("photos of ad %s not loadable: %s", ad_id, e)
        images, images_error = [], str(e)
    return {"heading": ad.get("heading") or "", "description": insert.description_text(ad.get("description")),
            "price": ad.get("price"), "images": images, "images_error": images_error}


PHOTO_MIMES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
               ".gif": "image/gif"}


async def _photos_elsewhere(ad_id: str) -> str:
    """After a photo change on willhaben: the Vinted copy gets the same photos (crosspost.refresh_photos). Its failure
    shows on the ad's Vinted line; the willhaben change stands. "" when the ad is on no other site."""
    from app.services import crosspost
    with session() as db:
        row = db.get(MyAd, ad_id)
    if not (row and (row.vinted or {}).get("id")):
        return ""
    try:
        return await crosspost.refresh_photos(ad_id)
    except Exception as e:  # noqa: BLE001
        crosspost._set(ad_id, error=t("Photos not replaced: {error}", error=e))
        return t("Vinted: {error}", error=e)


async def set_photos(ad_id: str, order: list[str], new_photos: list[tuple[str, bytes]],
                     originals: list[Any] | None = None) -> MyAd | None:
    """Reorder / remove / add photos on willhaben (first = cover), then refresh the status. `originals`: the files of
    new_photos (same order), kept as the new photos' originals (MyAd.photo_originals) for the other sites."""
    import shutil
    from pathlib import Path

    from app.willhaben import insert
    files = []
    for name, data in new_photos:
        name, data = _photo_ok(name, data)
        files.append((name, data, PHOTO_MIMES[Path(name).suffix.lower()]))
    s = get_session()
    before = [i["reference"] for i in (await insert.get_own_images(s, await insert.get_own_ad(s, ad_id)))["advertImage"]]
    known = originals_map(ad_id, before)
    result = await insert.set_own_images(s, ad_id, order, files)
    # the new photos' references: those willhaben did not have before, in the order of their "new:<i>"
    new_refs = [i["reference"] for i in result if i.get("reference") not in before]
    new_idx = [int(o[4:]) for o in order if o.startswith("new:")]
    keep = _originals_dir(ad_id)
    for ref, idx in zip(new_refs, new_idx, strict=False):
        src = (originals or [None] * len(new_photos))[idx] if idx < len(new_photos) else None
        if src is not None and Path(src).is_file():
            keep.mkdir(parents=True, exist_ok=True)
            dest = keep / f"{ref.replace('/', '_')}{Path(str(src)).suffix}"
            shutil.copyfile(src, dest)
            known[ref] = str(dest)
    refs = [i.get("reference") for i in result]
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.last_action = t("photos changed on willhaben {when}", when=f"{utcnow():%d.%m. %H:%M}")
            row.photo_originals = {r: p for r, p in known.items() if r in refs} or None
            db.add(row)
            db.commit()
    try:
        await import_from_account()
    except (NotLoggedIn, SessionUnavailable, ValueError) as e:
        log.info("status refresh after photo change skipped: %s", e)
    with session() as db:
        return db.get(MyAd, ad_id)


@timeline.scoped(ad_id="ad_id", mine=lambda a: True)
async def ai_revise(ad_id: str, heading: str, description: str, price: float | None,
                    instruction: str) -> dict[str, Any]:
    """Claude revises title and description of a live ad by one instruction (nothing is saved).

    Gets the current text from the edit form, the ad's photos (up to 4) and category from the public page.
    Returns {heading, description, price_estimate, note, questions} as a proposal for the form (questions: what
    Claude could not tell, answered in the form and sent back as the next instruction).
    """
    import tempfile
    from pathlib import Path

    from app.llm.base import get_backend
    from app.llm.prompts import AD_SCHEMA, AD_SYSTEM, ad_refine_prompt
    from app.services import ad_images

    instruction = instruction.strip() or "Überarbeite das Inserat: klarer, verkaufsstärker, ehrlich."
    detail = None
    try:
        detail = await get_public().get_detail(ad_id)
    except WillhabenError as e:
        log.info("ad %s detail for AI edit failed: %s", ad_id, e)
    current = {"title": heading, "description": description,
               "category_hint": " > ".join(getattr(detail, "category_path", None) or []),
               "condition": "", "attributes": []}
    with tempfile.TemporaryDirectory(prefix="wh-edit-") as tmp:
        photos: list[Path] = []
        for i, url in enumerate((getattr(detail, "images", None) or [])[:4], 1):
            # through the shared downloader: counted in the access log and recorded like every willhaben request
            if p := await ad_images.download(url, Path(tmp), f"foto{i}"):
                photos.append(p)
        with session() as db:                # the ad's piece count keeps "N Stück verfügbar" in a revised text
            row = db.get(MyAd, ad_id)
        prompt = ad_refine_prompt(notes=f"Aktueller Preis: {price:g} €" if price else "",
                                  rules=selling.append_to(get_setting("reply_rules"), for_ad=True),
                                  n_images=len(photos), current=current, specs=None, product_name=None,
                                  instruction=instruction, quantity=row.quantity if row else None)
        result = await get_backend("ads").complete(system=AD_SYSTEM, prompt=prompt, schema=AD_SCHEMA, images=photos)
    from app.services.ad_creator import clean_text, questions_of

    d = result.data
    return {"heading": (d.get("title") or heading).strip()[:80],
            "description": (clean_text(d.get("description")) or description).strip(),
            "price_estimate": d.get("price_estimate"), "note": (d.get("note") or "").strip(),
            "questions": questions_of(d) or []}


async def edit(ad_id: str, heading: str, description: str, price: float | None) -> MyAd | None:
    """Save title/description/price on willhaben, then refresh the status (an edit may go to review)."""
    from app.willhaben import insert
    if not heading.strip() or not description.strip():
        raise insert.InsertError(t("Title and description must not be empty"))
    await insert.edit_own_ad(get_session(), ad_id, heading=heading, description=description, price=price)
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.heading = heading.strip()[:80]
            row.last_action = t("edited on willhaben {when}", when=f"{utcnow():%d.%m. %H:%M}")
            db.add(row)
            db.commit()
    try:
        await import_from_account()
    except (NotLoggedIn, SessionUnavailable, ValueError) as e:
        log.info("status refresh after edit skipped: %s", e)
    with session() as db:
        return db.get(MyAd, ad_id)


def set_auto_renew(ad_id: str, on: bool) -> None:
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.auto_renew = on
            db.add(row)
            db.commit()


MAX_QUANTITY = 999


def set_quantity(ad_id: str, quantity: int | None) -> None:
    """Pieces offered in the ad (None = one item) and the sale state that follows from them. Raises ValueError
    (message for the page) outside 1..999, below the pieces already sold, and blank while sales count: a single
    item has one state, its next sale or reset would undo every sale in the ledger. 1 without sales is one item,
    as on a new draft. Lowered to the pieces sold, the ad is sold out here as with its last piece (automatic answers
    stay as the owner set them); raised again after that, it is open again here. willhaben's status is not touched."""
    if quantity is not None and not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError(t("Pieces: a number from 1 to {max}", max=MAX_QUANTITY))
    with session() as db:
        row = current_ad(db, ad_id)
        if row is None:
            return
        sales = stock.active_sales(db, row.ad_id)          # newest first
        sold = sum(s.pieces for s in sales)
        if quantity is None and sold:
            raise ValueError(t("{n} piece is sold already – undo the sale first to clear the count", n=sold)
                             if sold == 1 else
                             t("{n} pieces are sold already – undo the sales first to clear the count", n=sold))
        if quantity is not None and quantity < sold:
            raise ValueError(t("{n} pieces are sold already – the number cannot be lower", n=sold))
        if quantity == 1 and not sold:
            quantity = None
        sold_out = quantity is not None and quantity == sold and row.sale_status != "sold"
        restocked = quantity is not None and quantity > sold and row.sale_status == "sold"
        # texts before the first change: t() opens a session of its own
        note = (t("Sold") if sold_out else
                t("{sold} sold · {left} available", sold=sold, left=quantity - sold) if restocked else None)
        row.quantity = quantity
        if sold_out:
            row.sale_status, row.sale_conversation_id, row.sale_at = "sold", sales[0].conversation_id, sales[0].created_at
            row.auto_renew_before_sale = row.auto_renew
            row.auto_renew = False    # sold: auto-renew must never reactivate or republish it
        elif restocked:
            row.sale_status = row.sale_conversation_id = row.sale_at = None
        if note:
            row.last_action = note
        db.add(row)
        db.commit()


_KEEP: Any = object()


def set_auto_reply(ad_id: str, on: bool, instructions: str, min_price: float | None = _KEEP) -> None:
    """Overwrites the instructions; `min_price` only changes when passed (None clears the floor)."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row:
            row.auto_reply, row.auto_reply_instructions = on, instructions.replace("\r\n", "\n").strip() or None
            if min_price is not _KEEP:
                row.min_price = min_price
            db.add(row)
            db.commit()


class AccountIds(set):
    """Ids of the account's ads; `complete` = the list had every ad, so an ad missing from it is gone."""
    complete = False


# willhaben statuses that end an ad's time online (or take it offline by hand): anything else an active ad reports
# for a moment is willhaben checking a change
ENDED_STATUSES = ("expired", "passive", "deactivated", "sold", "given_away", "reserved", "deleted")
_ENDED_WORDS = ("verkauft", "verschenkt", "reserviert", "deaktiviert", "passiv", "abgelaufen", "gelöscht", "sold",
                "given away", "reserved", "deactivated", "expired", "deleted")


def _follow_sale_status(row: MyAd, previous: str) -> None:
    """The sale status here follows what willhaben shows (the sold workflow writes both; this covers marks made on
    willhaben itself): sold there = sold here; reserved there = reserved here (buyer unknown) unless a sale is
    recorded; a reservation lifted on willhaben (reserved → active) lifts the local one too. A piece sold with
    PayLivery while more are left is no sell-out: the ad waits to go online again (relist). The switches turned off
    are remembered (an ad open again gets them back, sold.reopen)."""
    if row.status == "sold" and row.sale_status != "sold" and not row.relist:
        if not row.sale_status:
            row.auto_reply_before_sale = row.auto_reply
        row.auto_renew_before_sale = row.auto_renew
        row.sale_status, row.sale_at = "sold", utcnow()
        row.auto_reply, row.auto_renew = False, False
    elif row.status == "reserved" and row.sale_status is None:
        row.sale_status, row.sale_at = "reserved", utcnow()
    elif previous == "reserved" and row.status == "active" and row.sale_status == "reserved":
        row.sale_status = row.sale_conversation_id = row.sale_at = None


def ended(ad: Any) -> bool:
    """The status takes the ad offline for good or by hand (its id, or willhaben's word when the id is unknown)."""
    label = (getattr(ad, "status_label", None) or "").lower()
    return ad.status in ENDED_STATUSES or any(w in label for w in _ENDED_WORDS)


async def import_from_account(ads: AdvertList | None = None) -> AccountIds:
    """Add/update every ad of the logged-in account (`ads`: a list just loaded); returns their ids.

    The account list is the better source: it also knows deactivated and sold ads, which the public
    detail page would only report as gone. Sold ads that are no longer in a complete list were deleted on
    willhaben: they become "deleted" (the public page cannot tell, it never shows sold ads).
    """
    if ads is None:
        ads = await AccountClient(get_session()).my_adverts()
    ids = AccountIds(a.ad_id for a in ads)
    ids.complete = getattr(ads, "complete", False)
    if not ids.complete:    # then nothing is concluded from a missing ad: sold ads deleted on willhaben stay listed here
        log.info("account list incomplete: %d ads of %s", len(ads), getattr(ads, "total", None))
    newly_expired, relist, fresh = [], [], []
    with session() as db:
        for ad in ads:
            row = db.get(MyAd, ad.ad_id)
            if row is None:
                row = MyAd(ad_id=ad.ad_id)
                fresh.append(ad)
            previous = row.status
            row.heading = ad.heading or row.heading
            row.url, row.image_url = ad.url, ad.image_url or row.image_url
            if row.replaced_by:
                row.status = "replaced"   # republished under a new id; the old copy stays "Passiv" on willhaben
            elif has_ended(ad):
                row.status = "expired"    # ran out ("Passiv" on willhaben): auto-renew republishes it
            elif previous == "active" and not ended(ad):
                # willhaben checks a changed ad for a few seconds to minutes and reports another status meanwhile:
                # it stays in Active (it did not vanish from the list for a moment), with willhaben's word for it
                row.status = "active"
                if ad.status != "active":
                    row.last_action = t("willhaben is checking the change: {status}",
                                        status=ad.status_label or ad.status)
            else:
                row.status = ad.status if ad.status in ("active", "expired", "sold", "reserved", "deleted") \
                    else ad.status_label or ad.status
            row.published_at, row.end_date = ad.start or row.published_at, ad.end or row.end_date
            row.last_checked_at, row.last_error = utcnow(), None
            if row.relist and not relist_recent(row.relist):
                row.relist = None                # too old: going offline now is not that sale's doing
            _follow_sale_status(row, previous)
            db.add(row)
            if previous == "active" and row.status == "expired":
                newly_expired.append(row)
            if row.relist and not row.replaced_by and offline(ad) and not row.pending_action:
                relist.append(row.ad_id)         # taken offline after a PayLivery sale: online again as a new ad
        if ids.complete:
            for row in db.exec(select(MyAd).where(col(MyAd.ad_id).not_in(ids), MyAd.status != "deleted",
                                                  col(MyAd.replaced_by).is_(None),
                                                  col(MyAd.ad_id).not_like("vinted-%"))):   # only on Vinted
                if is_sold(row):
                    row.status, row.last_checked_at = "deleted", utcnow()
                    db.add(row)
        db.commit()
        for row in newly_expired:
            db.refresh(row)
    _adopt_renewals(fresh, ids)
    for row in newly_expired:
        await notify("ad_expired", t("Ad expired"), row.heading or row.ad_id, url=MYADVERTS_URL,
                     image=row.image_url, data={"ad_id": row.ad_id})
    for ad_id in relist:
        enqueue_relist(ad_id)
    return ids


async def check(ad_id: str, off_account: bool = False) -> MyAd | None:
    """Status from the public detail page. `off_account`: the ad is missing from the complete account list,
    so a vanished page means it was deleted (not just expired)."""
    try:
        detail = await get_public().get_detail(ad_id)
    except WillhabenError as e:
        with session() as db:
            row = db.get(MyAd, ad_id)
            if row:
                row.last_error, row.last_checked_at = str(e), utcnow()
                db.add(row)
                db.commit()
        return None
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is None:
            return None
        previous = row.status
        if detail is None and off_account:
            row.status = "deleted"
        elif previous == "sold":
            pass            # sold on willhaben: the public page only says "gone", keep the better status
        elif row.replaced_by:
            row.status = "replaced"   # republished under a new id: the old copy is gone, not expired
        elif detail is None:
            row.status = "expired"
        else:
            row.status = "active" if detail.status == "active" else "expired"
            row.heading, row.url = detail.heading, detail.url
            row.image_url = detail.images[0] if detail.images else row.image_url
            row.published_at, row.end_date = detail.published_at, detail.end_date
        row.last_checked_at, row.last_error = utcnow(), None
        db.add(row)
        db.commit()
        db.refresh(row)
    if previous == "active" and row.status == "expired":
        await notify("ad_expired", t("Ad expired"), row.heading or row.ad_id, url=MYADVERTS_URL,
                     image=row.image_url, data={"ad_id": row.ad_id})
    return row


def _set_payload(ad_id: str, **fields: Any) -> None:
    """Keys of the ad's pending_payload set (None: removed); the other keys stay."""
    with session() as db:
        r = db.get(MyAd, str(ad_id))
        if r is None:
            return
        payload = {**(r.pending_payload or {}), **fields}
        r.pending_payload = {k: v for k, v in payload.items() if v is not None} or None
        db.add(r)
        db.commit()


async def _republish(acct: AccountClient, ad_id: str, ads: list | None = None) -> str:
    """acct.reactivate – but when a former try left the new insertion unfinished (RepublishIncomplete), that draft is
    finished ("Fertigstellen") instead of republishing the old ad once more. Returns the ad id afterwards; the caller
    moves the links to it (_move_to_new_id) only now that it is published."""
    with session() as db:
        row = db.get(MyAd, str(ad_id))
        draft = (row.pending_payload or {}).get("republish_draft") if row is not None else None
    if draft and ads is None:
        ads = await acct.my_adverts()
    listed = next((a for a in ads or [] if draft and a.ad_id == draft), None)
    from app.willhaben.account import ACTION_FINALIZE
    if listed is not None and ACTION_FINALIZE not in (listed.actions or {}):
        _set_payload(ad_id, republish_draft=None)
        return str(draft)                     # finished meanwhile (by hand on willhaben): that is the new ad
    target = draft if listed is not None else str(ad_id)
    try:
        new_id = await (acct.reactivate(target, ads) if ads is not None else acct.reactivate(target))
    except RepublishIncomplete as e:
        _set_payload(ad_id, republish_draft=e.new_id)
        log.warning("ad %s: republished as %s but not finished – the next try finishes it", ad_id, e.new_id)
        raise
    if draft:
        _set_payload(ad_id, republish_draft=None)
    return new_id


async def _reactivate(row: MyAd) -> None:
    from app.willhaben.insert import InsertError

    sess = get_session()
    new_id = row.ad_id
    try:
        new_id = await _republish(AccountClient(sess), row.ad_id)
        action, err = t("reactivated"), None
    except (EndpointUnknown, NotLoggedIn, SessionUnavailable, InsertError, RuntimeError) as e:
        action, err = t("Reactivation needed manually"), str(e)
    with session() as db:
        r = db.get(MyAd, row.ad_id)
        r.last_action, r.last_error = action, err
        db.add(r)
        db.commit()
    if not err and new_id != row.ad_id:
        row = _move_to_new_id(row.ad_id, new_id)
        _keep_paylivery(new_id)
    if err:
        await notify("ad_expired", t("Please reactivate the ad"), f"{row.heading or row.ad_id} ({action})",
                     url=MYADVERTS_URL, image=row.image_url, data={"ad_id": row.ad_id})
    else:
        await notify("ad_renewed", t("Ad renewed automatically"), row.heading or row.ad_id, url=row.url,
                     image=row.image_url, data={"ad_id": row.ad_id})
        try:    # the account list, not the public page: a just republished ad is not public yet ("expired")
            await import_from_account()
        except (NotLoggedIn, SessionUnavailable, ValueError) as e:
            log.info("status refresh after renewal skipped: %s", e)


def _keep_paylivery(new_id: str) -> None:
    """After a republish (a new id): willhaben's "Neu veröffentlichen" leaves PayLivery behind (11-22: a renewed ad was
    pickup-only since). A job checks the new ad and turns PayLivery on as the replaced ad had it; nothing when it had
    none or the new one has it."""
    from app.services import crosspost
    try:
        crosspost.enqueue_paylivery(str(new_id), only_as_before=True)
    except Exception as e:  # noqa: BLE001 - the renewal stands either way
        log.warning("PayLivery check of the renewed ad %s not queued: %s", new_id, e)


def _move_to_new_id(old_id: str, new_id: str, *, by_hand: bool = False) -> MyAd:
    """A republished ad has a new willhaben id: copy the per-ad settings over. The old row stays (marked
    replaced, auto-renew off) because buyer chats keep pointing at the old id and still need its auto-reply
    settings. `by_hand`: renewed on willhaben's own site (_adopt_renewals) – the new row keeps the status and date
    the account list gave it."""
    keep = ("heading", "image_url", "auto_renew", "auto_reply", "auto_reply_instructions", "min_price",
            "parcel", "quantity", "vinted", "kleinanzeigen")
    with session() as db:
        old = db.get(MyAd, old_id)
        new = db.get(MyAd, new_id) or MyAd(ad_id=new_id)
        for k in keep:
            if hasattr(old, k):
                setattr(new, k, getattr(old, k))
        old.vinted = None                 # the Vinted item follows the live copy (services/crosspost.sync)
        old.kleinanzeigen = None          # ... and so does the Kleinanzeigen copy (no second posting of the ad)
        new.url = new.url or f"https://www.willhaben.at/iad/object?adId={new_id}"
        if not by_hand:
            new.status = "active"
        # a fresh start: willhaben reviews the new copy ("Passiv" for a while). With the old ad's date it counted as
        # deactivated long ago and its copies on Vinted and Kleinanzeigen were hidden (12-21); the review check
        # (in_review) looks at it until it is online. The account import puts willhaben's own date once it has one.
        new.published_at = new.published_at or utcnow()
        new.last_action = (t("renewed on willhaben (was {id}): linked to the other sites", id=old_id) if by_hand
                           else t("republished (was {id})", id=old_id))
        old.replaced_by, old.auto_renew, old.status = new_id, False, "replaced"
        db.add(new)
        db.add(old)
        db.commit()
        db.refresh(new)
    log.info("ad %s republished as %s", old_id, new_id)
    _sites_follow([new_id])          # a copy the app hid while the old ad was expired is shown again right away
    return new


def _title_key(title: str | None) -> str:
    return " ".join(str(title or "").lower().split())


def _linked_elsewhere(row: MyAd) -> bool:
    """The ad has a copy on another site that follows it (Vinted or Kleinanzeigen)."""
    vinted = row.vinted or {}
    return kleinanzeigen_copy_alive(row) or bool(vinted.get("id") and vinted.get("state") != "gone")


def _adopt_renewals(fresh: list, listed: AccountIds) -> list[tuple[str, str]]:
    """Ads renewed on willhaben's own site ("Neu veröffentlichen" there, not in this app) get a new id the app knows
    nothing about: the copies on Vinted and Kleinanzeigen stayed on the old ad, which ended – reserved there, and the
    new ad unlinked ("List" would post a second copy, 12-21). A new ad of the account takes the old one's place
    (_move_to_new_id) when the match is certain: exactly one ended ad with a copy elsewhere has its title, and exactly
    one new ad has that title; the new one is no unfinished draft and not older than the old one. Two live ads with
    the same title stay two items. Returns the (old, new) pairs."""
    from app.willhaben.account import ACTION_FINALIZE

    fresh = [a for a in fresh if not str(a.ad_id).startswith("vinted-") and ACTION_FINALIZE not in (a.actions or {})
             and a.status not in ("sold", "given_away", "deleted") and _title_key(a.heading)]
    if not fresh:
        return []
    with session() as db:
        rows = db.exec(select(MyAd).where(col(MyAd.replaced_by).is_(None),
                                          col(MyAd.ad_id).not_like("vinted-%"))).all()
        ended_rows = [r for r in rows if _linked_elsewhere(r) and not is_sold(r) and r.ad_id not in {a.ad_id for a in fresh}
                      and (r.status not in ("active", "reserved", "sold")
                           or (listed.complete and r.ad_id not in listed))]
    pairs = []
    for ad in fresh:
        key = _title_key(ad.heading)
        olds = [r for r in ended_rows if _title_key(r.heading) == key]
        news = [a for a in fresh if _title_key(a.heading) == key]
        if len(olds) != 1 or len(news) != 1:
            if olds:
                log.info("renewal on willhaben of %r not linked: %d ended and %d new ads with the title", ad.heading,
                         len(olds), len(news))
            continue
        old = olds[0]
        start = ad.start
        if start is not None and old.published_at is not None and \
                (start if start.tzinfo else start.replace(tzinfo=timezone.utc)) < \
                (old.published_at if old.published_at.tzinfo else old.published_at.replace(tzinfo=timezone.utc)):
            continue                         # older than the ended ad: not its renewal
        _move_to_new_id(old.ad_id, ad.ad_id, by_hand=True)
        log.info("ad %s renewed on willhaben as %s: the copies on the other sites follow it", old.ad_id, ad.ad_id)
        pairs.append((old.ad_id, ad.ad_id))
    return pairs


# ------------------------------------------------------------------ online again after a PayLivery sale
# willhaben takes an ad offline once a piece is bought with PayLivery. An ad with pieces left goes online again: in
# place when willhaben offers "Aktivieren" / "Neu veröffentlichen", otherwise (an ad marked sold offers neither) as a
# new ad copied from it (insert.copy_plan). The marker (MyAd.relist) is set by sold.on_paylivery_stage; the account
# import queues the job once willhaben shows the ad offline.
RELIST_CHECKS = 3       # still online after this many looks: willhaben kept it online, nothing to do
RELIST_TRIES = 3        # failed copies before the owner is asked to do it by hand
RELIST_CHECK_S = 600    # the next look while willhaben still shows the ad online, or after a failed try
# a marker older than this is dropped: an ad that goes offline later (expired, deactivated on willhaben's own site)
# is not this sale's doing. Covers the seller's 24 h to accept a paid purchase (each later stage arms it again).
RELIST_WINDOW = timedelta(hours=48)


def offline(ad: Any) -> bool:
    """willhaben shows the ad offline. A reserved ad is still listed publicly: a copy would be a second live ad."""
    label = (getattr(ad, "status_label", None) or "").lower()
    return (ended(ad) or has_ended(ad)) and ad.status != "reserved" and "reserv" not in label


def relist_recent(plan: dict[str, Any] | None) -> bool:
    """The marker is recent enough to act on (an older one is dropped by its readers)."""
    try:
        since = datetime.fromisoformat((plan or {}).get("since") or "")
    except ValueError:
        return False
    return (since if since.tzinfo else since.replace(tzinfo=timezone.utc)) >= utcnow() - RELIST_WINDOW


def _set_relist(ad_id: str, plan: dict[str, Any] | None) -> None:
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is not None:
            row.relist = plan
            db.add(row)
            db.commit()


def mark_relist(ad_id: str) -> None:
    """A piece was sold with PayLivery and more are left: put the ad online again once willhaben took it offline.
    Again for a later stage of the purchase (willhaben may take it offline only then): the looks start over, the
    failed tries and a willhaben draft of the copy are kept."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is None or row.replaced_by:
            return
        old = row.relist or {}
    _set_relist(ad_id, {**old, "since": utcnow().isoformat(), "checks": 0, "tries": int(old.get("tries") or 0)})


def _schedule_relist_check(ad_id: str) -> None:
    from app import scheduler as sched

    if not sched.scheduler.running:
        return
    sched.scheduler.add_job(_relist_check_job, "date", run_date=utcnow() + timedelta(seconds=RELIST_CHECK_S),
                            args=[ad_id], id=f"relist-{ad_id}", replace_existing=True)


async def _relist_check_job(ad_id: str) -> None:
    enqueue_relist(ad_id)


def enqueue_relist(ad_id: str) -> bool:
    """"Online again" as a background job (lane ads). False: no marker, or the ad already waits for another action."""
    with session() as db:
        row = db.get(MyAd, ad_id)
        if row is None or not row.relist:
            return False
    row = _mark(ad_id, "relist")
    if row is None:
        return False

    async def run(job: jobs.Job) -> str:
        try:
            msg = await relist(ad_id, job)
        except Exception as e:
            _unmark(ad_id, t("Not online again yet: {error}", error=e))
            raise
        _unmark(ad_id)
        return msg

    jobs.submit("myads-relist", t("Put „{title}“ online again", title=(row.heading or ad_id)[:60]), run,
                current=f"ad:{ad_id}", on_cancel=lambda: _unmark(ad_id), quiet=True)
    return True


REOPEN_NOTE = "reopen"       # Sale.note of the pieces "Online again" recorded because the ledger lacked them


def reopen(ad_id: str, available: int) -> bool:
    """"Online again" by hand for a sold ad: `available` pieces are still there. Pieces the ledger lacks (sold with
    PayLivery while willhaben's "sold" came first, or before the app counted such sales) are recorded: one per paid
    PayLivery chat without a sale (as the PayLivery hook would, so its later stages count nothing twice and a
    cancellation gives the piece back), the rest as one sale without a buyer. More pieces than the count left raise
    the count (a single item becomes an ad with a quantity). The ad sells on here (sold.reopen) and goes online again
    as after a PayLivery sale (relist, a background job). False: it already waits for another action. Raises
    ValueError (message for the page) outside 1..999."""
    from app.services import sold

    if not 1 <= available <= MAX_QUANTITY:
        raise ValueError(t("Pieces: a number from 1 to {max}", max=MAX_QUANTITY))
    note = t("{n} available, going online again", n=available)     # texts before the first change: t() opens a session
    bought = {s.conversation_id for s in stock.sales_of(ad_id)}
    paid = [c for c in reversed(sold.seller_conversations(ad_id))     # oldest chat first
            if c.id not in bought and (c.paylivery or {}).get("stage") in sold.PAID_STAGES]
    with session() as db:
        row = current_ad(db, ad_id)
        if row is None or row.pending_action:
            return False
        sold_n = sum(s.pieces for s in stock.active_sales(db, row.ad_id))
        missing = (row.quantity or 1) - sold_n - available
        for conv in paid[:max(missing, 0)]:
            amount = (conv.paylivery or {}).get("amount")
            db.add(Sale(ad_id=row.ad_id, conversation_id=conv.id, pieces=1, price=float(amount) if amount else None,
                        note=sold.PAYLIVERY_NOTE))
        if missing > len(paid):
            db.add(Sale(ad_id=row.ad_id, pieces=missing - len(paid), note=REOPEN_NOTE))
        total = sold_n + max(missing, 0) + available
        row.quantity = total if total > 1 else None
        sold.reopen(row)
        row.last_action = note
        db.add(row)
        db.commit()
        ad_id = row.ad_id
    mark_relist(ad_id)
    return enqueue_relist(ad_id)


async def relist(ad_id: str, job: jobs.Job | None = None) -> str:
    """Put an ad with pieces left online again after a PayLivery sale (marker MyAd.relist). Waits while willhaben
    still shows it online (a later look is scheduled); never makes a second live copy. Returns the result line."""
    with session() as db:
        row = db.get(MyAd, ad_id)
    plan = dict(row.relist or {}) if row is not None and not row.replaced_by else {}
    if not relist_recent(plan):
        if plan:
            _set_relist(ad_id, None)
        return t("Nothing to put online again")
    left = stock.remaining(ad_id)
    title, left = row.heading or ad_id, 1 if left is None else left      # a single item: only "Online again" (reopen)
    if left <= 0:
        _set_relist(ad_id, None)
        return t("No pieces left – not put online again")
    sess = get_session()
    acct = AccountClient(sess)
    ads = await acct.my_adverts()
    own = next((a for a in ads if a.ad_id == str(ad_id)), None)
    if own is None and getattr(ads, "complete", False):
        _set_relist(ad_id, None)         # deleted on willhaben: gone on purpose
        return t("„{title}“ was deleted on willhaben – not put online again", title=title)
    # missing from an incomplete list: its status is unknown, so it may still be online
    if own is None or not offline(own):
        plan["checks"] = int(plan.get("checks") or 0) + 1
        if plan["checks"] >= RELIST_CHECKS:
            _set_relist(ad_id, None)
            return t("„{title}“ is still online on willhaben – nothing to do", title=title)
        _set_relist(ad_id, plan)
        _schedule_relist_check(ad_id)
        return t("„{title}“ is still online on willhaben – looked at again later", title=title)
    plan["tries"] = int(plan.get("tries") or 0) + 1
    _set_relist(ad_id, plan)
    try:
        new_id = await _put_online(acct, sess, own, ads, job, draft=plan.get("draft"),
                                   remember=lambda wh_id: _set_relist(ad_id, {**plan, "draft": wh_id}))
    except Exception as e:
        if plan["tries"] >= RELIST_TRIES:
            _set_relist(ad_id, None)
            await notify("ad_expired", t("Please put the ad online again"),
                         t("{title}: {left} pieces left, willhaben took it offline after the PayLivery sale ({error})",
                           title=title, left=left, error=e), url=MYADVERTS_URL, image=row.image_url,
                         data={"ad_id": ad_id})
        else:
            _schedule_relist_check(ad_id)
        raise
    _set_relist(ad_id, None)
    if new_id != str(ad_id):
        new = _move_to_new_id(ad_id, new_id)
        _keep_paylivery(new_id)
    else:
        with session() as db:
            new = db.get(MyAd, ad_id)
            new.last_action = t("online again after the PayLivery sale")
            if new.sale_status == "reserved" and not new.sale_conversation_id:
                new.sale_status = new.sale_at = None     # willhaben's reservation for this purchase (_follow_sale_status)
            db.add(new)
            db.commit()
            db.refresh(new)
    await notify("ad_renewed", t("Ad online again"),
                 t("{title}: {left} pieces left", title=title, left=left), url=new.url, image=new.image_url,
                 data={"ad_id": new.ad_id})
    try:    # the account list: a just placed ad is not public yet
        await import_from_account()
    except (NotLoggedIn, SessionUnavailable, ValueError) as e:
        log.info("status refresh after relisting skipped: %s", e)
    log.info("ad %s online again as %s after a PayLivery sale (%d left)", ad_id, new_id, left)
    return t("„{title}“ online again ({left} pieces left)", title=title, left=left)


def offers_reactivation(own: Any) -> bool:
    """willhaben itself can put the ad online again: Aktivieren, Fertigstellen or Neu veröffentlichen."""
    from app.willhaben.account import ACTION_ACTIVATE, ACTION_FINALIZE, ACTION_REPUBLISH, REPUBLISHABLE

    links = own.actions or {}
    return ACTION_ACTIVATE in links or ACTION_FINALIZE in links or (ACTION_REPUBLISH in links
                                                                     and own.status in REPUBLISHABLE)


async def _put_online(acct: AccountClient, sess, own: Any, ads: list, job: jobs.Job | None, draft: str | None,
                      remember) -> str:
    """An offline ad online again: willhaben's own button when it offers one, else placed again as a new ad (a
    "Passiv" ad willhaben took offline itself, e.g. for wrong details, has no button at all). Returns the ad id."""
    if offers_reactivation(own):
        return await _republish(acct, own.ad_id, ads)
    return await _copy_as_new(sess, own.ad_id, draft, remember, job)


async def _copy_as_new(sess, ad_id: str, draft: str | None, remember, job: jobs.Job | None) -> str:
    """The ad placed again as a new ad: text, category, attributes, photos and shipping from the old one. A draft a
    former try left on willhaben (`draft`) is finished instead of starting another one; `remember(wh_id)` keeps the
    draft of this try for the next."""
    import tempfile
    from pathlib import Path

    from app.services import ad_images
    from app.willhaben import insert

    copy = await insert.copy_plan(sess, ad_id)        # read-only: nothing is created when this fails
    photos = []
    with tempfile.TemporaryDirectory(prefix="wh-relist-") as tmp:
        for i, url in enumerate(copy["photos"], 1):
            p = await ad_images.download(url, Path(tmp), f"foto{i}")
            if p is None:
                raise insert.InsertError(t("Photo {i} of the ad could not be loaded", i=i))
            photos.append((p.name, p.read_bytes(), PHOTO_MIMES.get(p.suffix.lower(), "image/jpeg")))

    def on_step(step: str, i: int = 0, n: int = 0) -> None:
        if job is not None:
            job.progress(0, t("Uploading photo {i}/{n}", i=i, n=n) if step == "photo" else t("Saving the ad"),
                         f"ad:{ad_id}")

    ship = copy["shipping"] if copy["shipping"]["handover"] != "pickup" else None
    res = await insert.publish(sess, copy["ad"], photos, existing_ad_id=draft, on_presaved=remember,
                               shipping=ship, on_step=on_step)
    return str(res["ad_id"])


REVIEW_WINDOW = timedelta(hours=24)     # a new ad still in willhaben's review is looked at again within this time
REVIEW_STATES = ("Passiv", "unknown")   # right after publishing: in review, or not seen in the account list yet


def in_review(now: datetime | None = None) -> list[str]:
    """New ads (published within REVIEW_WINDOW) whose online status is not known yet: still in willhaben's review or
    not in the account list yet."""
    since = (now or utcnow()) - REVIEW_WINDOW
    with session() as db:
        rows = db.exec(select(MyAd).where(col(MyAd.status).in_(REVIEW_STATES), col(MyAd.replaced_by).is_(None),
                                          col(MyAd.published_at).is_not(None))).all()
    return [r.ad_id for r in rows if (r.published_at if r.published_at.tzinfo else
                                      r.published_at.replace(tzinfo=timezone.utc)) >= since]


async def review_check_job() -> None:
    """Every few minutes while new ads wait for willhaben's review: their online status from the account list (one
    request), then their Vinted state – instead of "in review" until the daily update (10-29). Nothing while none
    waits."""
    waiting = in_review()
    if not waiting:
        return
    try:
        await import_from_account()
    except (NotLoggedIn, SessionUnavailable, ValueError) as e:
        log.info("status of new ads not read: %s", e)
        return
    from app.services import crosspost
    with session() as db:
        online = [i for i in waiting if (row := db.get(MyAd, i)) is not None and row.status == "active"]
    if online:
        log.info("new ads online on willhaben now: %s", ", ".join(online))
        crosspost.schedule_sync_many(online)
        from app.services import crosspost_kleinanzeigen
        crosspost_kleinanzeigen.review_done(online)     # "also on Kleinanzeigen" waited for this
        for ad_id in online:                            # a renewed ad's copy there follows it (no-op without one)
            crosspost_kleinanzeigen.schedule_sync(ad_id)


def start_update(label: str | None = None) -> jobs.Job:
    """"Update from willhaben" as a background job (an update already waiting in the queue is reused)."""
    return jobs.submit("myads-update", label or t("Update my ads from willhaben"), _run_update, reuse_queued=True)


async def scheduled_update() -> None:
    await start_update(t("Daily update of my ads")).task     # Vinted included (_run_update)


async def _run_update(job: jobs.Job) -> str:
    res = await check_all(job)
    msg = t("{checked} checked, {warned} warnings, {reactivated} reactivations",
            checked=res["checked"], warned=res["warned"], reactivated=res["reactivation"])
    if res["imported"]:
        msg = t("{n} loaded from willhaben", n=res["imported"]) + ", " + msg
    if res["deleted"]:
        msg += ", " + t("{n} deleted on willhaben", n=res["deleted"])
    from app.services import crosspost
    try:                                   # then Vinted: the ads also there in step, items only there taken in
        job.progress(0, t("Reading Vinted"))
        done = await crosspost.sync()
        if done.get("new"):
            msg += ", " + t("{n} only on Vinted", n=done["new"])
    except Exception as e:  # noqa: BLE001 - Vinted logged out, slow: the hourly sync tries again
        log.info("vinted part of the update failed: %s", e)
    return msg


async def check_all(job: jobs.Job | None = None) -> dict[str, int]:
    warn_days = int(get_setting("expiry_warn_days") or 3)
    imported: set[str] = set()
    if job:
        job.progress(0, t("Loading the ad list from willhaben"))
    with session() as db:
        known = set(db.exec(select(MyAd.ad_id).where(MyAd.status != "deleted")))
    try:
        imported = await import_from_account()
    except (NotLoggedIn, SessionUnavailable, ValueError) as e:
        log.info("my-ads import skipped: %s", e)
    complete = getattr(imported, "complete", False)
    with session() as db:
        rows = list(db.exec(select(MyAd)))
    ids = [r.ad_id for r in rows if r.status != "deleted"]
    # not in the account list: renewed under a new id, sold (the public page never shows those) and ads being
    # changed right now need no lookup; the rest gets one public detail request each
    lookups = [r.ad_id for r in rows if r.ad_id not in imported and r.status != "deleted" and not r.replaced_by
               and not r.pending_action and not is_sold(r)]
    if job:
        job.total = len(lookups)
    counts = {"imported": len(imported), "checked": 0, "warned": 0, "reactivation": 0, "deleted": 0}
    for ad_id in ids:
        if ad_id in lookups:
            if job:
                job.progress(lookups.index(ad_id), t("Checking „{title}“", title=next(
                    (r.heading or ad_id for r in rows if r.ad_id == ad_id), ad_id)), f"ad:{ad_id}")
            row = await check(ad_id, off_account=complete)   # added by hand / not in the account list
            if row is not None and row.status == "deleted":
                continue
        else:
            with session() as db:
                row = db.get(MyAd, ad_id)
        if row is None:
            continue
        counts["checked"] += 1
        if row.sale_status == "sold":
            continue    # sold (sold workflow): no expiry warnings, never reactivated/republished
        if row.status == "active" and row.end_date and row.end_date - utcnow() < timedelta(days=warn_days) \
                and row.notified_expiry_for != row.end_date:
            await notify("ad_expiring", t("Ad expires soon"),
                         t("{title}: ends {when} UTC", title=row.heading, when=f"{row.end_date:%d.%m. %H:%M}"), url=row.url,
                         image=row.image_url, data={"ad_id": row.ad_id, "end_date": row.end_date.isoformat()})
            with session() as db:
                r = db.get(MyAd, ad_id)
                r.notified_expiry_for = row.end_date
                db.add(r)
                db.commit()
            counts["warned"] += 1
        if row.status == "expired" and row.auto_renew and not row.pending_action:   # a queued delete/sold wins
            await _reactivate(row)
            counts["reactivation"] += 1
    with session() as db:
        counts["deleted"] = len(known & set(db.exec(select(MyAd.ad_id).where(MyAd.status == "deleted"))))
    return counts
