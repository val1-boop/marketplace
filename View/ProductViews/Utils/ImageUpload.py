"""Validación de las fotos que sube un vendedor (antes de guardarlas).

No se confía en el nombre ni en el tipo que declara el navegador: se leen los PRIMEROS BYTES del
archivo y se comparan con las firmas de JPG, PNG y WebP. SVG y cualquier otro formato se rechazan
(un SVG puede llevar scripts).
"""
MAX_IMAGES = 5
MAX_IMAGE_BYTES = 2 * 1024 * 1024          # 2 MB por foto
REQUEST_LIMIT = 11 * 1024 * 1024           # tope de la petición completa (5 fotos + formulario)


class ImageRejected(ValueError):
    """La foto no cumple las reglas; el mensaje se muestra a la persona."""


def detect_extension(head):
    """Devuelve 'jpg', 'png' o 'webp' según los primeros bytes, o None si no es una foto válida."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def read_images(files, already=0):
    """`files`: lista de FileStorage del formulario. Devuelve [(bytes, extensión)] ya validados."""
    chosen = [f for f in (files or []) if f is not None and getattr(f, "filename", "")]
    if already + len(chosen) > MAX_IMAGES:
        raise ImageRejected(f"Cada producto admite máximo {MAX_IMAGES} fotos.")
    result = []
    for upload in chosen:
        data = upload.stream.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageRejected("Cada foto debe pesar máximo 2 MB.")
        extension = detect_extension(data[:16])
        if extension is None:
            raise ImageRejected("Solo se aceptan fotos JPG, PNG o WebP.")
        result.append((data, extension))
    return result
