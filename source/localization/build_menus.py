"""Build a standalone UTF-8 RHMI resource overlay. Never edit installed packages."""
import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CATALOG = Path(__file__).with_name("zh-CN.json")
APPS = ("BoostDeck WarmDeck ShiftDeck LaunchDeck SportDeck HybridDeck DPFDeck "
        "DeckAppearance Bootmod3Suite MgFlasher XDriveControl").split()
FILES = [Path("native/manifests", name + ".xml") for name in APPS]
HUD = Path("hud-deck/extended/plugin/HUDDeck.xml")
FILES.append(HUD)
UNITS = re.compile(r"(?:MPH|km/h|[0-9,]+(?:%| (?:RPM|HP|Nm))|[0-9]+–[0-9]+ (?:mph|km/h))")


def translate(text, catalog):
    if text in catalog:
        return catalog[text]
    if UNITS.fullmatch(text):
        return text
    # Keep the original region order so navigation and action IDs stay aligned.
    left, sep, right = text.partition(" - ")
    if sep and left in catalog and right in catalog:
        return catalog[left] + " 至 " + catalog[right]
    raise ValueError(f"Missing translation for {text!r}")


def build(output):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    resources = {}
    count = 0
    for path in FILES:
        tree = ET.parse(ROOT / path)
        for element in tree.iter():
            text = element.get("text")
            if text:
                translated = translate(text, catalog)
                count += translated != text
                element.set("text", translated)
        resources[path] = tree
    output.mkdir(parents=True)
    for path, tree in resources.items():
        destination = output / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        tree.write(destination, encoding="utf-8", xml_declaration=True)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for zh-CN resources")
    print(f"Localized {build(parser.parse_args().output)} captions across {len(FILES)} menus")
