# LAB 8. Prototype v0.1 (PyInstaller)

Цель: программу можно отдать другому человеку, и она запустится без VS Code и без Python.

## Что требовалось и как сделано

| Требование | Как |
|---|---|
| 1. Запуск из исполняемого файла, без кода | `AI B2B SaaS Launcher.app`, открывается двойным кликом (на Mac вместо `.exe` получается `.app`) |
| 2. Работают 2–3 главных UC | UC01 «Utwórz modpack», UC02 «Usuń modpack», проверка данных (ошибки) |
| 3. Пользователь работает через окно, а не через `main.py` | окно с LAB 7 |
| 4. Тест вне IDE | VS Code закрыт, приложение открыто двойным кликом из Finder |
| 5. Пакет `Prototype_v0.1` | папка `Prototype_v0.1/` = `.app` + `README.md`, и архив `Prototype_v0.1.zip` |

## Что изменилось

| Файл | Что |
|---|---|
| `src/main.py` | новая строка: если программа собрана (`sys.frozen`), база лежит в `~/Library/Application Support/AI B2B SaaS Launcher/` |
| `build.sh` | **новый**, скрипт сборки: PyInstaller → папка → zip |
| `prototype/README.md` | **новый**, README для пользователя (уходит в пакет) |
| `.gitignore` | `build/`, `dist/`, `*.spec`, `Prototype_v0.1*` в git не идут |

Зачем менять место базы: собранное приложение распаковывается во временную или защищённую папку, и писать базу рядом с кодом нельзя. Поэтому база лежит в папке пользователя, как у обычных программ на Mac.

## Сборка

```bash
cd "/Users/awekin/Files/PK/Technologie obiektowe - Projekt/AI B2B SaaS Launcher"
./build.sh
```

Внутри одна главная команда:

```bash
pyinstaller --windowed --noconfirm --name "AI B2B SaaS Launcher" src/main.py
```

| Опция | Значение |
|---|---|
| `--windowed` | GUI без окна консоли. На Mac из-за неё получается `.app` |
| `--name` | имя программы |
| `--noconfirm` | перезаписывает старую сборку без вопросов |
| `--onefile` | **не используем**: на Mac `.app` и так одна «иконка» для пользователя, а `--onefile` вместе с `.app` PyInstaller считает устаревшим |

PyInstaller стоит в `.venv` (своё окружение проекта, `python3.13` с новым Tk). `build.sh` создаёт его сам, если его нет.

## Показ преподавателю

1. Закрыть VS Code.
2. В Finder открыть `Prototype_v0.1` → двойной клик по `AI B2B SaaS Launcher.app`.
   *„Aplikacja uruchamia się z pliku, bez Pythona i bez IDE.”*
3. Создать модпак, показать ошибку на пустом названии, удалить модпак.
   *„Działają przypadki użycia UC01 i UC02 oraz walidacja danych.”*
4. Закрыть и открыть снова: данные на месте.
   *„Baza SQLite jest w folderze użytkownika, więc dane zostają.”*
5. Показать `README.md` в пакете и `build.sh`.

## Вопросы

**Dlaczego .app, a nie .exe?**
*„Pracujemy na macOS. PyInstaller buduje plik tylko dla systemu, na którym działa. Na Macu wynikiem jest `.app`, to odpowiednik `.exe`.”*

**Co robi PyInstaller?**
*„Zbiera nasz kod, interpreter Pythona i biblioteki (Tkinter, sqlite3) w jedną paczkę. Użytkownik nie musi nic instalować.”*

**Dlaczego bez --onefile?**
*„Na Macu `.app` i tak jest jedną paczką dla użytkownika. Dla aplikacji okienkowych na macOS PyInstaller nie zaleca `--onefile`.”*

**Gdzie są dane?**
*„W `~/Library/Application Support/AI B2B SaaS Launcher/database.db`. Ścieżkę wybiera `main.py`: z kodu baza jest w folderze `data`, w spakowanej aplikacji w folderze użytkownika.”*

**Co jeśli .exe/.app nie działa?**
*„Buduję bez `--windowed`, wtedy widać komunikaty w konsoli i łatwiej znaleźć błąd.”*

## Важно

- Приложение работает только на Mac с процессором Apple (M1 и новее), потому что сборка сделана на таком Mac.
- На чужом Mac при первом запуске может появиться «неизвестный разработчик». Тогда правый клик → «Открыть» → «Открыть» (это написано в README пакета).
- Начать с пустой базой: `rm ~/Library/Application\ Support/AI\ B2B\ SaaS\ Launcher/database.db`
