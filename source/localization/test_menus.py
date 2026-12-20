import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import build_menus as menus


class MenuTests(unittest.TestCase):
    def test_resources(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "zh-CN"
            count = menus.build(out)
            self.assertGreater(count, 0)
            with self.assertRaises(FileExistsError):
                menus.build(out)
            for path in menus.FILES:
                with self.subTest(path=path):
                    original = ET.parse(menus.ROOT / path).getroot()
                    localized = ET.parse(out / path).getroot()
                    self.assertRegex(localized.find("pluginApp").get("text"), "[一-鿿]|MG Flasher")
                    for before, after in zip(original.iter(), localized.iter()):
                        label = before.get("text")
                        if not label:
                            continue
                        value = after.attrib["text"]
                        if menus.UNITS.fullmatch(label):
                            self.assertEqual(value, label)
                        elif label != "MG Flasher":
                            self.assertRegex(value, "[一-鿿]")
                        after.set("text", label)
                    self.assertEqual(ET.tostring(original), ET.tostring(localized))

    def test_unknown_caption(self):
        with self.assertRaises(ValueError):
            menus.translate("New feature", {})


if __name__ == "__main__":
    unittest.main()
