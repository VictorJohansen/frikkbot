import curses
from datetime import datetime
from unittest.mock import Mock

import pytest

from rig_motion.client import RigClient
from rig_motion.tui import Terminal, activity_lines
from rig_motion.tui_console import ConsoleState


@pytest.mark.parametrize(("status", "over_ssh", "label"), [
    (None, True, "Service unavailable"),
    ({"simulated": True}, False, "Local simulator"),
    ({"simulated": True}, True, "Simulator · frikkbot-test"),
    ({"simulated": False}, True, "Physical machine · frikkbot-test"),
    ({}, True, "Machine service · frikkbot-test"),
    ({"simulated": "false"}, False, "Machine service · frikkbot-test"),
])
def test_header_identifies_the_connected_service(tmp_path, monkeypatch, status, over_ssh, label):
    monkeypatch.delenv("SSH_CONNECTION", raising=False)
    monkeypatch.delenv("SSH_TTY", raising=False)
    if over_ssh:
        monkeypatch.setenv("SSH_TTY", "/dev/pts/1")
    monkeypatch.setattr("rig_motion.tui.socket.gethostname", lambda: "frikkbot-test")
    screen = Mock()
    screen.getmaxyx.return_value = (24, 80)
    ui = Terminal(screen, RigClient("/unused"), tmp_path)
    ui.status = None if status is None else {"controller": {}, **status}
    ui.draw()
    assert screen.addnstr.call_args_list[0].args[2] == f"frikkbot   /   {label}"


def test_tab_arrows_keep_pending_command_and_number_keys_type(tmp_path):
    ui = Terminal(Mock(), RigClient("/unused"), tmp_path)
    ui.console = Mock()
    ui.console.snapshot.return_value = ConsoleState("held", "Motion reserved", ())
    ui.handle_key(curses.KEY_LEFT)
    assert ui.view == 3
    ui.handle_key(curses.KEY_RIGHT)
    assert ui.view == 0
    ui.handle_key(ord("3"))
    for char in "M11":
        ui.handle_key(ord(char))
    ui.handle_key(curses.KEY_RIGHT)
    ui.handle_key(curses.KEY_LEFT)
    ui.handle_key(ord("4"))
    assert ui.view == 2
    assert ui.command == "M114"
    ui.console.release.assert_not_called()
    ui.handle_key(10)
    ui.console.send.assert_called_once_with("M114")


def test_enter_opens_only_selected_resource_tag(tmp_path, monkeypatch):
    ui = Terminal(Mock(), RigClient("/unused"), tmp_path)
    ui.status = {"resources": ["motion", "oakd"], "resource_tags": {"oakd": "SEN-CAM-002-001"}}
    open_tag = Mock(return_value="Opened")
    monkeypatch.setattr("rig_motion.tui.open_catalog_tag", open_tag)
    ui.handle_key(curses.KEY_DOWN)
    open_tag.assert_not_called()
    ui.handle_key(10)
    open_tag.assert_called_once_with("SEN-CAM-002-001")


def test_activity_shows_timestamp_account_and_event_newest_first():
    when = datetime(2026, 4, 12, 16, 7, 5)
    events = [
        {"kind": "controller.connected", "identity": "Marlin"},
        {"kind": "command", "owner": "legacy-client", "line": "G1 X7"},
        {"kind": "reservation.force_release", "actor_user": "operator-b", "user": "operator-a"},
        {"kind": "command", "user": "operator-a", "line": "G1 X5", "error": "limit"},
    ]
    lines = [line for line, style in activity_lines(
        {"recent": [dict(event, t=when.timestamp()) for event in events]}, 80)]
    assert lines[0].split() == ["Timestamp", "User", "Event"]
    assert lines[1].startswith("2026-04-12 16:07:05  operator-a")
    assert "Command failed · G1 X5 · limit" in lines[1]
    assert "operator-b" in lines[2] and "operator-a" not in lines[2]
    assert "—" in lines[3] and "legacy-client" not in lines[3]
    assert "System" in lines[4]


def test_activity_fits_each_event_on_one_line_at_narrow_width(tmp_path):
    screen = Mock()
    screen.getmaxyx.return_value = (16, 40)
    ui = Terminal(screen, RigClient("/unused"), tmp_path)
    ui.view = 3
    ui.status = {"recent": [
        {"t": 1000, "kind": "controller.reset"},
        {"t": 1001, "kind": "command", "user": "operator-very-long", "line": "G1 X12345\n" * 20},
    ]}
    ui.draw()
    body = [(call.args[0], call.args[2]) for call in screen.addnstr.call_args_list
            if 3 <= call.args[0] < 12]
    assert [row for row, text in body] == [3, 4, 5]
    assert body[0][1].split() == ["Time", "User", "Event"]
    assert "operato" in body[1][1] and "Command" in body[1][1]
    assert body[1][1].endswith("…") and "\n" not in body[1][1]
    assert all(len(text) <= 37 for row, text in body)
