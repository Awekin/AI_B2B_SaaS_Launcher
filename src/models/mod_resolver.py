# klasa ModResolver, zaleznosci (UC07) i kompatybilnosc calego modpacka (UC03)
# o pojedynczym modzie decyduje sam mod (is_compatible, conflicts_with), resolver patrzy na caly modpack

from __future__ import annotations

from .mod import Mod
from .mod_repository import ModRepository
from .modpack import Modpack

MAX_DEPENDENCIES = 30  # zabezpieczenie przed zapetlonymi zaleznosciami w repozytorium


class ModResolver:
    def __init__(self, repository: ModRepository) -> None:
        self._repository = repository  # asocjacja z ModRepository, jak na diagramie

    @property
    def repository(self) -> ModRepository:
        return self._repository

    # mody, ktore trzeba doinstalowac razem z modem (UC07), w kolejnosci instalacji:
    # najpierw zaleznosci zaleznosci, na koncu bezposrednie zaleznosci moda
    def resolve_dependencies(self, mod: Mod, modpack: Modpack) -> list[Mod]:
        present = {m.id for m in modpack.mods}
        found: dict[str, Mod] = {}
        order: list[Mod] = []

        def visit(current: Mod) -> None:
            for dependency_id in current.dependencies:
                if dependency_id in present or dependency_id in found or dependency_id == mod.id:
                    continue
                if len(found) >= MAX_DEPENDENCIES:
                    return
                dependency = self._repository.get_mod(dependency_id, modpack.game_version, modpack.loader)
                found[dependency_id] = dependency
                visit(dependency)
                order.append(dependency)

        visit(mod)
        return order

    # wszystkie pary modow, ktore ze soba koliduja (UC03)
    def find_conflicts(self, modpack: Modpack) -> list[tuple[Mod, Mod]]:
        mods = modpack.mods
        return [
            (first, second)
            for index, first in enumerate(mods)
            for second in mods[index + 1:]
            if first.conflicts_with(second)
        ]

    # wlaczone mody, ktorym brakuje wlaczonej zaleznosci: lista par (mod, id brakujacego moda)
    def missing_dependencies(self, modpack: Modpack) -> list[tuple[Mod, str]]:
        active = {m.id for m in modpack.get_active_mods()}
        return [
            (mod, dependency_id)
            for mod in modpack.get_active_mods()
            for dependency_id in mod.dependencies
            if dependency_id not in active
        ]

    # czy modpack moze isc do gry: brak konfliktow i wszystkie zaleznosci sa wlaczone
    def is_valid(self, modpack: Modpack) -> bool:
        return not self.find_conflicts(modpack) and not self.missing_dependencies(modpack)
