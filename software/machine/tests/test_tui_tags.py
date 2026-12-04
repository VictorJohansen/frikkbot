import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from rig_motion import tui_tags


def test_resource_links_match_catalog_and_wiring_diagram():
    root = Path(__file__).resolve().parents[3]
    with (root / "software/deploy/rig-motion.toml.example").open("rb") as config:
        tags = tomllib.load(config)["resource_tags"]
    catalog = (root / "hardware/parts/catalog.md").read_text(encoding="utf-8")
    diagram = ET.parse(root / "hardware/wiring/diagram.svg")
    for tag in tags.values():
        url = tui_tags.catalog_url(tag)
        model = tag.rsplit("-", 1)[0]
        assert url == f"{tui_tags.CATALOG_URL}#{model.lower()}"
        assert f"#### {model}" in catalog.splitlines()
        drawing_label = diagram.find(f".//{{*}}a[@id='locate-device-{tag}']")
        assert drawing_label is not None and drawing_label.get("href") == url


def test_open_selection_and_fallback(monkeypatch):
    tag = "SEN-CAM-002-001"
    url = tui_tags.catalog_url(tag)
    opened = []

    def open_tab(address):
        opened.append(address)
        return True

    monkeypatch.delenv("SSH_CONNECTION", raising=False)
    monkeypatch.delenv("SSH_TTY", raising=False)
    monkeypatch.setattr(tui_tags.webbrowser, "open_new_tab", open_tab)
    assert tag in tui_tags.open_catalog_tag(tag)
    assert opened == [url]
    for value in (None, "motion", "SEN-CAM-002"):
        assert tui_tags.catalog_url(value) is None
        assert "No placement tag" in tui_tags.open_catalog_tag(value)
    monkeypatch.setenv("SSH_CONNECTION", "remote session")
    assert tui_tags.open_catalog_tag(tag) == url
    assert opened == [url]
    monkeypatch.delenv("SSH_CONNECTION")
    monkeypatch.setattr(tui_tags.webbrowser, "open_new_tab", lambda address: False)
    assert tui_tags.open_catalog_tag(tag) == url
