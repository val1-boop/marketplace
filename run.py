"""Servidor de desarrollo local. Nunca usa debug (el debugger de Werkzeug permite RCE)."""
import os

from Core import create_app
from Core.DevServer import run_local

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    run_local(app, port)
