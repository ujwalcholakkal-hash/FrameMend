import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from framemend import intact, repair, scan

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
    '+A8AAQUBAScY42YAAAAASUVORK5CYII=')


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.frame = self.folder / '0001.png'
        self.frame.write_bytes(PNG)

    def test_scan(self):
        (self.folder / '0003.png').write_bytes(PNG[:-4])
        self.assertEqual(list(scan(self.folder, 1, 3)),
                         [(2, 'missing'), (3, 'damaged')])

    def test_crc(self):
        self.frame.write_bytes(PNG[:42] + bytes([PNG[42] ^ 1]) + PNG[43:])
        self.assertFalse(intact(self.frame))

    @patch('framemend.subprocess.run')
    def test_failed_render_preserves_original(self, run):
        self.frame.write_bytes(b'broken')
        with self.assertRaises(RuntimeError):
            repair('blender', 'test.blend', self.folder, [(1, 'damaged')])
        self.assertEqual(self.frame.read_bytes(), b'broken')

    @patch('framemend.subprocess.run')
    def test_recover_and_rescan(self, run):
        def render(command, check):
            folder = Path(command[command.index('-o') + 1]).parent
            (folder / '0002.png').write_bytes(PNG)
        run.side_effect = render
        (self.folder / '0002.png').write_bytes(b'old')
        repair('blender', 'test.blend', self.folder, list(scan(self.folder, 1, 2)))
        self.assertEqual(list(scan(self.folder, 1, 2)), [])
        self.assertEqual(next(self.folder.glob('*.bak')).read_bytes(), b'old')
        self.assertEqual(run.call_count, 1)


if __name__ == '__main__':
    unittest.main()
