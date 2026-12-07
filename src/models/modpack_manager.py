# klasa ModpackManager, trzyma wszystkie modpacki uzytkownika

from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime

from .database import Database
from .exceptions import DuplicateError, LauncherError, NotFoundError
from .mod import Mod
from .mod_repository import ModRepository
from .mod_resolver import ModResolver
from .modpack import Modpack
from .modpack_file import modpack_from_dict, read_modpack_file, write_modpack_file
from .validation import MAX_NAME_LENGTH


class ModpackManager:
    def __init__(self, data_dir: str, resolver: ModResolver | None = None) -> None:
        # kompozycja z Modpack, menedzer sam tworzy modpacki i bez niego one nie istnieja
        self._modpacks: list[Modpack] = []
        self._data_dir = data_dir  # folder na dane, tu lezy plik bazy
        os.makedirs(data_dir, exist_ok=True)  # tworzy folder jak go nie ma
        # kompozycja z Database, menedzer sam otwiera baze (LAB 6)
        self._database = Database(os.path.join(data_dir, "database.db"))
        # asocjacja z ModResolver: zaleznosci i pobieranie plikow przy dodawaniu modow (UC07)
        self._resolver = resolver or ModResolver(ModRepository())

    @property
    def modpacks(self) -> list[Modpack]:
        return list(self._modpacks)  # zwracamy kopie zeby nikt nie zmienil listy z zewnatrz

    @property
    def database_path(self) -> str:
        return self._database.path

    @property
    def resolver(self) -> ModResolver:
        return self._resolver

    # tworzy nowy pusty modpack (UC01) i od razu zapisuje go w bazie
    def create_modpack(self, name: str, game_version: str, loader: str) -> Modpack:
        # konstruktor Modpack sprawdza nazwe, wersje i loader (scenariusz 3b)
        modpack = Modpack(str(uuid.uuid4()), name, game_version, loader)  # uuid daje unikalne id
        # nazwa musi byc unikalna, wielkosc liter nie ma znaczenia (scenariusz 3a)
        if self._find_by_name(modpack.name) is not None:
            raise DuplicateError(f"Modpack o nazwie '{modpack.name}' już istnieje. Podaj inną nazwę.")
        self._database.save_modpack(modpack)  # najpierw baza, jak sie nie uda to lista sie nie zmieni
        self._modpacks.append(modpack)
        return modpack

    # usuwa modpack po id (UC02), z listy, z bazy i razem z pobranymi plikami modow
    def delete_modpack(self, modpack_id: str) -> None:
        if not any(m.id == modpack_id for m in self._modpacks):
            raise NotFoundError(f"Nie ma modpacka o id '{modpack_id}'.")
        self._database.delete_modpack(modpack_id)
        self._modpacks = [m for m in self._modpacks if m.id != modpack_id]
        shutil.rmtree(self.instance_dir(modpack_id), ignore_errors=True)

    # zapisuje wszystkie modpacki, wolamy po zmianach w modach (dodanie, wlaczenie, wylaczenie)
    # przy okazji pliki modow na dysku dostaja ten sam stan co w bazie
    def save(self) -> None:
        for modpack in self._modpacks:
            self._database.save_modpack(modpack)
            self._sync_files(modpack)

    # wczytuje modpacki z bazy, wolamy przy starcie programu
    def load(self) -> None:
        self._modpacks = self._database.load_modpacks()

    # zamyka baze przy wyjsciu z programu
    def close(self) -> None:
        self._database.close()

    # ---------- dodawanie modow z zaleznosciami (UC04 + UC07) ----------

    # dodaje mod razem z brakujacymi zaleznosciami i pobiera ich pliki
    # jesli cokolwiek sie nie uda, modpack zostaje bez zmian (UC04 scenariusze 5a i 6a)
    def install_mod(self, modpack: Modpack, mod: Mod) -> list[Mod]:
        dependencies = self._resolver.resolve_dependencies(mod, modpack)
        added: list[Mod] = []
        downloaded: list[str] = []
        try:
            for item in dependencies + [mod]:
                modpack.add_mod(item)  # te same 3 sprawdzenia co zawsze (LAB 5)
                added.append(item)
            for item in added:
                if item.file_name:
                    downloaded.append(self._resolver.repository.download(item, self.mods_dir(modpack.id)))
        except LauncherError:
            for item in reversed(added):
                modpack.remove_mod(item.id)
            for path in downloaded:
                _remove(path)
            raise
        self.save()
        return added

    # doinstalowuje zaleznosci, ktorych w modpacku w ogole nie ma (UC07 dla calego modpacka)
    def install_missing_dependencies(self, modpack: Modpack) -> list[Mod]:
        added: list[Mod] = []
        for _, dependency_id in self._resolver.missing_dependencies(modpack):
            if any(m.id == dependency_id for m in modpack.mods):
                continue  # jest, tylko wylaczony: tu nic nie pobieramy
            dependency = self._resolver.repository.get_mod(dependency_id, modpack.game_version, modpack.loader)
            added += self.install_mod(modpack, dependency)
        return added

    # ---------- pliki modow na dysku ----------

    # folder modpacka, taki sam uklad jak w Minecrafcie: instances/<id>/mods
    def instance_dir(self, modpack_id: str) -> str:
        return os.path.join(self._data_dir, "instances", modpack_id)

    def mods_dir(self, modpack_id: str) -> str:
        return os.path.join(self.instance_dir(modpack_id), "mods")

    # mody, ktore maja plik w repozytorium, ale nie ma go jeszcze na dysku
    def missing_files(self, modpack: Modpack) -> list[Mod]:
        folder = self.mods_dir(modpack.id)
        return [
            mod for mod in modpack.mods
            if mod.file_name
            and not os.path.exists(os.path.join(folder, mod.file_name))
            and not os.path.exists(os.path.join(folder, mod.file_name + ".disabled"))
        ]

    # pobiera brakujace pliki (np. po imporcie albo przywroceniu kopii)
    def download_missing_files(self, modpack: Modpack) -> list[Mod]:
        downloaded = []
        try:
            for mod in self.missing_files(modpack):
                self._resolver.repository.download(mod, self.mods_dir(modpack.id))
                downloaded.append(mod)
        finally:
            self._sync_files(modpack)
        return downloaded

    # wylaczony mod dostaje koncowke .disabled (tak robia launchery), usuniete mody znikaja z folderu
    def _sync_files(self, modpack: Modpack) -> None:
        folder = self.mods_dir(modpack.id)
        if not os.path.isdir(folder):
            return
        expected = set()
        for mod in modpack.mods:
            if not mod.file_name:
                continue
            enabled_path = os.path.join(folder, mod.file_name)
            disabled_path = enabled_path + ".disabled"
            if modpack.is_enabled(mod.id) and os.path.exists(disabled_path):
                os.replace(disabled_path, enabled_path)
            elif not modpack.is_enabled(mod.id) and os.path.exists(enabled_path):
                os.replace(enabled_path, disabled_path)
            expected.update((mod.file_name, mod.file_name + ".disabled"))
        for name in os.listdir(folder):
            if name.endswith((".jar", ".jar.disabled")) and name not in expected:
                _remove(os.path.join(folder, name))

    # ---------- import i eksport (UC09, UC10) ----------

    # zapisuje modpack do pliku JSON
    def export_modpack(self, modpack: Modpack, path: str) -> None:
        write_modpack_file(modpack, path)

    # wczytuje modpack z pliku jako nowy modpack
    # gdy nazwa jest zajeta: on_duplicate = "error" (blad), "copy" (zapisz jako kopie), "overwrite" (nadpisz)
    def import_modpack(self, path: str, on_duplicate: str = "error") -> Modpack:
        data = read_modpack_file(path)  # zly plik -> ValidationError, nic nie zostaje dodane
        modpack = modpack_from_dict(data, modpack_id=str(uuid.uuid4()), keep_date=False)
        existing = self._find_by_name(modpack.name)
        if existing is not None:
            if on_duplicate == "copy":
                modpack = modpack_from_dict(data, str(uuid.uuid4()), self._copy_name(modpack.name), keep_date=False)
            elif on_duplicate == "overwrite":
                self.delete_modpack(existing.id)
            else:
                raise DuplicateError(f"Modpack o nazwie '{modpack.name}' już istnieje.")
        self._database.save_modpack(modpack)
        self._modpacks.append(modpack)
        return modpack

    # ---------- kopie zapasowe (UC11, UC12) ----------

    def backups_dir(self, modpack_id: str) -> str:
        return os.path.join(self._data_dir, "backups", modpack_id)

    # zapisuje aktualny stan modpacka do pliku, zwraca sciezke kopii
    def create_backup(self, modpack: Modpack) -> str:
        folder = self.backups_dir(modpack.id)
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(folder, f"{stamp}.json")
        number = 2
        while os.path.exists(path):
            path = os.path.join(folder, f"{stamp}_{number}.json")
            number += 1
        write_modpack_file(modpack, path)
        return path

    # kopie jednego modpacka, od najnowszej: (sciezka, data, liczba modow)
    def list_backups(self, modpack: Modpack) -> list[tuple[str, datetime, int]]:
        folder = self.backups_dir(modpack.id)
        if not os.path.isdir(folder):
            return []
        backups = []
        for name in os.listdir(folder):
            if not name.endswith(".json"):
                continue
            path = os.path.join(folder, name)
            try:
                data = read_modpack_file(path)
            except LauncherError:
                continue  # uszkodzona kopia nie psuje listy
            saved = datetime.fromtimestamp(os.path.getmtime(path))
            backups.append((path, saved, len(data.get("mods") or [])))
        return sorted(backups, key=lambda item: item[1], reverse=True)

    # przywraca modpack z kopii: ten sam id, nazwa i mody co w chwili tworzenia kopii
    def restore_backup(self, backup_path: str) -> Modpack:
        data = read_modpack_file(backup_path)
        restored = modpack_from_dict(data)
        other = self._find_by_name(restored.name)
        if other is not None and other.id != restored.id:
            raise DuplicateError(f"Modpack o nazwie '{restored.name}' już istnieje. Usuń go albo zmień nazwę.")
        self._database.save_modpack(restored)
        for index, modpack in enumerate(self._modpacks):
            if modpack.id == restored.id:
                self._modpacks[index] = restored  # podmieniamy obiekt na ten z kopii
                break
        else:
            self._modpacks.append(restored)  # modpack byl usuniety, wraca
        self._sync_files(restored)
        return restored

    # ---------- pomocnicze ----------

    def _find_by_name(self, name: str) -> Modpack | None:
        for modpack in self._modpacks:
            if modpack.name.lower() == name.strip().lower():
                return modpack
        return None

    # wolna nazwa dla kopii: "Nazwa (kopia)", "Nazwa (kopia 2)"...
    def _copy_name(self, name: str) -> str:
        number = 1
        while True:
            suffix = " (kopia)" if number == 1 else f" (kopia {number})"
            candidate = name[: MAX_NAME_LENGTH - len(suffix)].rstrip() + suffix
            if self._find_by_name(candidate) is None:
                return candidate
            number += 1


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass
