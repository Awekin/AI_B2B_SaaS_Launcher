# pakiet z interfejsem webowym: serwer HTTP + strona (HTML/CSS/JS) w folderze static
# to drugi interfejs obok okna Tkinter z LAB 7 (gui/), logika w models/ jest wspolna

from .api import WebApi

__all__ = ["WebApi"]
