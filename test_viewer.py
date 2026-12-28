import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from main import build, crop


class ViewerTests(unittest.TestCase):
    def test_region(self):
        image = Image.new('RGB', (100, 100))
        self.assertEqual(crop(image, (0, .5, 1, .75)).size, (100, 25))
        with self.assertRaises(ValueError):
            crop(image, (.7, 0, .1, 1))

    def test_rebuild_without_source(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/'sample.png'
            Image.new('RGB', (80, 50), 'navy').save(path)
            frames = [dict(path=str(path), text=text, scene='Test')
                      for text in ['hello', 'hello', '', '</script>']]
            manifest = root/'dialogue.json'
            manifest.write_text(json.dumps(dict(game='Example', session='test',
                                region=[0, 0, 1, 1], frames=frames)), encoding='utf8')
            build(manifest)
            path.rename(root/'moved.png')
            build(manifest)
            self.assertEqual((root/'dialogue.txt').read_text(encoding='utf-8-sig'),
                             '〔Test〕\nhello\n</script>')
            html = (root/'index.html').read_text(encoding='utf8')
            self.assertIn(r'\u003c/script>', html)
            self.assertIn('"ids": [0, 1]', html)
            self.assertEqual(len(list((root/'photo-data').glob('*.js'))), 4)
