"""iPhone photos (HEIC/HEIF) are turned into JPEG at upload; a photo the app cannot use is said, not dropped silently."""
import io

import pytest
from PIL import Image

from app.services import ad_batch, ad_creator

pillow_heif = pytest.importorskip("pillow_heif")


def _heic(w=40, h=20, orientation=None) -> bytes:
    img = Image.new("RGB", (w, h), (200, 30, 30))
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation                      # 6: the camera was held upright (rotate 90°)
    out = io.BytesIO()
    pillow_heif.from_pillow(img).save(out, quality=80, exif=exif.tobytes() if orientation else None)
    return out.getvalue()


def test_heic_becomes_an_upright_jpeg():
    ext, data = ad_creator.accepted("IMG_0001.HEIC", _heic(orientation=6))
    assert ext == ".jpg" and data[:3] == b"\xff\xd8\xff"
    with Image.open(io.BytesIO(data)) as im:
        assert im.size == (20, 40)                       # turned by its EXIF orientation
    assert ad_creator.accepted("x.heif", _heic())[0] == ".jpg"
    assert ad_creator.accepted("broken.heic", b"not an image") is None
    assert ad_creator.accepted("photo.tiff", b"II*\x00") is None and ad_creator.accepted("a.jpg", b"") is None


def test_a_draft_keeps_the_converted_photo(tmp_path):
    paths = ad_creator.save_images(999, [("IMG_1.HEIC", _heic()), ("b.png", b"\x89PNG..."), ("c.tiff", b"II*\x00")])
    assert [p.rsplit("/", 1)[1] for p in paths] == ["01.jpg", "02.png"]


def test_the_batch_takes_heic_too():
    b = ad_batch.new_batch("")
    assert ad_batch.add_image(b.id, "IMG_2.HEIC", _heic()) and ad_batch.get(b.id).image_paths[-1].endswith(".jpg")


def test_the_draft_page_says_a_photo_was_skipped(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.services import jobs
    monkeypatch.setattr(jobs, "submit", lambda *a, **k: None)          # Claude does not write in this test
    with TestClient(app) as c:
        r = c.post("/new-ad", data={"notes": "Lampe"}, follow_redirects=False,
                   files=[("photos", ("IMG_3.HEIC", _heic(), "image/heic")), ("photos", ("d.tiff", b"II*\x00", "image/tiff"))])
        assert r.status_code == 303 and "1%20photos%20could%20not%20be%20used" in r.headers["location"]
