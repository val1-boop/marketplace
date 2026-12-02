"""Servidor de desarrollo local que no revela versiones.

El servidor integrado de Werkzeug agrega "Server: Werkzeug/x.y.z Python/3.13" a cada respuesta, y
cualquiera con las herramientas de desarrollador (pestaña Red) lo ve. Aquí se reemplaza por un texto
neutro, igual que hace gunicorn.conf.py en producción. Solo es para desarrollo y demostraciones locales.
"""
from werkzeug.serving import WSGIRequestHandler

SERVER_NAME = "webserver"


class QuietRequestHandler(WSGIRequestHandler):
    def version_string(self):
        return SERVER_NAME


def run_local(app, port):
    """Arranca Flask en 127.0.0.1 (nunca en 0.0.0.0) y sin debug."""
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, request_handler=QuietRequestHandler)
