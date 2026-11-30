#!/bin/bash
# skrypt budowania Prototype v0.1 (LAB 8)
# uruchomienie z folderu projektu: ./build.sh
# wynik: folder Prototype_v0.1 z aplikacja .app i README, plus Prototype_v0.1.zip

set -e  # zatrzymaj skrypt przy pierwszym bledzie
cd "$(dirname "$0")"

APP_NAME="AI B2B SaaS Launcher"

# 1. srodowisko z PyInstallerem, potrzebny python3.13 (ma nowy Tk)
if [ ! -d .venv ]; then
    python3.13 -m venv .venv
    .venv/bin/pip install pyinstaller
fi

# 2. budowanie
# --windowed  aplikacja GUI bez okna konsoli, na Macu daje plik .app
# --name      nazwa aplikacji
# --noconfirm nadpisuje stary build bez pytania
# --onefile nie uzywamy, bo na Macu .app i tak jest jedna paczka dla uzytkownika
.venv/bin/pyinstaller --windowed --noconfirm --name "$APP_NAME" src/main.py

# 3. paczka dla uzytkownika: aplikacja + README
rm -rf Prototype_v0.1 Prototype_v0.1.zip
mkdir Prototype_v0.1
cp -R "dist/$APP_NAME.app" Prototype_v0.1/
cp prototype/README.md Prototype_v0.1/
# ditto pakuje .app tak, zeby po rozpakowaniu dalej dzialala
ditto -c -k --keepParent Prototype_v0.1 Prototype_v0.1.zip

echo "Gotowe: Prototype_v0.1/ i Prototype_v0.1.zip"
