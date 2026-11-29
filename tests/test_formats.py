import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class FormatBattery(unittest.TestCase):
    def test_every_price_size_colour_brand_and_category_format_parses(self):
        import io, contextlib
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "stress"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            import formats  # noqa: F401  (runs the battery on import)
        self.assertNotIn("FAIL", buf.getvalue(), buf.getvalue())


if __name__ == "__main__":
    unittest.main()
