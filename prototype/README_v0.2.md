# AI B2B SaaS Launcher — Prototype v0.2

Launcher modpacków Minecraft. Aplikacja tworzy modpacki, szuka modów w Modrinth, sama dobiera zależności, pobiera pliki modów, robi kopie zapasowe oraz importuje i eksportuje modpacki. Logowanie kontem Microsoft i uruchamianie gry będą w kolejnej wersji.

## Uruchomienie

1. Rozpakuj `Prototype_v0.2.zip`.
2. Kliknij dwukrotnie `AI B2B SaaS Launcher.app`.

Python ani żadne biblioteki nie są potrzebne. Do katalogu modów potrzebny jest internet. Bez niego aplikacja działa dalej i pokazuje katalog przykładowy.

Jeśli macOS pokaże, że aplikacja jest od niezidentyfikowanego dewelopera: kliknij ją prawym przyciskiem → **Otwórz** → **Otwórz**. Trzeba to zrobić tylko za pierwszym razem.

Wymagania: macOS na procesorze Apple (M1 i nowsze).

## Działające funkcje

| Funkcja | Jak użyć |
|---|---|
| Utwórz modpack (UC01) | **Nowy modpack** → nazwa, wersja gry, loader → **Utwórz modpack** |
| Usuń modpack (UC02) | **⋯** przy modpacku → **Usuń modpack** → potwierdź |
| Sprawdź kompatybilność (UC03) | mod, który koliduje z innym albo jest dla innej wersji/loadera, nie zostanie dodany; stan widać w panelu nad listą modów |
| Dodaj mod (UC04) | **Dodaj mod** → zakładka **Z katalogu** albo **Własny mod** |
| Usuń mod (UC05) | ikona kosza przy modzie, drugi klik potwierdza |
| Włącz / wyłącz mod (UC06) | przełącznik przy modzie |
| Pobierz zależności (UC07) | dzieje się samo przy dodawaniu moda; brakujące później: **Pobierz brakujące** w panelu |
| Katalog modów (UC08) | **Dodaj mod** → wyszukiwarka, wyniki z Modrinth dla wersji gry i loadera modpacka |
| Importuj modpack (UC09) | **Importuj z pliku**; gdy nazwa jest zajęta, można zapisać jako kopię albo nadpisać |
| Eksportuj modpack (UC10) | **⋯** → **Eksportuj do pliku** |
| Kopia zapasowa (UC11, UC12) | **Utwórz kopię** w sekcji „Kopie zapasowe”, przy kopii **Przywróć** |
| Pliki modów | **⋯** → **Otwórz folder z modami**; wyłączony mod ma końcówkę `.disabled` |

Dane zostają po zamknięciu aplikacji. Leżą w folderze:
`~/Library/Application Support/AI B2B SaaS Launcher/`
(baza `database.db`, pliki modów w `instances/`, kopie zapasowe w `backups/`).

## Autorzy

Andrii Semeniuk, Dmytro Burkovskyi — Technologie obiektowe, Politechnika Krakowska.
