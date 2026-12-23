"""The steal library and the director, as they ship: whole, readable without pictures, and never written to."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
STEAL = ROOT / "library" / "steal"
PARTS = ROOT / "skills" / "design-director" / "kit" / "parts"


def ddr(home, *args, cwd=None):
    env = {**os.environ, "DDR_HOME": str(home)}
    env.pop("DD_LIBRARY", None)
    return subprocess.run([sys.executable, str(ROOT / "tools" / "ddr.py"), *args], env=env, cwd=cwd or home, capture_output=True, text=True)


class Shipped(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = pathlib.Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_every_entry_is_whole(self):
        r = ddr(self.home, "library", "check", "--no-pictures")
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertGreater(len(list((STEAL / "refs").glob("*.json"))), 250)

    def test_best_reads_with_no_pictures_and_says_who_it_is_for(self):
        r = ddr(self.home, "library", "best", "--for", "operator", "--kind", "table", "-n", "3")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("use it when:", r.stdout)

    def test_start_prints_the_reader_the_playbook_and_a_hand(self):
        r = ddr(self.home, "direct", "start", "--kind", "landing", "--for", "brand-founder", "--ask", "a front page", "--seed", "4")
        self.assertEqual(r.returncode, 0, r.stderr)
        for want in ("Asks:", "# How the best do web", "# Your hand (seed 4)", "no picture means no design"):
            self.assertIn(want, r.stdout)

    def test_your_vote_goes_in_your_home_and_not_in_the_repo(self):
        rid = sorted((STEAL / "refs").glob("*.json"))[0].stem
        before = (STEAL / "refs" / f"{rid}.json").read_bytes()
        code = f"import sys; sys.path.insert(0, {str(ROOT / 'tools')!r}); import library; library.vote({rid!r}, 'loved', 'yes'); print([e['yours']['words'] for e in library.load() if e.get('yours')])"
        env = {**os.environ, "DDR_HOME": str(self.home)}
        env.pop("DD_LIBRARY", None)
        r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "['yes']", r.stderr)
        self.assertEqual((STEAL / "refs" / f"{rid}.json").read_bytes(), before)
        self.assertTrue((self.home / "steal" / "refs" / f"{rid}.json").is_file())

    def test_readers_agree_everywhere(self):
        tax = json.loads((STEAL / "taxonomy.json").read_text())
        heads = set(re.findall(r"^## ([a-z-]+)", (ROOT / "skills/design-director/AUDIENCES.md").read_text(), re.M))
        self.assertEqual(heads, set(tax["audiences"]))
        books = {p.stem for p in (ROOT / "skills/design-director/playbooks").glob("*.md")}
        self.assertEqual(books, set(tax["kinds"]))
        page = (ROOT / "tools" / "gallery.html").read_text()
        for who in tax["audiences"]:
            self.assertRegex(page, rf"['{{ ]{who}'?: '")

    def test_every_working_piece_is_there_and_stands_alone(self):
        rows = json.loads((PARTS / "parts.json").read_text())
        self.assertGreater(len(rows), 15)
        self.assertEqual({r["slug"] for r in rows}, {p.stem for p in PARTS.glob("*.html")})
        for r in rows:
            html = (PARTS / f"{r['slug']}.html").read_text()
            self.assertTrue((PARTS / f"{r['slug']}.jpg").is_file(), r["slug"])
            for src in re.findall(r"""(?:src|href)=["']([^"'#$]+)["']|url\(["']?([^"')$]+)""", html):
                src = src[0] or src[1]
                if not re.match(r"data:|https?:|blob:|mailto:|#|%23", src):
                    self.assertTrue((PARTS / src).is_file(), f"{r['slug']} needs {src}")


if __name__ == "__main__":
    unittest.main()
