# AI B2B SaaS Launcher — Prototype v0.1

Pierwsza wersja launchera modpacków Minecraft. Na razie aplikacja zarządza listą modpacków. Pobieranie modów i uruchamianie gry będą w kolejnych wersjach.

## Uruchomienie

1. Rozpakuj `Prototype_v0.1.zip`.
2. Kliknij dwukrotnie `AI B2B SaaS Launcher.app`.

Python ani żadne biblioteki nie są potrzebne.

Jeśli macOS pokaże, że aplikacja jest od niezidentyfikowanego dewelopera: kliknij ją prawym przyciskiem → **Otwórz** → **Otwórz**. Trzeba to zrobić tylko za pierwszym razem.

Wymagania: macOS na procesorze Apple (M1 i nowsze).

## Działające funkcje

| Funkcja | Jak użyć |
|---|---|
| Lista modpacków (dane z bazy) | widoczna od razu po uruchomieniu |
| Utwórz modpack (UC01) | wpisz nazwę i wersję gry, wybierz loader, kliknij **Utwórz modpack** |
| Usuń modpack (UC02) | zaznacz modpack w tabeli, kliknij **Usuń zaznaczony** |
| Sprawdzanie danych | pusta nazwa, powtórzona nazwa albo zła wersja (np. `abc`) dają komunikat o błędzie |

Dane zostają po zamknięciu aplikacji. Zapisują się w pliku:
`~/Library/Application Support/AI B2B SaaS Launcher/database.db`

## Autorzy

Andrii Semeniuk, Dmytro Burkovskyi — Technologie obiektowe, Politechnika Krakowska.
