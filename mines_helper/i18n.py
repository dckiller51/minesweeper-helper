"""Translations of every message shown to the user.

To add a language: copy the "en" block, translate the values (keep the
{placeholders}), add it to STRINGS and LANGUAGES. A missing key falls back to
English."""

from __future__ import annotations

import json
import locale
import os
import platform

LANGUAGES = {"fr": "Français", "en": "English", "es": "Español", "de": "Deutsch"}

STRINGS = {
    "en": {
        "timeout": "The reading took too long and was abandoned. Try again.",
        "adventure": "Adventure view: the answer covers the visible part of the map.",
        "hunt": "Detonation challenge: I must find the mines",
                "btn_zone": "Choose the game area…",
        "btn_zone_on": "Game area: chosen (click to change)",
        "zone_help": "Draw a rectangle around the board  —  Esc: automatic",
        "zone_set": "Game area chosen: only that part of the window is read.",
        "zone_auto": "Game area: automatic.",
        "zone_reset": "The game window changed size: game area back to automatic.",
        "mode": "Mode:",
        "mode_auto": "Automatic",
        "mode_classic": "Classic",
        "mode_challenge": "Challenge (4x4)",
        "mode_adventure": "Adventure",
        "mode_set": "Mode: {mode}.",
        "no_mine": "No certain mine: the most likely is {cell} ({p} %).",
        "clipped": "The game shows only part of the board: enlarge or maximise the Minesweeper "
                   "window so the whole board is visible, then try again.",
        "title": "Minesweeper Helper {v} — compatible with Microsoft Minesweeper",
        "btn_analyse": "🔍  Analyse the game",
        "show_overlay": "Show the answer on the game",
        "live": "Follow the game (updates after each move)",
        "btn_open": "Open an image…",
        "btn_paste": "Paste an image",
        "trust_flags": "The flags on the board are certain (Flags challenge)",
        "legend": "✕ certain mine    ○ safe cell    ◌ least risky    □ wrong flag",
        "settings": "Settings",
        "language": "Language:",
        "log_title": "Log",
        "ready": "Ready. Open Microsoft Minesweeper, then click Analyse.",
        "not_windows": "Reading the game only works on Windows. You can still analyse an image.",
        "summary": "{m} certain mine(s), {s} safe cell(s).",
        "no_safe": "No safe cell: the least risky is {cell} ({p} % risk).",
        "no_info": "Nothing can be deduced yet: open a cell first.",
        "bad_flags": "Wrong flag(s): {cells} cannot be mine(s).",
        "unsure": "{n} number(s) could not be read and were ignored.",
        "conflicts": "{n} contradictory number(s) set aside (unknown game rule here): be careful around them.",
        "contradiction": "Inconsistent reading (a number was probably misread): nothing is shown. "
                         "Capture saved: {path}",
        "no_board_game": "No board found in the game window. Capture saved: {path}",
        "game_missing_title": "Microsoft Minesweeper not found",
        "game_missing": "Open Microsoft Minesweeper and start a game, then try again.",
        "img_bad": "Unreadable image.",
        "img_nogrid": "No Minesweeper board found in the image.",
        "open_title": "Image of a Minesweeper board",
        "images": "Images",
        "all_files": "All files",
        "clipboard_err": "Cannot read the clipboard: {e}",
        "paste_title": "Paste",
        "paste_none": "No image in the clipboard.\nTip: Windows + Shift + S to capture the board.",
        "win_only_title": "Windows only",
        "win_only": "This feature reads Microsoft Minesweeper on Windows.",
        "board_read": "{cols}×{rows} board read.",
        "live_on": "Following the game: the answer updates after each move.",
        "live_off": "Follow stopped.",
        "kofi_text": "Free app. If you like it, you can buy me a coffee!",
        "kofi_btn": "☕  Support me on Ko-fi",
        "disclaimer": "Independent project, not affiliated with Microsoft. "
                      "“Microsoft Minesweeper” is a trademark of Microsoft Corporation.",
        "thanks": "Thanks for using Minesweeper Helper! The ☕ Ko-fi button lets you support the project.",
        "cell": "R{r}C{c}",
        "save_failed": "(could not save)",
        "error": "Error: {e}",
    },
    "fr": {
        "timeout": "La lecture a pris trop de temps et a été abandonnée. Réessayez.",
        "adventure": "Vue Aventure : la réponse porte sur la partie visible de la carte.",
        "hunt": "Défi Détonation : je dois trouver les mines",
                "btn_zone": "Choisir la zone de jeu…",
        "btn_zone_on": "Zone de jeu : choisie (cliquer pour changer)",
        "zone_help": "Tracez un rectangle autour du plateau  —  Échap : automatique",
        "zone_set": "Zone de jeu choisie : seule cette partie de la fenêtre est lue.",
        "zone_auto": "Zone de jeu : automatique.",
        "zone_reset": "La fenêtre du jeu a changé de taille : zone de jeu de nouveau automatique.",
        "mode": "Mode :",
        "mode_auto": "Automatique",
        "mode_classic": "Classique",
        "mode_challenge": "Défi (4x4)",
        "mode_adventure": "Aventure",
        "mode_set": "Mode : {mode}.",
        "no_mine": "Aucune mine certaine : la plus probable est {cell} ({p} %).",
        "clipped": "Le jeu n'affiche qu'une partie du plateau : agrandissez la fenêtre de Minesweeper "
                   "(ou mettez-la en plein écran) pour qu'il soit entièrement visible, puis réessayez.",
        "title": "Minesweeper Helper {v} — compatible avec Microsoft Minesweeper",
        "btn_analyse": "🔍  Analyser le jeu",
        "show_overlay": "Afficher la réponse sur le jeu",
        "live": "Suivre la partie (mise à jour après chaque coup)",
        "btn_open": "Ouvrir une image…",
        "btn_paste": "Coller une image",
        "trust_flags": "Les drapeaux du plateau sont sûrs (défi Drapeaux)",
        "legend": "✕ mine certaine    ○ case sûre    ◌ moins risquée    □ drapeau faux",
        "settings": "Réglages",
        "language": "Langue :",
        "log_title": "Journal",
        "ready": "Prêt. Ouvrez Microsoft Minesweeper puis cliquez sur Analyser.",
        "not_windows": "La lecture du jeu ne fonctionne que sous Windows. Vous pouvez analyser une image.",
        "summary": "{m} mine(s) certaine(s), {s} case(s) sûre(s).",
        "no_safe": "Aucune case sûre : la moins risquée est {cell} ({p} % de risque).",
        "no_info": "Rien à déduire pour l'instant : ouvrez d'abord une case.",
        "bad_flags": "Drapeau(x) faux : {cells} ne peut (peuvent) pas être une mine.",
        "unsure": "{n} chiffre(s) illisible(s), ignoré(s).",
        "conflicts": "{n} chiffre(s) incohérent(s) mis de côté (règle du jeu inconnue ici) : prudence autour.",
        "contradiction": "Lecture incohérente (un chiffre a sans doute été mal lu) : rien n'est affiché. "
                         "Capture enregistrée : {path}",
        "no_board_game": "Aucun plateau trouvé dans la fenêtre du jeu. Capture enregistrée : {path}",
        "game_missing_title": "Microsoft Minesweeper introuvable",
        "game_missing": "Ouvrez Microsoft Minesweeper et lancez une partie, puis réessayez.",
        "img_bad": "Image illisible.",
        "img_nogrid": "Aucun plateau de démineur trouvé dans l'image.",
        "open_title": "Image d'un plateau de démineur",
        "images": "Images",
        "all_files": "Tous les fichiers",
        "clipboard_err": "Presse-papiers illisible : {e}",
        "paste_title": "Coller",
        "paste_none": "Aucune image dans le presse-papiers.\n"
                      "Astuce : Windows + Maj + S pour capturer le plateau.",
        "win_only_title": "Windows uniquement",
        "win_only": "Cette fonction lit Microsoft Minesweeper sous Windows.",
        "board_read": "Plateau {cols}×{rows} lu.",
        "live_on": "Suivi de la partie : la réponse se met à jour après chaque coup.",
        "live_off": "Suivi arrêté.",
        "kofi_text": "Application gratuite. Si elle vous plaît, offrez-moi un café !",
        "kofi_btn": "☕  Me soutenir sur Ko-fi",
        "disclaimer": "Projet indépendant, non affilié à Microsoft. "
                      "« Microsoft Minesweeper » est une marque de Microsoft Corporation.",
        "thanks": "Merci d'utiliser Minesweeper Helper ! Le bouton ☕ Ko-fi permet de soutenir le projet.",
        "cell": "L{r}C{c}",
        "save_failed": "(échec de l'enregistrement)",
        "error": "Erreur : {e}",
    },
    "es": {
        "timeout": "La lectura tardó demasiado y se abandonó. Vuelva a intentarlo.",
        "adventure": "Vista Aventura: la respuesta cubre la parte visible del mapa.",
        "hunt": "Desafío Detonación: debo encontrar las minas",
                "btn_zone": "Elegir la zona de juego…",
        "btn_zone_on": "Zona de juego: elegida (clic para cambiar)",
        "zone_help": "Dibuje un rectángulo alrededor del tablero  —  Esc: automático",
        "zone_set": "Zona de juego elegida: solo se lee esa parte de la ventana.",
        "zone_auto": "Zona de juego: automática.",
        "zone_reset": "La ventana del juego cambió de tamaño: zona de juego automática de nuevo.",
        "mode": "Modo:",
        "mode_auto": "Automático",
        "mode_classic": "Clásico",
        "mode_challenge": "Desafío (4x4)",
        "mode_adventure": "Aventura",
        "mode_set": "Modo: {mode}.",
        "no_mine": "Ninguna mina segura: la más probable es {cell} ({p} %).",
        "clipped": "El juego solo muestra parte del tablero: agrande o maximice la ventana de "
                   "Minesweeper para que se vea entero y vuelva a intentarlo.",
        "title": "Minesweeper Helper {v} — compatible con Microsoft Minesweeper",
        "btn_analyse": "🔍  Analizar el juego",
        "show_overlay": "Mostrar la respuesta sobre el juego",
        "live": "Seguir la partida (se actualiza tras cada jugada)",
        "btn_open": "Abrir una imagen…",
        "btn_paste": "Pegar una imagen",
        "trust_flags": "Las banderas del tablero son seguras (desafío Banderas)",
        "legend": "✕ mina segura    ○ casilla segura    ◌ menos arriesgada    □ bandera errónea",
        "settings": "Ajustes",
        "language": "Idioma:",
        "log_title": "Registro",
        "ready": "Listo. Abra Microsoft Minesweeper y pulse Analizar.",
        "not_windows": "La lectura del juego solo funciona en Windows. Puede analizar una imagen.",
        "summary": "{m} mina(s) segura(s), {s} casilla(s) libre(s).",
        "no_safe": "Ninguna casilla segura: la menos arriesgada es {cell} ({p} % de riesgo).",
        "no_info": "Aún no se puede deducir nada: abra primero una casilla.",
        "bad_flags": "Bandera(s) errónea(s): {cells} no puede(n) ser mina(s).",
        "unsure": "{n} número(s) ilegible(s), ignorado(s).",
        "conflicts": "{n} número(s) contradictorio(s) apartado(s) (regla del juego desconocida aquí): cuidado alrededor.",
        "contradiction": "Lectura incoherente (probablemente un número mal leído): no se muestra nada. "
                         "Captura guardada: {path}",
        "no_board_game": "No se encontró ningún tablero en la ventana del juego. Captura guardada: {path}",
        "game_missing_title": "Microsoft Minesweeper no encontrado",
        "game_missing": "Abra Microsoft Minesweeper, empiece una partida y vuelva a intentarlo.",
        "img_bad": "Imagen ilegible.",
        "img_nogrid": "No se encontró ningún tablero de buscaminas en la imagen.",
        "open_title": "Imagen de un tablero de buscaminas",
        "images": "Imágenes",
        "all_files": "Todos los archivos",
        "clipboard_err": "No se puede leer el portapapeles: {e}",
        "paste_title": "Pegar",
        "paste_none": "No hay ninguna imagen en el portapapeles.\n"
                      "Consejo: Windows + Mayús + S para capturar el tablero.",
        "win_only_title": "Solo Windows",
        "win_only": "Esta función lee Microsoft Minesweeper en Windows.",
        "board_read": "Tablero {cols}×{rows} leído.",
        "live_on": "Siguiendo la partida: la respuesta se actualiza tras cada jugada.",
        "live_off": "Seguimiento detenido.",
        "kofi_text": "Aplicación gratuita. Si le gusta, ¡invíteme a un café!",
        "kofi_btn": "☕  Apóyame en Ko-fi",
        "disclaimer": "Proyecto independiente, no afiliado a Microsoft. "
                      "«Microsoft Minesweeper» es una marca de Microsoft Corporation.",
        "thanks": "¡Gracias por usar Minesweeper Helper! El botón ☕ Ko-fi permite apoyar el proyecto.",
        "cell": "F{r}C{c}",
        "save_failed": "(no se pudo guardar)",
        "error": "Error: {e}",
    },
    "de": {
        "timeout": "Das Lesen hat zu lange gedauert und wurde abgebrochen. Bitte erneut versuchen.",
        "adventure": "Abenteuer-Ansicht: die Antwort gilt für den sichtbaren Teil der Karte.",
        "hunt": "Detonations-Herausforderung: Ich muss die Minen finden",
                "btn_zone": "Spielbereich wählen…",
        "btn_zone_on": "Spielbereich: gewählt (klicken zum Ändern)",
        "zone_help": "Ziehen Sie ein Rechteck um das Spielfeld  —  Esc: automatisch",
        "zone_set": "Spielbereich gewählt: nur dieser Teil des Fensters wird gelesen.",
        "zone_auto": "Spielbereich: automatisch.",
        "zone_reset": "Das Spielfenster hat seine Größe geändert: Spielbereich wieder automatisch.",
        "mode": "Modus:",
        "mode_auto": "Automatisch",
        "mode_classic": "Klassisch",
        "mode_challenge": "Herausforderung (4x4)",
        "mode_adventure": "Abenteuer",
        "mode_set": "Modus: {mode}.",
        "no_mine": "Keine sichere Mine: am wahrscheinlichsten ist {cell} ({p} %).",
        "clipped": "Das Spiel zeigt nur einen Teil des Spielfelds: Vergrößern oder maximieren Sie das "
                   "Minesweeper-Fenster, damit das ganze Feld sichtbar ist, und versuchen Sie es erneut.",
        "title": "Minesweeper Helper {v} — kompatibel mit Microsoft Minesweeper",
        "btn_analyse": "🔍  Spiel analysieren",
        "show_overlay": "Antwort über dem Spiel anzeigen",
        "live": "Spiel verfolgen (Aktualisierung nach jedem Zug)",
        "btn_open": "Bild öffnen…",
        "btn_paste": "Bild einfügen",
        "trust_flags": "Die Flaggen auf dem Feld sind sicher (Flaggen-Herausforderung)",
        "legend": "✕ sichere Mine    ○ sicheres Feld    ◌ geringstes Risiko    □ falsche Flagge",
        "settings": "Einstellungen",
        "language": "Sprache:",
        "log_title": "Protokoll",
        "ready": "Bereit. Öffnen Sie Microsoft Minesweeper und klicken Sie auf Analysieren.",
        "not_windows": "Das Lesen des Spiels funktioniert nur unter Windows. Sie können ein Bild analysieren.",
        "summary": "{m} sichere Mine(n), {s} sichere(s) Feld(er).",
        "no_safe": "Kein sicheres Feld: das geringste Risiko hat {cell} ({p} %).",
        "no_info": "Noch nichts ableitbar: Öffnen Sie zuerst ein Feld.",
        "bad_flags": "Falsche Flagge(n): {cells} kann/können keine Mine sein.",
        "unsure": "{n} Zahl(en) unlesbar, ignoriert.",
        "conflicts": "{n} widersprüchliche Zahl(en) beiseitegelassen (unbekannte Spielregel hier): Vorsicht in der Nähe.",
        "contradiction": "Widersprüchliche Erkennung (eine Zahl wurde wohl falsch gelesen): nichts wird "
                         "angezeigt. Aufnahme gespeichert: {path}",
        "no_board_game": "Kein Spielfeld im Spielfenster gefunden. Aufnahme gespeichert: {path}",
        "game_missing_title": "Microsoft Minesweeper nicht gefunden",
        "game_missing": "Öffnen Sie Microsoft Minesweeper, starten Sie ein Spiel und versuchen Sie es erneut.",
        "img_bad": "Bild nicht lesbar.",
        "img_nogrid": "Kein Minesweeper-Spielfeld im Bild gefunden.",
        "open_title": "Bild eines Minesweeper-Spielfelds",
        "images": "Bilder",
        "all_files": "Alle Dateien",
        "clipboard_err": "Zwischenablage nicht lesbar: {e}",
        "paste_title": "Einfügen",
        "paste_none": "Kein Bild in der Zwischenablage.\nTipp: Windows + Umschalt + S, um das Feld aufzunehmen.",
        "win_only_title": "Nur Windows",
        "win_only": "Diese Funktion liest Microsoft Minesweeper unter Windows.",
        "board_read": "Spielfeld {cols}×{rows} gelesen.",
        "live_on": "Spiel wird verfolgt: die Antwort wird nach jedem Zug aktualisiert.",
        "live_off": "Verfolgung beendet.",
        "kofi_text": "Kostenlose App. Wenn sie Ihnen gefällt, spendieren Sie mir einen Kaffee!",
        "kofi_btn": "☕  Unterstütze mich auf Ko-fi",
        "disclaimer": "Unabhängiges Projekt, nicht mit Microsoft verbunden. "
                      "„Microsoft Minesweeper“ ist eine Marke der Microsoft Corporation.",
        "thanks": "Danke, dass Sie Minesweeper Helper nutzen! Mit dem ☕ Ko-fi-Knopf können Sie das Projekt "
                  "unterstützen.",
        "cell": "Z{r}S{c}",
        "save_failed": "(Speichern fehlgeschlagen)",
        "error": "Fehler: {e}",
    },
}

_current = "en"


def t(key: str, **kw) -> str:
    text = STRINGS.get(_current, {}).get(key) or STRINGS["en"].get(key, key)
    return text.format(**kw) if kw else text


def cell_name(r: int, c: int) -> str:
    return t("cell", r=r + 1, c=c + 1)


def get_language() -> str:
    return _current


def set_language(code: str) -> None:
    global _current
    _current = code if code in STRINGS else "en"


def detect_language() -> str:
    code = None
    if platform.system() == "Windows":
        try:
            import ctypes
            code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
        except Exception:
            code = None
    if not code:
        code = os.environ.get("LANG") or (locale.getlocale()[0] or "")
    code = (code or "").split("_")[0].split(".")[0].lower()
    return code if code in STRINGS else "en"


def settings_path() -> str:
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "MinesweeperHelper", "settings.json")


def load_settings() -> dict:
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    try:
        path = settings_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
