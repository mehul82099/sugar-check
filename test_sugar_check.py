import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import sugar_check as sc


class CheckCase(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = sc.main(list(args))
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 2
        return code, out.getvalue(), err.getvalue()


class TestCheck(CheckCase):
    def test_single_product(self):
        code, out, err = self.run_cli("check", "Choco malt drink", "--sugar", "78", "--pack", "30", "--serving", "30")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(
            out,
            "Choco malt drink: 78 g per 100 g (high), 23.4 g in a 30 g pack = 5.9 tsp, 94% of a 25 g day\n"
            "  a 30 g serving has 23.4 g = 5.9 tsp\n"
            "  flag: NEAR ONE DAY, HIGH SUGAR\n",
        )

    def test_no_serving_line(self):
        _, out, _ = self.run_cli("check", "Salted peanuts", "--sugar", "4", "--pack", "200")
        self.assertNotIn("serving", out)
        self.assertIn("flag: LOW SUGAR", out)

    def test_over_one_day(self):
        _, out, _ = self.run_cli("check", "Biscuits", "--sugar", "16.5", "--pack", "250")
        self.assertIn("OVER ONE DAY", out)
        self.assertIn("165% of a 25 g day", out)

    def test_medium_band(self):
        _, out, _ = self.run_cli("check", "Yoghurt", "--sugar", "12", "--pack", "100")
        self.assertIn("(medium)", out)
        self.assertNotIn("HIGH SUGAR", out)
        self.assertNotIn("LOW SUGAR", out)

    def test_boundary_at_high_line(self):
        _, out, _ = self.run_cli("check", "Edge", "--sugar", "22.5", "--pack", "100")
        self.assertIn("(medium)", out)

    def test_boundary_at_low_line(self):
        _, out, _ = self.run_cli("check", "Edge", "--sugar", "5", "--pack", "100")
        self.assertIn("(low)", out)

    def test_custom_limit(self):
        _, out, _ = self.run_cli("check", "Biscuits", "--sugar", "16.5", "--pack", "250", "--limit", "50")
        self.assertIn("of a 50 g day", out)
        self.assertIn("83% of a 50 g day", out)

    def test_bad_sugar(self):
        code, _, err = self.run_cli("check", "X", "--sugar", "lots", "--pack", "30")
        self.assertEqual(code, 2)
        self.assertIn("--sugar needs a number", err)

    def test_zero_pack(self):
        code, _, err = self.run_cli("check", "X", "--sugar", "10", "--pack", "0")
        self.assertEqual(code, 2)
        self.assertIn("more than zero", err)

    def test_blank_name(self):
        code, _, err = self.run_cli("check", "  ", "--sugar", "10", "--pack", "30")
        self.assertEqual(code, 2)
        self.assertIn("needs a name", err)

    def test_rounding_half_up(self):
        self.assertEqual(sc.round1(5.85), 5.9)
        self.assertEqual(sc.round1(41.25), 41.3)
        self.assertEqual(sc.fmt(2.0), "2")


class TestShelf(CheckCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "shelf.csv")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, text):
        with io.open(self.path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def test_shelf_sorted_by_pack(self):
        self.write(
            "product,sugar_per_100g,pack_g,serving_g\n"
            "Choco malt drink,78,30,30\n"
            "Fruit yoghurt,12,100,100\n"
            "Digestive biscuits,16.5,250,25\n"
            "Salted peanuts,4,200,40\n"
            "Mango juice,13,200,200\n"
        )
        code, out, err = self.run_cli("shelf", self.path)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "shelf: 5 items, biggest sugar per pack first")
        self.assertIn("Digestive biscuits", lines[1])
        self.assertIn("Salted peanuts", lines[5])
        self.assertEqual(
            lines[6], "5 items, 1 above the 22.5 g/100 g line, 2 packs over a 25 g day, average 22.1 g per pack"
        )

    def test_missing_column(self):
        self.write("product,sugar_per_100g\nX,10\n")
        code, _, err = self.run_cli("shelf", self.path)
        self.assertEqual(code, 2)
        self.assertIn("needs a 'pack_g' column", err)

    def test_bad_row_reports_line(self):
        self.write("product,sugar_per_100g,pack_g\nX,ten,30\n")
        code, _, err = self.run_cli("shelf", self.path)
        self.assertEqual(code, 2)
        self.assertIn("line 2", err)
        self.assertIn("sugar_per_100g", err)

    def test_blank_line_skipped(self):
        self.write("product,sugar_per_100g,pack_g\nX,10,30\n\nY,20,50\n")
        code, out, _ = self.run_cli("shelf", self.path)
        self.assertEqual(code, 0)
        self.assertIn("2 items", out)

    def test_missing_file(self):
        code, _, err = self.run_cli("shelf", os.path.join(self.dir, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertIn("no file", err)

    def test_no_rows(self):
        self.write("product,sugar_per_100g,pack_g\n")
        code, _, err = self.run_cli("shelf", self.path)
        self.assertEqual(code, 2)
        self.assertIn("has no rows", err)


if __name__ == "__main__":
    unittest.main()
