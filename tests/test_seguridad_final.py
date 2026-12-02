"""Endurecimiento final: el servidor local no revela versiones, redirecciones seguras y que no se cuelen secretos."""
import http.client
import re
import threading
from pathlib import Path

import pytest
from werkzeug.serving import make_server

from Core.DevServer import SERVER_NAME, QuietRequestHandler, run_local
from Security import is_safe_redirect

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "instance", "certs", "__pycache__", ".pytest_cache", "node_modules"}
SKIP_FILES = {".env", "MANIFEST.sha256"}


def test_dev_server_hides_framework_and_python_versions(app):
    server = make_server("127.0.0.1", 0, app, request_handler=QuietRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        connection.request("GET", "/auth/login", headers={"Host": "localhost"})
        response = connection.getresponse()
        response.read()
        header = response.getheader("Server")
    finally:
        server.shutdown()
        thread.join(timeout=5)
    assert response.status == 200
    assert header == SERVER_NAME and "Werkzeug" not in header and "Python" not in header


def test_local_server_is_loopback_only_without_debug():
    captured = {}

    class FakeApp:
        def run(self, **kwargs):
            captured.update(kwargs)

    run_local(FakeApp(), 5000)
    assert captured["host"] == "127.0.0.1" and captured["debug"] is False and captured["use_reloader"] is False
    assert captured["request_handler"] is QuietRequestHandler and captured["port"] == 5000


def test_responses_carry_security_headers_and_no_server_banner(client):
    response = client.get("/auth/login")
    headers = response.headers
    policy = headers["Content-Security-Policy"]
    assert "default-src 'self'" in policy and "unsafe-" not in policy
    assert headers["X-Frame-Options"] == "DENY" and headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cache-Control"] == "no-store" and "X-Powered-By" not in headers and "Server" not in headers


@pytest.mark.parametrize("target", ["/\t/evil.com", "/\n/evil.com", "/\r/evil.com", "/\x7f/evil.com", "/‮/evil.com",
                                    "/​/evil.com", "/ /evil.com", "//evil.com", "/\\evil.com", "https://evil.com",
                                    "javascript:alert(1)", "", None, "/" + "a" * 600])
def test_redirects_reject_control_and_format_characters(target):
    assert is_safe_redirect(target) is False


@pytest.mark.parametrize("target", ["/dashboard", "/items/?q=cámara&page=2", "/orders/", "/items/PROD-00000001"])
def test_redirects_keep_normal_paths(target):
    assert is_safe_redirect(target) is True


def _tracked_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or any(part in SKIP_DIRS for part in rel.parts) or rel.name in SKIP_FILES:
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf", ".docx", ".woff", ".woff2", ".ico", ".pyc", ".db"}:
            continue
        yield path, rel


def test_no_real_secrets_in_the_project_files():
    """Red de seguridad: si alguien pega una clave real en un archivo, la prueba falla antes del commit."""
    patterns = {
        "clave de acceso de AWS": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
        "llave privada": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "token de sesion de AWS": re.compile(r"aws_session_token\s*[=:]\s*['\"]?[A-Za-z0-9/+=]{60,}", re.IGNORECASE),
    }
    api_url = re.compile(r"https://([a-z0-9]{8,12})\.execute-api\.[a-z0-9-]+\.amazonaws\.com")
    harmless = {"abc123xyz", "pruebas", "fake", "xxxxxxxxxx", "tu-api-id", "apiid"}
    found = []
    for path, rel in _tracked_files():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, pattern in patterns.items():
            if pattern.search(text):
                found.append((str(rel), name))
        for match in api_url.finditer(text):
            if match.group(1) not in harmless:
                found.append((str(rel), "URL real de API Gateway"))
    assert found == []


def test_env_file_and_uploads_are_never_versioned_or_copied_into_images():
    for name in (".gitignore", ".dockerignore"):
        lines = {line.strip() for line in (ROOT / name).read_text(encoding="utf-8").splitlines()}
        assert ".env" in lines, name
    assert "instance/" in {line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}


def test_admin_cannot_delete_their_own_account(as_admin, app):
    from Core.Extensions import db
    from Models import User

    from .conftest import IDS, post_form

    response = post_form(as_admin, f"/users/{IDS['admin']}/delete", {}, token_path="/users/")
    assert response.status_code == 302
    with app.app_context():
        admin = db.session.get(User, IDS["admin"])
        assert admin.status == "active" and admin.role == "admin"
    assert as_admin.get("/users/").status_code == 200       # la sesión sigue viva: no se eliminó
