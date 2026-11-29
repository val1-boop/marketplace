"""Fotos de productos: almacenamiento, validación, subida y lectura segura."""
import pytest

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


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