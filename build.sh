#!/bin/bash
# skrypt budowania prototypu
# uruchomienie z folderu projektu:
#   ./build.sh       Prototype v0.1, okno Tkinter (LAB 8)
#   ./build.sh web   Prototype v0.2, interfejs webowy w oknie aplikacji (src/app.py)
# wynik: folder Prototype_v0.X z aplikacja .app i README, plus Prototype_v0.X.zip

set -e  # zatrzymaj skrypt przy pierwszym bledzie
cd "$(dirname "$0")"

APP_NAME="AI B2B SaaS Launcher"
TARGET="${1:-tk}"

# 1. srodowisko z PyInstallerem, potrzebny python3.13 (ma nowy Tk)
if [ ! -d .venv ]; then
    python3.13 -m venv .venv
    .venv/bin/pip install pyinstaller
fi

if [ "$TARGET" = "web" ]; then
    PACKAGE="Prototype_v0.2"
    ENTRY="src/app.py"
    README="prototype/README_v0.2.md"
    # pywebview otwiera interfejs w oknie aplikacji zamiast w przegladarce
    # certifi: certyfikaty HTTPS do Modrinth, ktore jada razem z aplikacja
    .venv/bin/python -c "import webview, certifi" 2>/dev/null || .venv/bin/pip install pywebview certifi
    # pliki interfejsu (HTML, CSS, JS) musza trafic do paczki
    EXTRA=(--add-data "src/web/static:web/static" --paths src)
else
    PACKAGE="Prototype_v0.1"
    ENTRY="src/main.py"
    README="prototype/README.md"
    EXTRA=()
fi

# 2. budowanie
# --windowed  aplikacja GUI bez okna konsoli, na Macu daje plik .app
# --name      nazwa aplikacji
# --noconfirm nadpisuje stary build bez pytania
# --onefile nie uzywamy, bo na Macu .app i tak jest jedna paczka dla uzytkownika
.venv/bin/pyinstaller --windowed --noconfirm --name "$APP_NAME" "${EXTRA[@]}" "$ENTRY"

# 3. paczka dla uzytkownika: aplikacja + README
rm -rf "$PACKAGE" "$PACKAGE.zip"
mkdir "$PACKAGE"
cp -R "dist/$APP_NAME.app" "$PACKAGE/"
cp "$README" "$PACKAGE/README.md"
# ditto pakuje .app tak, zeby po rozpakowaniu dalej dzialala
ditto -c -k --keepParent "$PACKAGE" "$PACKAGE.zip"

echo "Gotowe: $PACKAGE/ i $PACKAGE.zip"
