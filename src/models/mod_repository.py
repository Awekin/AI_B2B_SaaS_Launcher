# klasa ModRepository, katalog modow z Modrinth (UC08) i pobieranie plikow modow
# Modrinth ma darmowe API bez klucza: https://docs.modrinth.com/api/
# wszystkie bledy sieci zamieniamy na RepositoryError (UC04 scenariusz 6a: brak internetu)

from __future__ import annotations

import hashlib
import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

try:
    import certifi  # certyfikaty HTTPS w spakowanej aplikacji, na innym Macu systemowych moze nie byc
except ImportError:
    certifi = None

from .exceptions import RepositoryError
from .mod import Mod

API_URL = "https://api.modrinth.com/v2"
# Modrinth prosi, zeby kazdy program przedstawial sie swoja nazwa
USER_AGENT = "Awekin/AI_B2B_SaaS_Launcher/0.2 (github.com/Awekin/AI_B2B_SaaS_Launcher)"
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where()) if certifi else ssl.create_default_context()


class ModRepository:
    def __init__(self, api_url: str = API_URL, timeout: float = 10) -> None:
        self._api_url = api_url
        self._timeout = timeout
        # cache jak na diagramie: raz pobrany mod nie jest pobierany drugi raz
        self._cache: dict[str, Mod] = {}
        self._files: dict[str, dict] = {}  # klucz moda -> adres pliku i sha1
        self._slugs: dict[str, str] = {}  # id projektu w Modrinth -> slug (to jest nasze id moda)

    # wyszukiwanie w katalogu, tylko mody pasujace do wersji gry i loadera modpacka
    # zwraca opisy projektow; obiekt Mod powstaje dopiero w get_mod, kiedy wiadomo, ktora wersja pasuje
    def search(self, query: str, game_version: str, loader: str, limit: int = 20) -> list[dict]:
        facets = [["project_type:mod"], [f"versions:{game_version}"], [f"categories:{loader}"]]
        data = self._get("/search", {
            "query": query.strip(),
            "facets": json.dumps(facets),
            "limit": str(limit),
            "index": "relevance" if query.strip() else "downloads",
        })
        results = []
        for hit in data.get("hits", []):
            self._slugs[hit["project_id"]] = hit["slug"]
            results.append({
                "id": hit["slug"],
                "name": hit.get("title") or hit["slug"],
                "description": hit.get("description", ""),
                "downloads": hit.get("downloads", 0),
                "icon_url": hit.get("icon_url") or "",
            })
        return results

    # najnowsza wersja moda dla danej wersji gry i loadera, jako obiekt Mod
    def get_mod(self, mod_id: str, game_version: str, loader: str) -> Mod:
        key = _key(mod_id, game_version, loader)
        if key in self._cache:
            return self._cache[key]
        project = self._get(f"/project/{urllib.parse.quote(mod_id)}")
        versions = self._versions(project["slug"], game_version, loader)
        if not versions:
            raise RepositoryError(
                f"Mod „{project.get('title', mod_id)}” nie ma wersji dla {loader} {game_version}."
            )
        version = versions[0]  # Modrinth zwraca najnowsza wersje jako pierwsza
        return self._make_mod(project, version, game_version, loader)

    # pobiera plik moda do folderu, zwraca sciezke pliku
    def download(self, mod: Mod, target_dir: str) -> str:
        if not mod.file_name:
            raise RepositoryError(f"Mod „{mod.name}” nie ma pliku do pobrania (dodany ręcznie).")
        info = self._files.get(_key(mod.id, mod.game_version, mod.loader, mod.version))
        if info is None:
            info = self._find_file(mod)
        os.makedirs(target_dir, exist_ok=True)
        path = os.path.join(target_dir, mod.file_name)
        temp_path = path + ".part"
        try:
            request = urllib.request.Request(info["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=self._timeout * 3, context=SSL_CONTEXT) as response, \
                    open(temp_path, "wb") as file:
                sha1 = hashlib.sha1()
                while chunk := response.read(65536):
                    sha1.update(chunk)
                    file.write(chunk)
        except (urllib.error.URLError, OSError) as error:
            _remove(temp_path)
            raise RepositoryError(f"Nie udało się pobrać pliku moda „{mod.name}”.") from error
        # sprawdzamy sume kontrolna, zeby uszkodzony plik nie trafil do gry
        if info.get("sha1") and sha1.hexdigest() != info["sha1"]:
            _remove(temp_path)
            raise RepositoryError(f"Plik moda „{mod.name}” jest uszkodzony (zła suma kontrolna).")
        os.replace(temp_path, path)
        return path

    # ---------- pomocnicze ----------

    # wersje projektu pasujace do wersji gry i loadera
    def _versions(self, slug: str, game_version: str, loader: str) -> list[dict]:
        return self._get(f"/project/{urllib.parse.quote(slug)}/version", {
            "game_versions": json.dumps([game_version]),
            "loaders": json.dumps([loader]),
        })

    # tworzy Mod z danych Modrinth; zaleznosci i konflikty zapisujemy jako slugi innych modow
    def _make_mod(self, project: dict, version: dict, game_version: str, loader: str) -> Mod:
        required, incompatible = [], []
        for dependency in version.get("dependencies", []):
            project_id = dependency.get("project_id")
            if not project_id:
                continue
            if dependency.get("dependency_type") == "required":
                required.append(project_id)
            elif dependency.get("dependency_type") == "incompatible":
                incompatible.append(project_id)
        slugs = self._slugs_for(required + incompatible)
        files = version.get("files") or []
        file = next((f for f in files if f.get("primary")), files[0] if files else None)
        mod = Mod(
            project["slug"],
            project.get("title") or project["slug"],
            version["version_number"],
            game_version,
            loader,
            dependencies=[slugs[p] for p in required if p in slugs],
            incompatible_with=[slugs[p] for p in incompatible if p in slugs],
            file_name=file["filename"] if file else "",
        )
        if file:
            self._files[_key(mod.id, game_version, loader, mod.version)] = {
                "url": file["url"],
                "sha1": file.get("hashes", {}).get("sha1", ""),
            }
        self._cache[_key(mod.id, game_version, loader)] = mod
        return mod

    # zamienia id projektow Modrinth na slugi jednym zapytaniem
    def _slugs_for(self, project_ids: list[str]) -> dict[str, str]:
        unknown = [p for p in project_ids if p not in self._slugs]
        if unknown:
            for project in self._get("/projects", {"ids": json.dumps(unknown)}):
                self._slugs[project["id"]] = project["slug"]
        return {p: self._slugs[p] for p in project_ids if p in self._slugs}

    # adres pliku dla moda zapisanego wczesniej (np. po restarcie programu albo z importu)
    def _find_file(self, mod: Mod) -> dict:
        for version in self._versions(mod.id, mod.game_version, mod.loader):
            for file in version.get("files") or []:
                if file.get("filename") == mod.file_name:
                    return {"url": file["url"], "sha1": file.get("hashes", {}).get("sha1", "")}
        raise RepositoryError(f"W Modrinth nie ma już pliku {mod.file_name} dla moda „{mod.name}”.")

    # zapytanie GET do API, wynik jako JSON
    def _get(self, path: str, params: dict | None = None):
        url = self._api_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self._timeout, context=SSL_CONTEXT) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise RepositoryError("Nie ma takiego moda w Modrinth.") from error
            raise RepositoryError(f"Modrinth odpowiedział błędem {error.code}. Spróbuj za chwilę.") from error
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            raise RepositoryError("Brak połączenia z Modrinth. Sprawdź internet i spróbuj ponownie.") from error


def _key(*parts: str) -> str:
    return "|".join(parts)


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass
