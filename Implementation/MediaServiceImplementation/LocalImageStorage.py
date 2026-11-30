"""Fotos de productos guardadas en la carpeta local `instance/uploads` (no se sube a Git).

Seguridad: el nombre lo genera el servidor (uuid4 en hexadecimal + extensión de una lista
blanca), nunca el nombre que manda la persona; al leer, la clave se valida con una expresión
regular antes de tocar el disco (sin `../`).
"""
import uuid
from pathlib import Path

from flask import current_app

from Interfaces.MediaServiceInterface.IImageStorage import IImageStorage
from Security import IMAGE_KEY_RE

ALLOWED_EXTENSIONS = {"jpg", "png", "webp"}


class LocalImageStorage(IImageStorage):
    @property
    def root(self):
        folder = Path(current_app.instance_path) / "uploads"
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def save(self, data, extension):
        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError("Extensión no permitida")
        key = f"{uuid.uuid4().hex}.{extension}"
        (self.root / key).write_bytes(data)
        return key

    def path_of(self, key):
        if not isinstance(key, str) or not IMAGE_KEY_RE.match(key):
            return None
        path = self.root / key
        return path if path.is_file() else None

    def delete(self, key):
        path = self.path_of(key)
        if path is not None:
            path.unlink()
