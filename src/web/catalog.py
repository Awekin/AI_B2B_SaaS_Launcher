# przykladowy katalog modow (offline), z niego interfejs dodaje mody do modpacka (UC04)
# prawdziwy katalog bedzie z Modrinth (UC08), na razie dane sa wpisane recznie
# te same mody co w przykladowych danych z console_menu.py plus kilka dla innych loaderow

from __future__ import annotations

from models import Mod

# kazdy wpis ma pola konstruktora Mod i krotki opis dla uzytkownika
SAMPLE_MODS: list[dict] = [
    # fabric 1.20.1
    {"id": "fabric-api", "name": "Fabric API", "version": "0.92.2", "game_version": "1.20.1", "loader": "fabric",
     "description": "Biblioteka, której potrzebuje większość modów pod Fabric."},
    {"id": "sodium", "name": "Sodium", "version": "0.5.13", "game_version": "1.20.1", "loader": "fabric",
     "description": "Nowy silnik renderowania, wyraźnie więcej FPS."},
    {"id": "lithium", "name": "Lithium", "version": "0.11.2", "game_version": "1.20.1", "loader": "fabric",
     "description": "Szybsza logika świata: mniej lagów na serwerze i w grze."},
    {"id": "iris", "name": "Iris Shaders", "version": "1.7.2", "game_version": "1.20.1", "loader": "fabric",
     "description": "Obsługa shaderów, działa razem z Sodium.", "dependencies": ["sodium"]},
    {"id": "modmenu", "name": "Mod Menu", "version": "7.2.2", "game_version": "1.20.1", "loader": "fabric",
     "description": "Lista zainstalowanych modów w menu gry."},
    {"id": "optifabric", "name": "OptiFabric", "version": "1.14.3", "game_version": "1.20.1", "loader": "fabric",
     "description": "Uruchamia OptiFine pod Fabric. Nie działa razem z Sodium.",
     "incompatible_with": ["sodium"]},
    # forge 1.20.1
    {"id": "create", "name": "Create", "version": "0.5.1", "game_version": "1.20.1", "loader": "forge",
     "description": "Maszyny, przekładnie i automatyzacja z obracających się bloków."},
    {"id": "jei", "name": "Just Enough Items", "version": "15.2.0", "game_version": "1.20.1", "loader": "forge",
     "description": "Podgląd przepisów na każdy przedmiot."},
    {"id": "jade", "name": "Jade", "version": "11.6.3", "game_version": "1.20.1", "loader": "forge",
     "description": "Podpowiedź z nazwą bloku, na który patrzysz."},
    # neoforge 1.21.1
    {"id": "jei", "name": "Just Enough Items", "version": "19.21.0", "game_version": "1.21.1", "loader": "neoforge",
     "description": "Podgląd przepisów na każdy przedmiot."},
    {"id": "sodium", "name": "Sodium", "version": "0.6.0", "game_version": "1.21.1", "loader": "neoforge",
     "description": "Nowy silnik renderowania, wyraźnie więcej FPS."},
    # quilt 1.20.1
    {"id": "qsl", "name": "Quilted Fabric API", "version": "7.4.0", "game_version": "1.20.1", "loader": "quilt",
     "description": "Biblioteka modów pod Quilt, zgodna z Fabric API."},
]


# klucz wpisu w katalogu: ten sam mod moze byc w kilku wersjach dla roznych loaderow
def entry_key(entry: dict) -> str:
    return f"{entry['id']}@{entry['loader']}-{entry['game_version']}"


# tworzy obiekt Mod z wpisu katalogu, konstruktor Mod sam sprawdza dane (LAB 5)
def make_mod(entry: dict) -> Mod:
    return Mod(
        entry["id"],
        entry["name"],
        entry["version"],
        entry["game_version"],
        entry["loader"],
        dependencies=entry.get("dependencies"),
        incompatible_with=entry.get("incompatible_with"),
    )


# szuka wpisu po kluczu, jak nie ma to None
def find_entry(key: str) -> dict | None:
    for entry in SAMPLE_MODS:
        if entry_key(entry) == key:
            return entry
    return None
