# uruchamia aplikacje z interfejsem webowym (HTML/CSS/JS), logika i baza te same co w main.py
#   python3 src/app.py             okno aplikacji (pywebview), a bez pywebview zwykla przegladarka
#   python3 src/app.py --browser   zawsze w przegladarce
# okno Tkinter z LAB 7 dalej startuje przez main.py

from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser

from web import server

APP_NAME = "AI B2B SaaS Launcher"


# ten sam folder na baze co w main.py (LAB 8)
def default_data_dir() -> str:
    if getattr(sys, "frozen", False):
        # aplikacja spakowana przez PyInstaller, dane w folderze uzytkownika
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support", APP_NAME)
    # uruchomienie z kodu, folder data obok folderu src
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


# systemowe okna "Zapisz" i "Otwórz" dla eksportu i importu (UC10, UC09)
class WindowDialogs:
    FILE_TYPES = ("Modpack (*.json)",)

    def __init__(self, webview, window) -> None:
        self._webview = webview
        self._window = window

    # zwraca wybrana sciezke albo None, gdy uzytkownik anulowal
    def save_file(self, suggested_name: str) -> str | None:
        result = self._window.create_file_dialog(
            self._webview.FileDialog.SAVE, save_filename=suggested_name, file_types=self.FILE_TYPES
        )
        return _first(result)

    def open_file(self) -> str | None:
        result = self._window.create_file_dialog(self._webview.FileDialog.OPEN, file_types=self.FILE_TYPES)
        return _first(result)


def _first(result) -> str | None:
    if not result:
        return None
    return result if isinstance(result, str) else result[0]


# interfejs w zwyklej przegladarce, serwer dziala w glownym watku do Ctrl+C
def run_in_browser(data_dir: str, port: int, open_browser: bool) -> None:
    def ready(launcher_server: server.LauncherServer) -> None:
        print(f"{APP_NAME}: {launcher_server.url}")
        print(f"Baza: {launcher_server.api.state()['database_path']}")
        print("Zamknij program: Ctrl+C")
        if open_browser:
            webbrowser.open(launcher_server.url)

    try:
        server.run(data_dir, port, ready)
    except KeyboardInterrupt:
        print("\nKoniec. Dane zostały w bazie.")


# interfejs w oknie aplikacji (pywebview), serwer dziala w osobnym watku
def run_in_window(webview, data_dir: str, port: int) -> None:
    started = threading.Event()
    box: dict = {}

    def serve() -> None:
        try:
            server.run(data_dir, port, lambda s: (box.setdefault("server", s), started.set()))
        except Exception as error:  # np. nie da sie otworzyc bazy
            box["error"] = error
            started.set()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    started.wait()
    if "error" in box:
        raise box["error"]
    launcher_server = box["server"]

    window = webview.create_window(
        APP_NAME,
        launcher_server.url,
        width=1180,
        height=760,
        min_size=(880, 560),
        background_color="#24282e",
    )
    launcher_server.api.dialogs = WindowDialogs(webview, window)  # systemowe okna zapisu i otwarcia pliku
    webview.start()  # czeka az uzytkownik zamknie okno

    launcher_server.shutdown()  # serwer konczy prace i w swoim watku zamyka baze
    thread.join(timeout=5)


def main() -> None:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--browser", action="store_true", help="otwórz w przeglądarce zamiast w oknie")
    parser.add_argument("--no-open", action="store_true", help="tylko serwer, bez otwierania przeglądarki")
    parser.add_argument("--port", type=int, default=0, help="port serwera (domyślnie dowolny wolny)")
    parser.add_argument("--data-dir", default=default_data_dir(), help="folder z plikiem database.db")
    args = parser.parse_args()

    webview = None
    if not args.browser and not args.no_open:
        try:
            import webview  # pywebview, opcjonalny: pip install pywebview
        except ImportError:
            print("pywebview nie jest zainstalowany, otwieram w przeglądarce.")

    if webview is not None:
        run_in_window(webview, args.data_dir, args.port)
    else:
        run_in_browser(args.data_dir, args.port, open_browser=not args.no_open)


if __name__ == "__main__":
    main()
