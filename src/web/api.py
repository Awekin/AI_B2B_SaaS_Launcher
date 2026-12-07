# klasa WebApi, to przez nia interfejs w przegladarce rozmawia z logika
# tak samo jak MainWindow z LAB 7: tylko bierze dane od uzytkownika i woła ModpackManager
# sama nic nie sprawdza i nie pisze SQL, bledy (LauncherError) rzuca logika

from __future__ import annotations

import os
import re
import subprocess
import sys
from datetime import datetime

from models import LauncherError, Mod, Modpack, ModpackManager, NotFoundError, RepositoryError, ValidationError

from . import catalog

LOADERS = ["fabric", "forge", "neoforge", "quilt"]
# wersje do podpowiedzi w formularzu, wpisac mozna dowolna poprawna
GAME_VERSIONS = ["1.21.1", "1.20.4", "1.20.1", "1.19.2", "1.18.2", "1.16.5", "1.12.2"]
MAX_IMPORT_SIZE = 5 * 1024 * 1024  # plik modpacka to lista modow, wiecej nie potrzeba


class WebApi:
    # metody, ktore wolno wywolac z przegladarki, inne sa niedostepne
    PUBLIC = (
        "state",
        "create_modpack",
        "delete_modpack",
        "catalog",
        "add_catalog_mod",
        "add_custom_mod",
        "remove_mod",
        "toggle_mod",
        "load_samples",
        "install_dependencies",
        "download_files",
        "export_modpack",
        "choose_import_file",
        "upload_import",
        "import_modpack",
        "create_backup",
        "restore_backup",
        "open_folder",
        "reveal",
    )

    def __init__(self, manager: ModpackManager) -> None:
        self._manager = manager
        # okna wyboru pliku; ustawia je app.py, gdy aplikacja dziala w oknie (pywebview)
        # w przegladarce ich nie ma: eksport idzie do Pobranych, import przez wyslanie pliku
        self.dialogs = None
        self._import_paths: set[str] = set()  # pliki wybrane przez uzytkownika do importu
        self._exported: set[str] = set()  # pliki, ktore wolno pokazac w Finderze

    # caly stan aplikacji dla interfejsu: modpacki z modami, sprawdzenia, kopie i ustawienia formularzy
    def state(self) -> dict:
        return {
            "modpacks": [self._modpack_to_dict(pack) for pack in self._manager.modpacks],
            "loaders": LOADERS,
            "game_versions": GAME_VERSIONS,
            "database_path": self._manager.database_path,
            "native_dialogs": self.dialogs is not None,
        }

    # ---------- modpacki ----------

    # UC01, dane sprawdza konstruktor Modpack i menedzer, potem INSERT do bazy
    def create_modpack(self, name: str, game_version: str, loader: str) -> dict:
        pack = self._manager.create_modpack(name, game_version, loader)
        return self._done(f"Utworzono modpack „{pack.name}”.", selected=pack.id)

    # UC02, mody usuna sie z bazy razem z modpackiem (ON DELETE CASCADE), pliki modow tez
    def delete_modpack(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        self._manager.delete_modpack(modpack_id)
        return self._done(f"Usunięto modpack „{pack.name}”.")

    # ---------- katalog i dodawanie modow ----------

    # UC08: katalog Modrinth dla wersji gry i loadera modpacka; bez internetu katalog przykladowy
    def catalog(self, modpack_id: str, query: str = "") -> dict:
        pack = self._find_modpack(modpack_id)
        installed = {mod.id for mod in pack.mods}
        try:
            hits = self._manager.resolver.repository.search(str(query), pack.game_version, pack.loader)
        except RepositoryError as error:
            return {"source": "offline", "notice": str(error), "items": self._sample_catalog(pack, installed)}
        items = [
            {
                "key": f"modrinth:{hit['id']}",
                "id": hit["id"],
                "name": hit["name"],
                "description": hit["description"],
                "downloads": hit["downloads"],
                "icon_url": hit["icon_url"],
                "loader": pack.loader,
                "game_version": pack.game_version,
                "compatible": True,
                "installed": hit["id"] in installed,
            }
            for hit in hits
        ]
        return {"source": "modrinth", "items": items}

    # UC04 + UC03 + UC07: mod z katalogu razem z zaleznosciami, pliki laduja w folderze modpacka
    def add_catalog_mod(self, modpack_id: str, key: str) -> dict:
        pack = self._find_modpack(modpack_id)
        if key.startswith("modrinth:"):
            mod = self._manager.resolver.repository.get_mod(key[len("modrinth:"):], pack.game_version, pack.loader)
        else:
            entry = catalog.find_entry(key)
            if entry is None:
                raise NotFoundError(f"W katalogu nie ma moda „{key}”.")
            mod = catalog.make_mod(entry)
        added = self._manager.install_mod(pack, mod)
        return self._done(_added_message(mod, added, pack), selected=pack.id)

    # UC04 z wlasnymi danymi, zle dane odrzuci konstruktor Mod (ValidationError)
    def add_custom_mod(
        self,
        modpack_id: str,
        mod_id: str,
        name: str,
        version: str,
        game_version: str,
        loader: str,
        incompatible_with: str = "",
    ) -> dict:
        pack = self._find_modpack(modpack_id)
        conflicts = [item.strip() for item in str(incompatible_with or "").split(",") if item.strip()]
        mod = Mod(mod_id, name, version, game_version, loader, incompatible_with=conflicts)
        self._manager.install_mod(pack, mod)
        return self._done(f"Dodano {mod.name} do „{pack.name}”.", selected=pack.id)

    # UC05, plik moda znika z folderu modpacka
    def remove_mod(self, modpack_id: str, mod_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        name = _mod_name(pack, mod_id)
        pack.remove_mod(mod_id)
        self._manager.save()
        return self._done(f"Usunięto {name} z „{pack.name}”.", selected=pack.id)

    # UC06, w bazie zmienia sie kolumna enabled, plik dostaje albo traci koncowke .disabled
    def toggle_mod(self, modpack_id: str, mod_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        pack.toggle_mod(mod_id)
        self._manager.save()
        state = "włączony" if pack.is_enabled(mod_id) else "wyłączony"
        return self._done(f"{_mod_name(pack, mod_id)} jest teraz {state}.", selected=pack.id)

    # UC07: doinstalowanie zaleznosci, ktorych brakuje w modpacku
    def install_dependencies(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        added = self._manager.install_missing_dependencies(pack)
        if not added:
            return self._done("Nie było czego pobierać.", selected=pack.id)
        return self._done(f"Pobrano zależności: {', '.join(m.name for m in added)}.", selected=pack.id)

    # pliki modow, ktorych nie ma jeszcze na dysku (np. po imporcie)
    def download_files(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        done = self._manager.download_missing_files(pack)
        return self._done(f"Pobrano {_files(len(done))}.", selected=pack.id)

    # te same przykladowe dane co w console_menu.py (LAB 6), zeby szybko pokazac aplikacje
    def load_samples(self) -> dict:
        pack = self._manager.create_modpack("Optymalizacja", "1.20.1", "fabric")
        for key in ("fabric-api@fabric-1.20.1", "sodium@fabric-1.20.1", "lithium@fabric-1.20.1"):
            pack.add_mod(catalog.make_mod(catalog.find_entry(key)))
        pack.toggle_mod("lithium")
        self._manager.save()  # pierwszy modpack zapisany, nawet jak drugi sie nie uda
        technika = self._manager.create_modpack("Technika", "1.20.1", "forge")
        for key in ("create@forge-1.20.1", "jei@forge-1.20.1"):
            technika.add_mod(catalog.make_mod(catalog.find_entry(key)))
        self._manager.save()
        return self._done("Wczytano przykładowe modpacki.", selected=pack.id)

    # ---------- eksport i import (UC10, UC09) ----------

    # UC10: w oknie aplikacji systemowe okno zapisu, w przegladarce plik idzie do Pobranych
    def export_modpack(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        file_name = _safe_file_name(pack.name) + ".json"
        if self.dialogs is not None:
            path = self.dialogs.save_file(file_name)
            if not path:
                return {"cancelled": True}
        else:
            path = _unique_path(os.path.join(os.path.expanduser("~"), "Downloads", file_name))
        self._manager.export_modpack(pack, path)
        self._exported.add(os.path.realpath(path))
        result = self._done(f"Wyeksportowano „{pack.name}” do pliku {os.path.basename(path)}.", selected=pack.id)
        result["path"] = path
        return result

    # UC09 krok 2-3: wybor pliku; w przegladarce interfejs sam pokaze wybor pliku i go wysle
    def choose_import_file(self) -> dict:
        if self.dialogs is None:
            return {"upload": True}
        path = self.dialogs.open_file()
        if not path:
            return {"cancelled": True}
        self._import_paths.add(os.path.realpath(path))
        return {"path": path}

    # plik wyslany z przegladarki zapisujemy w folderze danych, dalej import jak z dysku
    def upload_import(self, file_name: str, content: str) -> dict:
        if len(content) > MAX_IMPORT_SIZE:
            raise ValidationError("Plik jest za duży jak na plik modpacka.")
        folder = os.path.join(os.path.dirname(self._manager.database_path), "imports")
        os.makedirs(folder, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(folder, f"{stamp}_{_safe_file_name(os.path.splitext(file_name)[0])}.json")
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)
        self._import_paths.add(os.path.realpath(path))
        return {"path": path}

    # UC09: import, przy zajetej nazwie interfejs pyta: nadpisac czy zapisac jako kopie (scenariusz 5a)
    def import_modpack(self, path: str, on_duplicate: str = "error") -> dict:
        if os.path.realpath(path) not in self._import_paths:
            raise NotFoundError("Najpierw wybierz plik do importu.")
        pack = self._manager.import_modpack(path, on_duplicate if on_duplicate in ("copy", "overwrite") else "error")
        message = f"Zaimportowano „{pack.name}” ({_mods(len(pack.mods))})."
        return self._done(message + self._fetch_files(pack), selected=pack.id)

    # ---------- kopie zapasowe (UC11, UC12) ----------

    def create_backup(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        self._manager.create_backup(pack)
        return self._done(f"Utworzono kopię zapasową „{pack.name}”.", selected=pack.id)

    # kopie wybieramy po nazwie pliku, tylko z folderu kopii tego modpacka
    def restore_backup(self, modpack_id: str, backup: str) -> dict:
        pack = self._find_modpack(modpack_id)
        path = os.path.join(self._manager.backups_dir(pack.id), os.path.basename(backup))
        if not os.path.isfile(path):
            raise NotFoundError("Nie ma takiej kopii zapasowej.")
        restored = self._manager.restore_backup(path)
        message = f"Przywrócono „{restored.name}” z kopii ({_mods(len(restored.mods))})."
        return self._done(message + self._fetch_files(restored), selected=restored.id)

    # ---------- Finder ----------

    # otwiera folder modpacka (instances/<id>), tam sa pobrane pliki modow
    def open_folder(self, modpack_id: str) -> dict:
        pack = self._find_modpack(modpack_id)
        folder = self._manager.mods_dir(pack.id)
        os.makedirs(folder, exist_ok=True)
        _open_in_system(folder)
        return {}

    # pokazuje w Finderze wyeksportowany plik
    def reveal(self, path: str) -> dict:
        if os.path.realpath(path) not in self._exported:
            raise NotFoundError("Nie ma takiego pliku.")
        _open_in_system(path, reveal=True)
        return {}

    # ---------- pomocnicze ----------

    # po imporcie i przywroceniu probujemy pobrac pliki; bez internetu modpack i tak jest zapisany
    def _fetch_files(self, pack: Modpack) -> str:
        if not self._manager.missing_files(pack):
            return ""
        try:
            done = self._manager.download_missing_files(pack)
            return f" Pobrano {_files(len(done))}."
        except RepositoryError:
            return " Plików modów nie udało się pobrać, spróbuj później przyciskiem „Pobierz pliki”."

    def _sample_catalog(self, pack: Modpack, installed: set[str]) -> list[dict]:
        items = []
        for entry in catalog.SAMPLE_MODS:
            mod = catalog.make_mod(entry)
            items.append({
                "key": catalog.entry_key(entry),
                "id": mod.id,
                "name": mod.name,
                "version": mod.version,
                "game_version": mod.game_version,
                "loader": mod.loader,
                "description": entry.get("description", ""),
                "compatible": mod.is_compatible(pack.game_version, pack.loader),
                "installed": mod.id in installed,
            })
        return items

    # szuka modpacka po id, jak nie ma to blad z logiki (NotFoundError)
    def _find_modpack(self, modpack_id: str) -> Modpack:
        for pack in self._manager.modpacks:
            if pack.id == modpack_id:
                return pack
        raise NotFoundError("Ten modpack już nie istnieje. Odśwież listę.")

    # odpowiedz po udanej zmianie: komunikat + nowy stan, interfejs od razu sie odswieza
    def _done(self, message: str, selected: str | None = None) -> dict:
        return {"message": message, "selected": selected, "state": self.state()}

    # Modpack -> slownik dla JSON, razem z gotowoscia do gry i lista kopii
    def _modpack_to_dict(self, pack: Modpack) -> dict:
        resolver = self._manager.resolver
        present = {mod.id: mod for mod in pack.mods}
        missing = [
            {"mod_id": mod.id, "mod": mod.name, "dependency": dep, "disabled": dep in present,
             "dependency_name": present[dep].name if dep in present else dep}
            for mod, dep in resolver.missing_dependencies(pack)
        ]
        missing_files = {mod.id for mod in self._manager.missing_files(pack)}
        return {
            "id": pack.id,
            "name": pack.name,
            "game_version": pack.game_version,
            "loader": pack.loader,
            "created_at": pack.created_at.isoformat(),
            "active_count": len(pack.get_active_mods()),
            "mods": [
                {
                    "id": mod.id,
                    "name": mod.name,
                    "version": mod.version,
                    "game_version": mod.game_version,
                    "loader": mod.loader,
                    "dependencies": mod.dependencies,
                    "missing_dependencies": [m["dependency"] for m in missing if m["mod_id"] == mod.id],
                    "incompatible_with": mod.incompatible_with,
                    "file_name": mod.file_name,
                    "file_missing": mod.id in missing_files,
                    "enabled": pack.is_enabled(mod.id),
                }
                for mod in pack.mods
            ],
            "check": {
                "conflicts": [[a.name, b.name] for a, b in resolver.find_conflicts(pack)],
                "missing_dependencies": missing,
                "files_total": sum(1 for mod in pack.mods if mod.file_name),
                "files_missing": len(missing_files),
                "without_file": sum(1 for mod in pack.mods if not mod.file_name),
                "valid": resolver.is_valid(pack),
            },
            "backups": [
                {"file": os.path.basename(path), "saved_at": saved.isoformat(timespec="seconds"), "mods": count}
                for path, saved, count in self._manager.list_backups(pack)
            ],
        }


# nazwa moda do komunikatu, jak go nie ma to samo id
def _mod_name(pack: Modpack, mod_id: str) -> str:
    for mod in pack.mods:
        if mod.id == mod_id:
            return mod.name
    return mod_id


def _added_message(mod: Mod, added: list[Mod], pack: Modpack) -> str:
    extra = [m.name for m in added if m.id != mod.id]
    if extra:
        return f"Dodano {mod.name} do „{pack.name}” razem z zależnościami: {', '.join(extra)}."
    return f"Dodano {mod.name} do „{pack.name}”."


# polska odmiana: 1 mod, 2 mody, 5 modow
def _plural(n: int, one: str, few: str, many: str) -> str:
    if n == 1:
        return one
    return few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def _mods(n: int) -> str:
    return f"{n} {_plural(n, 'mod', 'mody', 'modów')}"


def _files(n: int) -> str:
    return f"{n} {_plural(n, 'plik', 'pliki', 'plików')}"


# nazwa pliku bez znakow, ktorych nie lubi system plikow
def _safe_file_name(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")
    return cleaned or "modpack"


def _unique_path(path: str) -> str:
    base, ext = os.path.splitext(path)
    number = 2
    while os.path.exists(path):
        path = f"{base} ({number}){ext}"
        number += 1
    return path


# Finder na Macu, na innych systemach domyslny menedzer plikow
def _open_in_system(path: str, reveal: bool = False) -> None:
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path] if reveal else ["open", path])
    elif sys.platform.startswith("win"):
        os.startfile(os.path.dirname(path) if reveal else path)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path) if reveal else path])


__all__ = ["WebApi", "LauncherError"]
