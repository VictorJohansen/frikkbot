"""Open the model profile for an installed component in the frikkbot parts catalog."""
import os
import re
import webbrowser


CATALOG_URL = "https://github.com/VictorJohansen/frikkbot/blob/main/hardware/parts/catalog.md"
PLACEMENT_TAG = re.compile(r"[A-Z]{3}-[A-Z]{3}-[0-9]{3}-[0-9]{3}")


def catalog_url(tag: str | None) -> str | None:
    if not tag or not PLACEMENT_TAG.fullmatch(tag):
        return None
    model_tag = tag.rsplit("-", 1)[0]
    return f"{CATALOG_URL}#{model_tag.lower()}"


def open_catalog_tag(tag: str | None) -> str:
    """Return the URL for manual opening when no local desktop is available."""
    url = catalog_url(tag)
    if url is None:
        return "No placement tag for this resource."
    if not (os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_TTY")):
        try:
            if webbrowser.open_new_tab(url):
                return f"Opened {tag} in the parts catalog."
        except (webbrowser.Error, OSError):
            pass
    return url
