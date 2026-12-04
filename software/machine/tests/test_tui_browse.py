from unittest.mock import Mock

from rig_motion.client import RigClient
from rig_motion.tui import Terminal


def browser(directory):
    terminal = Terminal(Mock(), RigClient("/unused"), directory)
    terminal.view = 1
    return terminal


def test_browse_into_folder_preview_and_go_back(tmp_path):
    folder = tmp_path / "print jobs"
    folder.mkdir()
    (folder / "readme.md").write_text("unrelated")
    path = folder / "cut.NC"
    path.write_text("G1 X5\n")
    terminal = browser(tmp_path)
    assert terminal.entries[terminal.selected] == (folder, True)
    terminal.file_key(10)
    assert terminal.directory == folder
    assert terminal.entries == [(tmp_path, True), (path, False)]
    terminal.file_key(10)
    assert terminal.review == (path, ((1, "G1 X5"),))
    assert terminal.job is None
    terminal.file_key(27)
    terminal.file_key(127)
    assert terminal.directory == tmp_path
    assert terminal.entries[terminal.selected] == (folder, True)


def test_empty_and_removed_folders_remain_navigable(tmp_path):
    folder = tmp_path / "empty"
    folder.mkdir()
    terminal = browser(tmp_path)
    terminal.file_key(10)
    assert terminal.entries == [(tmp_path, True)]
    lines, _ = terminal.file_lines(15)
    assert any("No subfolders or G-code files" in line for line, _ in lines)
    terminal.file_key(10)
    folder.rmdir()
    terminal.file_key(10)
    assert terminal.directory == tmp_path
    assert terminal.notice
    terminal.file_key(ord("r"))
    assert (folder, True) not in terminal.entries
