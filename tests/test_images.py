"""Fotos de productos: almacenamiento, validación, subida y lectura segura."""
import io
import re

import pytest

from .conftest import get_csrf

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64
FORM = {"name": "Teclado inalambrico compacto", "category": "computer-accessories",
        "description": "Descripcion de prueba del producto", "price": "749.00", "stock": "15", "condition": "NEW"}


def test_local_storage_uses_random_names_and_rejects_bad_keys(app):
    from Core.ServiceRegistry import image_storage

    with app.app_context():
        storage = image_storage()
        key = storage.save(PNG, "png")
        assert len(key) == 36 and key.endswith(".png") and storage.path_of(key).is_file()
        assert storage.path_of("../secreto.png") is None
        storage.delete(key)
        assert storage.path_of(key) is None
        with pytest.raises(ValueError):
            storage.save(b"x", "svg")


def test_detect_extension_uses_the_first_bytes_not_the_name():
    from View.ProductViews.Utils.ImageUpload import detect_extension

    assert detect_extension(b"\xff\xd8\xff\xe0abc") == "jpg"
    assert detect_extension(PNG[:16]) == "png"
    assert detect_extension(b"RIFF\x00\x00\x00\x00WEBPxx") == "webp"
    for fake in (b"MZ\x90\x00", b"<svg onload=alert(1)>", b"GIF89a", b""):
        assert detect_extension(fake) is None


@pytest.mark.parametrize("key", ["../etc/passwd", "..%2f..%2fapp.py", "x.png", "a" * 32 + ".exe", "A" * 32 + ".png"])
def test_media_route_rejects_bad_keys(client, key):
    assert client.get(f"/items/media/{key}").status_code == 404


def _upload(client, files, path="/items/new", extra=None, token_path=None):
    data = dict(FORM, **(extra or {}))
    data["csrf_token"] = get_csrf(client, token_path or path)
    data["images"] = [(io.BytesIO(content), name) for name, content in files]
    return client.post(path, data=data, content_type="multipart/form-data")


def _stored(table, name):
    return next(i for i in table.items.values() if i["name"] == name)


def test_owner_uploads_photos_and_they_are_served(as_alice, table):
    assert _upload(as_alice, [("a.png", PNG), ("b.jpg", JPG), ("c.webp", WEBP)]).status_code == 302
    item = _stored(table, FORM["name"])
    assert len(item["images"]) == 3
    assert all(re.fullmatch(r"[0-9a-f]{32}\.(png|jpg|webp)", key) for key in item["images"])
    for key, mimetype in zip(item["images"], ("image/png", "image/jpeg", "image/webp"), strict=True):
        served = as_alice.get(f"/items/media/{key}")
        assert served.status_code == 200 and served.mimetype == mimetype
        assert served.headers["X-Content-Type-Options"] == "nosniff"


def test_uploaded_file_names_are_never_trusted(as_alice, table):
    _upload(as_alice, [("../../evil.php", PNG)])
    key = _stored(table, FORM["name"])["images"][0]
    assert "evil" not in key and ".php" not in key


@pytest.mark.parametrize("content", [b"MZ\x90\x00 programa", b"<svg onload=alert(1)></svg>", b"GIF89a...."])
def test_non_photos_are_rejected(as_alice, table, content):
    response = _upload(as_alice, [("foto.png", content)])
    assert response.status_code == 200 and "Solo se aceptan fotos" in response.get_data(as_text=True)
    assert not [i for i in table.items.values() if i["name"] == FORM["name"]]


def test_photo_over_2mb_is_rejected(as_alice):
    response = _upload(as_alice, [("grande.png", PNG + b"\x00" * (2 * 1024 * 1024))])
    assert response.status_code == 200 and "máximo 2 MB" in response.get_data(as_text=True)


def test_more_than_five_photos_are_rejected(as_alice):
    response = _upload(as_alice, [(f"{n}.png", PNG) for n in range(6)])
    assert response.status_code == 200 and "máximo 5 fotos" in response.get_data(as_text=True)


def test_edit_can_remove_and_add_photos(as_alice, table):
    _upload(as_alice, [("a.png", PNG), ("b.jpg", JPG)])
    item = _stored(table, FORM["name"])
    first, second = item["images"]
    pid = item["product_id"]
    data = dict(FORM, version=str(item["version"]), remove_images=first)
    data["csrf_token"] = get_csrf(as_alice, f"/items/{pid}/edit")
    data["images"] = [(io.BytesIO(WEBP), "nueva.webp")]
    assert as_alice.post(f"/items/{pid}/edit", data=data, content_type="multipart/form-data").status_code == 302
    updated = table.items[pid]["images"]
    assert first not in updated and second in updated and len(updated) == 2
    assert as_alice.get(f"/items/media/{first}").status_code == 404      # se borró del disco


def test_detail_shows_the_photo_carousel(client, table):
    table.items["PROD-001"]["images"] = ["a" * 32 + ".png", "b" * 32 + ".jpg"]
    detail = client.get("/items/PROD-001").get_data(as_text=True)
    assert 'id="carousel"' in detail and "/items/media/" + "a" * 32 + ".png" in detail
    assert detail.count("carousel-dot") >= 2


def test_detail_without_photos_keeps_the_icon_and_has_no_carousel(client):
    detail = client.get("/items/PROD-001").get_data(as_text=True)
    assert 'id="carousel"' not in detail
    
    

def test_carousel_script_loads_only_with_several_photos(client, table):
    table.items["PROD-001"]["images"] = ["a" * 32 + ".png", "b" * 32 + ".jpg"]
    assert "Carousel.js" in client.get("/items/PROD-001").get_data(as_text=True)
    table.items["PROD-001"]["images"] = ["a" * 32 + ".png"]
    assert "Carousel.js" not in client.get("/items/PROD-001").get_data(as_text=True)
    
    

def test_cards_show_the_first_photo(client, table):
    table.items["PROD-001"]["images"] = ["a" * 32 + ".png", "b" * 32 + ".jpg"]
    catalog = client.get("/items/").get_data(as_text=True)
    assert "tile-photo" in catalog and "/items/media/" + "a" * 32 + ".png" in catalog
    assert "/items/media/" + "b" * 32 + ".jpg" not in catalog


def test_cards_without_photos_keep_the_icon(client):
    assert "tile-photo" not in client.get("/items/").get_data(as_text=True)