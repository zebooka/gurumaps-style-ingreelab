import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "generate-dark-colors.py"
spec = importlib.util.spec_from_file_location("generate_dark_colors", SCRIPT)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


class ColorTests(unittest.TestCase):
    def test_decode_and_encode(self):
        for color, rgba, encoded in (
            ("f", [15, 15, 15, 255], "0F0F0F"),
            ("abc", [170, 187, 204, 255], "AABBCC"),
            ("abcd", [170, 187, 204, 221], "AABBCCDD"),
            ("123456", [18, 52, 86, 255], "123456"),
            ("12345678", [18, 52, 86, 120], "12345678"),
        ):
            with self.subTest(color=color):
                self.assertEqual(generator.decode_color(color), rgba)
                self.assertEqual(generator.encode_color(rgba), encoded)

        for color in ("12", "12345", "1234567"):
            with self.subTest(color=color), self.assertRaises(ValueError):
                generator.decode_color(color)

    def test_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / SCRIPT.name).write_bytes(SCRIPT.read_bytes())
            style = root / "style"
            style.mkdir()
            (style / "colors.mapcss").write_bytes(
                b"a: #ffffff; // l: 0\r\n"
                b"b: #1234; // S: 0\r\n"
                b"c: #abcdef; // c: #12345678\r\n"
                b"d: #abcdef; // unchanged\r\n"
            )
            result = subprocess.run(
                [sys.executable, str(root / SCRIPT.name)],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                (style / "colors_dark.mapcss").read_bytes(),
                b"a: #000000; // l: 0\r\n"
                b"b: #CCDDEE44; // S: 0\r\n"
                b"c: #12345678; // c: #12345678\r\n"
                b"d: #abcdef; // unchanged\r\n",
            )
            self.assertIn("| Light    | Function    | Dark     |", result.stdout)
            self.assertIn("| abcdef   | c:#12345678 | 12345678 |", result.stdout)


if __name__ == "__main__":
    unittest.main()
