import binascii
from pathlib import Path
import struct
import sys
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from verify_assets import check_png, parse_map, verify


def chunk(kind, payload):
    return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', binascii.crc32(kind + payload) & 0xffffffff)


def png():
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\0\xff\0\0\xff')) + chunk(b'IEND', b''))


class AssetTests(unittest.TestCase):
    def test_real_export(self):
        report = verify(Path(__file__).resolve().parents[1])
        self.assertEqual((report['pngs'], report['associations']), (1192, 13323))

    def test_png_corruption_and_truncation(self):
        data = png()
        check_png(data, 1)
        for broken in (data[:-1], data + b'extra', data[:40] + bytes([data[40] ^ 1]) + data[41:]):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                check_png(broken, 1)
        with self.assertRaises(ValueError):
            check_png(data, 64)

    def test_png_invalid_pixel_stream(self):
        data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(b'\x05\xff\0\0\xff')) + chunk(b'IEND', b''))
        with self.assertRaises(ValueError):
            check_png(data, 1)

    def test_map_rejects_unsafe_missing_duplicate_unknown(self):
        cases = [
            'asset "a" "../escape.png"',
            'asset "a" "icons/a.png"\nasset "a" "icons/b.png"',
            'file-name "name" "missing"',
            'asset "a" "icons/a.png"\nfile-name "NAME" "a"\nfile-name "name" "a"',
            'asset "a" "icons/a.png"\nunknown "name" "a"',
            'asset "a" "icons/a.png" trailing',
        ]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                parse_map('xide-icon-theme 1\n' + case)


if __name__ == '__main__':
    unittest.main()
