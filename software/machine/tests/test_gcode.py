from rig_motion import gcode


def test_command_word_handles_comments_spacing_and_line_numbers():
    assert gcode.command_word("G1 X10 F600") == "G1"
    assert gcode.command_word("g1x10") == "G1"
    assert gcode.command_word("  M114 ; where are we") == "M114"
    assert gcode.command_word("N12 G28 X Z") == "G28"
    assert gcode.command_word("; just a comment") is None
    assert gcode.command_word("") is None


def test_read_only_classification():
    assert gcode.is_read_only("M114")
    assert gcode.is_read_only("M119")
    assert gcode.is_read_only("M92")            # reports steps/unit
    assert not gcode.is_read_only("M92 A88.5")  # changes them
    assert not gcode.is_read_only("G1 X1")
    assert not gcode.is_read_only("M112")
    assert not gcode.is_read_only("M500")


def test_waits():
    assert gcode.is_wait("M400") and gcode.is_wait("G28 X Z") and gcode.is_wait("G4 P100")
    assert gcode.is_wait("M5") and gcode.is_wait("M3 S10")      # theta spindle build
    assert not gcode.is_wait("G1 X10")


def test_capabilities():
    lines = ["Cap:THETA_SPINDLE:1", "FIRMWARE_NAME:Marlin 2.1.2.8 FrikkBot-General-3c57...",
             "Cap:EMERGENCY_PARSER:1", "Cap:AUTOREPORT_POS:0"]
    assert gcode.capabilities(lines) == {"THETA_SPINDLE": True, "EMERGENCY_PARSER": True,
                                         "AUTOREPORT_POS": False}


def test_homed_axes():
    assert gcode.homed_axes("G28", "XZ") == {"X", "Z"}
    assert gcode.homed_axes("G28 Z", "XZ") == {"Z"}


def test_parse_position_and_counts():
    lines = ["X:30.00 Y:0.00 Z:12.50 A:588.00 Count X:2743 Y:0 Z:16000 A:52034"]
    assert gcode.parse_position(lines) == {"X": 30.0, "Y": 0.0, "Z": 12.5, "A": 588.0}
    assert gcode.parse_counts(lines) == {"X": 2743, "Y": 0, "Z": 16000, "A": 52034}


def test_parse_endstops_and_errors():
    lines = ["Reporting endstop status", "x_max: open", "z_max: TRIGGERED"]
    assert gcode.parse_endstops(lines) == {"x_max": "open", "z_max": "TRIGGERED"}
    assert gcode.error_in(['echo:Unknown command: "G203"']) is not None
    assert gcode.error_in(["Error:Printer halted. kill() called!"]) is not None
    assert gcode.error_in(lines) is None
