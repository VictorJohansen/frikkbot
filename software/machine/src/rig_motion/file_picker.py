"""Choose a G-code file from the current directory before reserving the machine."""
import curses
import sys
from pathlib import Path

EXTENSIONS = {".gcode", ".gco", ".gc", ".ngc", ".nc"}


def choose_file(socket_path):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise SystemExit("run needs a file path when used without an interactive terminal")
    directory = Path.cwd()
    files = sorted((path for path in directory.iterdir()
                    if path.suffix.lower() in EXTENSIONS and path.is_file()),
                   key=lambda path: path.name)
    if not files:
        raise SystemExit(f"No G-code files in {directory}")
    try:
        return curses.wrapper(_pick, directory, files, socket_path)
    except curses.error as exc:
        raise SystemExit(f"Cannot open the terminal picker. Supply a file path instead: {exc}") from exc


def _pick(screen, directory, files, socket_path):
    selected = 0
    while True:
        height, width = screen.getmaxyx()
        screen.erase()
        rows = [f"Local socket: {socket_path}", f"Directory: {directory}",
                "Up/Down select   Enter run   Esc cancel"]
        visible = max(0, height - len(rows))
        first = max(0, selected - visible + 1)
        for row, text in enumerate(rows[:height]):
            screen.addnstr(row, 0, text, max(0, width - 1))
        for index in range(first, min(first + visible, len(files))):
            mark = "> " if index == selected else "  "
            screen.addnstr(len(rows) + index - first, 0, mark + files[index].name,
                           max(0, width - 1), curses.A_REVERSE if index == selected else 0)
        screen.refresh()
        key = screen.getch()
        if key == 27:
            return None
        if key == curses.KEY_UP:
            selected = max(0, selected - 1)
        elif key == curses.KEY_DOWN:
            selected = min(len(files) - 1, selected + 1)
        elif visible and key in (curses.KEY_ENTER, 10, 13):
            return files[selected]
