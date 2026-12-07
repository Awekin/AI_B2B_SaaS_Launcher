# AI B2B SaaS Launcher — общие сведения

## Запуск проекта

Из корня репозитория (папка, где лежат `src/` и `notatki/`):

```bash
python3 src/main.py
```

На Mac Андрия перейти в эту папку можно так:

```bash
cd "/Users/awekin/Files/PK/Technologie obiektowe - Projekt/AI B2B SaaS Launcher"
```

Нужен Python 3.9 или новее (проверить: `python3 --version`). Сторонние библиотеки не нужны.

С LAB 7 программа открывает окно (Tkinter). Системный `python3` на Mac идёт со старым Tk 8.5, и окно с ним зависает. Поставь Python с новым Tk и запускай через него:

```bash
brew install python-tk@3.13
python3.13 src/main.py
```

Старое меню в терминале (LAB 6): `python3 src/console_menu.py`.

Новый интерфейс на HTML/CSS (Tkinter не нужен): `python3 src/app.py` — откроется в браузере. В отдельном окне приложения: `.venv/bin/python src/app.py` (в `.venv` установлен `pywebview`). Логика и база те же, что у окна Tkinter.

Собрать приложение с новым интерфейсом: `./build.sh web`. Получится `Prototype_v0.2/AI B2B SaaS Launcher.app` и `Prototype_v0.2.zip`.

Собрать приложение (LAB 8): `./build.sh`. Получится `Prototype_v0.1/AI B2B SaaS Launcher.app` и `Prototype_v0.1.zip`.

Данные хранятся в `data/database.db` (SQLite, LAB 6). Начать с пустой базы: `rm -f data/database.db`.
Рядом лежат скачанные файлы модов (`data/instances/<id модпака>/mods/`, выключенный мод — с окончанием `.disabled`), резервные копии (`data/backups/<id модпака>/*.json`) и импортированные из браузера файлы (`data/imports/`).

## О проекте

**Что это:** настоящий лаунчер Minecraft для работы с модами. Создаёт модпаки (наборы модов), сам подбирает зависимости, проверяет совместимость модов и запускает игру. Слова «AI B2B SaaS» — просто название, ИИ не планируется.

**Курс:** Technologie obiektowe (Politechnika Krakowska).
**Авторы:** Andrii Semeniuk, Dmytro Burkovskyi.
**Репозиторий:** https://github.com/Awekin/AI_B2B_SaaS_Launcher

**Решения по проекту:**
- платформа — macOS (в документации LAB 2 ещё написано «Windows .exe», требование RNF02 надо поправить);
- язык — Python; имена в коде на английском, комментарии и тексты программы на польском;
- лаунчер должен быть настоящим: Modrinth API, вход через Microsoft, установка загрузчика (Fabric/Forge), запуск игры;
- формат импорта/экспорта модпаков ещё не выбран.

**Предполагаемый стек:** Tkinter + ttk (интерфейс, так требует курс на LAB 7), `minecraft-launcher-lib` (установка и запуск игры, вход Microsoft), PyInstaller (сборка `.app`).

## Где что лежит

```
Technologie obiektowe - Projekt/
  AI B2B SaaS Launcher/        приложение (git-репозиторий)
    src/main.py                запуск: менеджер + база + окно
    src/console_menu.py        старое меню в терминале (LAB 6)
    src/gui/main_window.py     окно, класс MainWindow (LAB 7)
    src/app.py                 запуск с веб-интерфейсом (окно pywebview или браузер)
    src/web/api.py             класс WebApi: веб-интерфейс → ModpackManager, как MainWindow
    src/web/server.py          HTTP-сервер из стандартной библиотеки, только 127.0.0.1
    src/web/catalog.py         пример каталога модов, когда нет связи с Modrinth
    src/models/mod_repository.py   ModRepository: Modrinth API (поиск, версии, скачивание)
    src/models/mod_resolver.py     ModResolver: зависимости и конфликты модпака
    src/models/modpack_file.py     формат файла модпака (JSON) для экспорта, импорта и копий
    src/web/static/            сам интерфейс: index.html, style.css, app.js
    build.sh                   сборка: Prototype v0.1 (LAB 8), `./build.sh web` — v0.2
    prototype/README_v0.2.md   README для пакета v0.2
    prototype/README.md        README для пользователя, идёт в пакет
    src/models/                классы из диаграммы
    data/database.db           база SQLite (создаётся сама, не в git)
    notatki/                   эти заметки
  docs/                        список классов (PDF), диаграммы классов v1–v3, модель данных
  Przypadki Uzycia/            варианты использования (LAB 2)
  archiwum/lab4_pelna_wersja/  полная версия с 6 классами и Modrinth (на будущее)
```

## Классы

| Класс | Что делает | Статус |
|---|---|---|
| `Mod` | один мод | готов |
| `Modpack` | набор модов для одной версии игры и загрузчика | готов |
| `ModpackManager` | хранит, создаёт и удаляет модпаки, save/load, импорт/экспорт, резервные копии, установка модов с зависимостями | готов (кроме запуска игры) |
| `Database` | запись и чтение модпаков в SQLite | готов (LAB 6) |
| `MainWindow` | главное окно: форма, кнопки, таблица | первая версия (LAB 7) |
| `WebApi` | веб-интерфейс: модпаки, моды, каталог, вкл/выкл, удаление (UC01–UC06) | готов (Prototype v0.2) |
| `ModRepository` | поиск модов в Modrinth, версия под игру и загрузчик, скачивание файлов | готов (`models/mod_repository.py`) |
| `ModResolver` | зависимости (UC07) и конфликты во всём модпаке (UC03) | готов (`models/mod_resolver.py`) |
| `GameLauncher` | вход Microsoft и запуск игры | позже |
| ошибки в `exceptions.py` | свои исключения, все от `LauncherError`; новая `RepositoryError` — нет связи с Modrinth | готовы (LAB 5) |

## Варианты использования (диаграмма v2)

Актуальная версия — `Przypadki Uzycia/przypadki_uzycia_v2.md` (+ `.png`). Старая v1 оставлена для истории, номера в ней другие.

| UC | Название | В коде |
|---|---|---|
| UC01 | Utwórz modpack | ✔ `ModpackManager.create_modpack` |
| UC02 | Usuń modpack | ✔ `ModpackManager.delete_modpack` |
| UC03 | Sprawdź kompatybilność modów | ✔ проверка конфликтов в `add_mod` |
| UC04 | Dodaj mod do modpacka | ✔ `Modpack.add_mod` |
| UC05 | Usuń mod z modpacka | ✔ `Modpack.remove_mod` |
| UC06 | Włącz / wyłącz mod | ✔ `Modpack.toggle_mod` |
| UC07 | Pobierz brakujące mody (zależności) | ✔ `ModResolver.resolve_dependencies`, `ModpackManager.install_mod` |
| UC08 | Wyszukaj mod w katalogu | ✔ `ModRepository.search` (Modrinth, без интернета — пример каталога) |
| UC09 | Importuj modpack z pliku | ✔ `ModpackManager.import_modpack` |
| UC10 | Eksportuj modpack do pliku | ✔ `ModpackManager.export_modpack` |
| UC11 | Utwórz kopię zapasową modpacka | ✔ `ModpackManager.create_backup` |
| UC12 | Przywróć modpack z kopii | ✔ `ModpackManager.restore_backup` |
| UC13 | Zaloguj się kontem Microsoft | позже: нужна регистрация приложения в Azure и одобрение Mojang |
| UC14 | Uruchom grę z modpackiem | позже (нужен UC13); проверка перед запуском уже есть — панель «Gotowość do gry» |

## Лабы

| Лаба | Тема | Заметки |
|---|---|---|
| LAB 2 | варианты использования | `Przypadki Uzycia/przypadki_uzycia.md` (v1), исправлено в `przypadki_uzycia_v2.md` (16.11) |
| LAB 3 | список и диаграмма классов | `docs/05_lista_klas.pdf` |
| LAB 4 | UML → Python, первые классы | [LAB4.md](LAB4.md) |
| LAB 5 | проверки, ошибки, наследование | [LAB5.md](LAB5.md) |
| LAB 6 | модель данных и SQLite | [LAB6.md](LAB6.md) |
| LAB 7 | первое окно (Tkinter) | [LAB7.md](LAB7.md) |
| LAB 8 | Prototype v0.1, сборка `.app` (PyInstaller) | [LAB8.md](LAB8.md) |

## Git

Коммиты делаешь сам:

```bash
git add .
git commit -m "LAB N: opis zmian"
git push
```

Папки `.files/` и `data/` в репозиторий не попадают (они в `.gitignore`).

## Полезное в VS Code

| Действие | Клавиши |
|---|---|
| Перейти к коду метода | Cmd + клик (или F12) |
| Вернуться назад | Ctrl + - |
| Открыть файл по имени | Cmd + P |
| Перейти на строку | Ctrl + G |
| Перечитать файл с диска | Cmd + Shift + P → «File: Revert File» |
