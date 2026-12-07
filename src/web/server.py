# maly serwer HTTP z biblioteki standardowej, podaje interfejs (HTML, CSS, JS) i odpowiada na zapytania /api/...
# dziala tylko na 127.0.0.1, wiec z innego komputera nikt sie nie polaczy
# wszystko dzieje sie w jednym watku, dlatego polaczenie z SQLite mozna uzywac bez blokad

from __future__ import annotations

import inspect
import json
import mimetypes
import os
import secrets
import sys
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Callable

from models import LauncherError, ModpackManager

from .api import WebApi


# folder z plikami interfejsu, w aplikacji z PyInstallera lezy w sys._MEIPASS
def static_dir() -> str:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "web", "static")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


class LauncherServer(HTTPServer):
    # serwer pamieta api i losowy token, bez tokenu /api nie odpowiada
    # token chroni przed tym, zeby obca strona w przegladarce wysylala zapytania do naszej aplikacji
    def __init__(self, api: WebApi, port: int = 0) -> None:
        super().__init__(("127.0.0.1", port), _Handler)
        self.api = api
        self.token = secrets.token_urlsafe(24)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/"


class _Handler(BaseHTTPRequestHandler):
    server: LauncherServer

    # GET: strona i pliki statyczne
    def do_GET(self) -> None:
        if not self._host_ok():
            return self._send(403, b"Forbidden", "text/plain")
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self._send_index()
        if path.startswith("/static/"):
            return self._send_static(path[len("/static/"):])
        self._send(404, b"Not found", "text/plain")

    # POST /api/<metoda>: JSON z parametrami -> metoda WebApi -> JSON z wynikiem
    def do_POST(self) -> None:
        if not self._host_ok() or self.headers.get("X-Launcher-Token") != self.server.token:
            return self._json(403, {"ok": False, "error": "Brak dostępu.", "kind": "Forbidden"})
        name = self.path[len("/api/"):] if self.path.startswith("/api/") else ""
        if name not in WebApi.PUBLIC:
            return self._json(404, {"ok": False, "error": f"Nieznana akcja „{name}”.", "kind": "NotFound"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            params = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(params, dict):
                raise ValueError("params")
        except ValueError:
            return self._json(400, {"ok": False, "error": "Niepoprawne dane zapytania.", "kind": "BadRequest"})
        method: Callable = getattr(self.server.api, name)
        try:
            inspect.signature(method).bind(**params)  # czy sa wszystkie pola i nie ma obcych
        except TypeError:
            return self._json(400, {"ok": False, "error": "Brakuje pól w zapytaniu.", "kind": "BadRequest"})
        try:
            result = method(**params)
        except LauncherError as error:
            # bledy z logiki (LAB 5) ida do interfejsu razem z nazwa klasy bledu
            return self._json(200, {"ok": False, "error": str(error), "kind": type(error).__name__})
        except Exception as error:  # blad programu, nie danych: pokazujemy komunikat zamiast zrywac polaczenie
            traceback.print_exc()
            return self._json(500, {"ok": False, "error": f"Błąd programu: {error}", "kind": type(error).__name__})
        self._json(200, {"ok": True, **result})

    # strona glowna, wstawiamy do niej token
    def _send_index(self) -> None:
        with open(os.path.join(static_dir(), "index.html"), encoding="utf-8") as file:
            html = file.read().replace("{{TOKEN}}", self.server.token)
        self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")

    # pliki css/js/svg, tylko z folderu static
    def _send_static(self, relative: str) -> None:
        root = os.path.realpath(static_dir())
        full = os.path.realpath(os.path.join(root, relative))
        if not full.startswith(root + os.sep) or not os.path.isfile(full):
            return self._send(404, b"Not found", "text/plain")
        content_type = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type.endswith("javascript"):
            content_type += "; charset=utf-8"
        with open(full, "rb") as file:
            self._send(200, file.read(), content_type)

    # akceptujemy tylko adres naszego serwera (ochrona przed DNS rebinding)
    def _host_ok(self) -> bool:
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def _json(self, status: int, data: dict) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # bez wypisywania kazdego zapytania w terminalu
    def log_message(self, format: str, *args) -> None:
        pass


# tworzy menedzera w watku serwera (SQLite pozwala uzywac polaczenia tylko w watku, ktory je otworzyl)
# on_ready dostaje serwer, kiedy juz mozna otwierac okno
def run(data_dir: str, port: int = 0, on_ready: Callable[[LauncherServer], None] | None = None) -> None:
    manager = ModpackManager(data_dir)
    manager.load()  # dane z poprzedniego uruchomienia
    server = LauncherServer(WebApi(manager), port)
    try:
        if on_ready:
            on_ready(server)
        server.serve_forever()
    finally:
        server.server_close()
        manager.close()
