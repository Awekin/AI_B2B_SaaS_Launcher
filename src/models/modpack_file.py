# plik modpacka (JSON): ten sam format dla eksportu, importu i kopii zapasowych (UC09-UC12)
# odczyt tworzy obiekty przez zwykle konstruktory i add_mod, wiec walidacja z LAB 5 dziala tez dla plikow

from __future__ import annotations

import json
import os
from datetime import datetime

from .exceptions import LauncherError, ValidationError
from .mod import Mod
from .modpack import Modpack

FORMAT = "ai-b2b-saas-launcher/modpack"
FORMAT_VERSION = 1


# zamienia modpack na slownik gotowy do zapisu w JSON
def modpack_to_dict(modpack: Modpack) -> dict:
    return {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "modpack": {
            "id": modpack.id,
            "name": modpack.name,
            "game_version": modpack.game_version,
            "loader": modpack.loader,
            "created_at": modpack.created_at.isoformat(),
            "mods": [
                {
                    "id": mod.id,
                    "name": mod.name,
                    "version": mod.version,
                    "game_version": mod.game_version,
                    "loader": mod.loader,
                    "dependencies": mod.dependencies,
                    "incompatible_with": mod.incompatible_with,
                    "file_name": mod.file_name,
                    "enabled": modpack.is_enabled(mod.id),
                }
                for mod in modpack.mods
            ],
        },
    }


# zapisuje modpack do pliku, najpierw do pliku tymczasowego, zeby przerwany zapis nie zepsul starego pliku
def write_modpack_file(modpack: Modpack, path: str) -> None:
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(modpack_to_dict(modpack), file, ensure_ascii=False, indent=2)
    os.replace(temp_path, path)


# czyta plik i sprawdza, czy to w ogole nasz format (UC09 scenariusz 3a: zly albo uszkodzony plik)
def read_modpack_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except OSError as error:
        raise ValidationError(f"Nie można otworzyć pliku: {error.strerror or error}.") from error
    except (ValueError, UnicodeDecodeError) as error:
        raise ValidationError("Plik jest uszkodzony albo nie jest plikiem JSON.") from error
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("modpack"), dict):
        raise ValidationError("To nie jest plik modpacka z AI B2B SaaS Launcher.")
    if data.get("format_version") != FORMAT_VERSION:
        raise ValidationError(f"Nieobsługiwana wersja pliku: {data.get('format_version')}.")
    return data["modpack"]


# tworzy obiekt Modpack z danych z pliku; id i nazwe mozna podmienic (import jako kopia)
# keep_date=False: modpack dostaje dzisiejsza date (import), True: data z pliku (kopia zapasowa)
# kazdy blad danych zamieniamy na ValidationError z informacja, ze chodzi o plik
def modpack_from_dict(
    data: dict,
    modpack_id: str | None = None,
    name: str | None = None,
    keep_date: bool = True,
) -> Modpack:
    try:
        created_at = _parse_date(data.get("created_at")) if keep_date else None
        modpack = Modpack(
            modpack_id or data.get("id"),
            name or data.get("name"),
            data.get("game_version"),
            data.get("loader"),
            created_at,
        )
        mods = data.get("mods", [])
        if not isinstance(mods, list):
            raise ValidationError("Lista modów ma zły format.")
        for item in mods:
            if not isinstance(item, dict):
                raise ValidationError("Opis moda ma zły format.")
            mod = Mod(
                item.get("id"),
                item.get("name"),
                item.get("version"),
                item.get("game_version"),
                item.get("loader"),
                dependencies=_text_list(item.get("dependencies")),
                incompatible_with=_text_list(item.get("incompatible_with")),
                file_name=str(item.get("file_name") or ""),
            )
            modpack.add_mod(mod)  # te same 3 sprawdzenia co przy dodawaniu recznym
            if item.get("enabled") is False:
                modpack.toggle_mod(mod.id)
    except LauncherError as error:
        raise ValidationError(f"Plik zawiera błędne dane: {error}") from error
    return modpack


def _parse_date(value) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _text_list(value) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]
