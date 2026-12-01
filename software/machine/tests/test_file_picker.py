"""Terminal navigation and file discovery happen before taking a reservation."""
import curses

from rig_motion.cli import main
from rig_motion import file_picker


class Screen:
    def __init__(self, keys):
        self.keys = iter(keys)
        self.rows = {}

    def getmaxyx(self):
        return 24, 160

    def erase(self):
        self.rows.clear()

    def addnstr(self, row, column, text, limit, style=0):
        self.rows[row] = text

    def refresh(self):
        pass

    def getch(self):
        return next(self.keys)


def open_picker_with(keys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.gcode").write_text("G1 X1 F300\n")
    (tmp_path / "b.NGC").write_text("G1 X2 F300\n")
    (tmp_path / "broken.gcode").symlink_to(tmp_path / "missing")
    (tmp_path / "ignore.txt").write_text("G1 X3 F300\n")
    monkeypatch.setattr(file_picker.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(file_picker.sys.stdout, "isatty", lambda: True)
    screen = Screen(keys)
    monkeypatch.setattr(curses, "wrapper", lambda callback, *args: callback(screen, *args))
    return screen


def test_picker_arrow_enter_runs_selected_file(make_rig, monkeypatch, tmp_path):
    _, _, rig = make_rig()
    screen = open_picker_with([curses.KEY_DOWN, 13], monkeypatch, tmp_path)
    main(["--socket", rig.socket_path, "run"])
    assert rig.socket_path in screen.rows[0]
    assert list(screen.rows.values())[3:] == ["  a.gcode", "> b.NGC"]
    assert rig.position()["X"] == 2
    assert sum(event["kind"] == "reservation.granted" for event in rig.status()["recent"]) == 1


def test_picker_escape_leaves_hardware_free(make_rig, monkeypatch, tmp_path):
    _, _, rig = make_rig()
    open_picker_with([27], monkeypatch, tmp_path)
    main(["--socket", rig.socket_path, "run"])
    assert all(event["kind"] != "reservation.granted" for event in rig.status()["recent"])
