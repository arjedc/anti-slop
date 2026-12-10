"""python -m unittest test_slop_check  (run from this folder)"""
import os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slop_check as sc


def rules(path, text):
    return [h[3] for h in sc.scan_lines(path, list(enumerate(text.splitlines(), 1)))]


class Writing(unittest.TestCase):
    def test_filler(self):
        self.assertIn("filler word", rules("a.md", "We delve into it."))

    def test_leverage_noun_ok(self):
        self.assertEqual(rules("a.md", "The highest-leverage fix is caching."), [])

    def test_opener(self):
        self.assertIn("sycophantic opener/closer", rules("a.md", "Great question! Here it is."))

    def test_hedge(self):
        self.assertIn("hedging", rules("a.md", "It's worth noting that this may break."))

    def test_not_just(self):
        self.assertIn("'not just X, it's Y'", rules("a.md", "It's not just a tool, it's a movement."))

    def test_emoji_bullet(self):
        self.assertIn("emoji bullet/header", rules("a.md", "- \U0001F680 Fast"))

    def test_chatbot(self):
        self.assertIn("chatbot framing", rules("a.md", "Let's dive into the code."))

    def test_one_dash_ok_two_flagged(self):
        self.assertEqual(rules("a.md", "Fast — really."), [])
        self.assertIn("em dash overuse (>1 per paragraph)", rules("a.md", "A — b — c."))

    def test_list_items_separate_paragraphs(self):
        self.assertEqual(rules("a.md", "- a — one\n- b — two"), [])

    def test_clean_prose(self):
        self.assertEqual(rules("a.md", "Uploads retry 3 times, then show an error."), [])


class Code(unittest.TestCase):
    def test_banner(self):
        self.assertIn("section banner comment", rules("a.js", "// ===== Helpers ====="))

    def test_step(self):
        self.assertIn("step narration comment", rules("a.py", "# Step 1: load"))

    def test_emoji_log(self):
        self.assertIn("emoji in log/string", rules("a.js", 'console.log("✅ ok")'))

    def test_identifier_not_prose(self):
        # slop words in identifiers are not prose
        self.assertEqual(rules("a.ts", "const robustLeverageSeamless = 1;"), [])

    def test_url_not_comment(self):
        self.assertEqual(rules("a.js", 'const u = "http://x.com";'), [])

    def test_placeholder(self):
        self.assertIn("placeholder", rules("a.py", "# TODO: implement"))

    def test_ignore_pragma(self):
        self.assertEqual(rules("a.py", "# Step 1: load  slop-ignore"), [])

    def test_over_commented(self):
        src = "\n".join(f"// set x{i}\nx{i} = {i};" for i in range(25))
        self.assertTrue(any(r.startswith("over-commented") for r in rules("a.js", src)))


class FalsePositives(unittest.TestCase):
    # all found in real repos during the sweep
    def test_finance_leverage(self):
        self.assertEqual(rules("a.ts", "// at high leverage the margin cushion shrinks"), [])
        self.assertEqual(rules("a.ts", "// a leveraged position"), [])

    def test_leverage_verb_still_flagged(self):
        self.assertIn("filler word", rules("a.md", "We leverage your data."))

    def test_acme_in_tests(self):
        self.assertEqual(rules("backend/tests/test_auth.py", 'name = "Acme Inc"'), [])
        self.assertEqual(rules("seed.py", 'name = "Acme Corp"'), [])
        self.assertIn("placeholder content", rules("src/Login.tsx", '<p>Acme Corp</p>'))

    def test_django_manager(self):
        self.assertEqual(rules("models.py", "class UserManager(BaseUserManager):"), [])


class UI(unittest.TestCase):
    def test_gradient(self):
        self.assertIn("default purple gradient", rules("a.tsx", '<div className="bg-gradient-to-r from-purple-600 to-pink-500">'))

    def test_hero(self):
        self.assertIn("stock hero copy", rules("a.html", "<h1>Unlock the power of AI</h1>"))

    def test_lorem(self):
        self.assertIn("placeholder content", rules("a.html", "<p>Lorem ipsum dolor</p>"))


class CLI(unittest.TestCase):
    def run_cli(self, args, stdin=None):
        return subprocess.run([sys.executable, os.path.join(HERE, "slop_check.py"), *args],
                              input=stdin, capture_output=True, text=True, encoding="utf-8")

    def test_diff_only_added_lines(self):
        diff = ("--- a/x.md\n+++ b/x.md\t2026-01-01\n@@ -1,2 +1,2 @@\n"
                "-We delve deep.\n+We dig in.\n context\n@@ -10 +10,2 @@\n+Seamless sync.\n")
        r = self.run_cli(["-"], diff)
        self.assertIn("x.md:10: warn: filler word", r.stdout)
        self.assertNotIn("delve", r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_clean_exit_zero(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write("Plain text.\n")
        self.assertEqual(self.run_cli([f.name]).returncode, 0)
        os.unlink(f.name)


class Folders(unittest.TestCase):
    def test_scans_folder_and_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "node_modules"))
            for sub in ("a.md", os.path.join("node_modules", "b.md")):
                with open(os.path.join(d, sub), "w") as f:
                    f.write("We delve into it." + chr(10))
            self.assertEqual(list(sc.expand([d])), [os.path.join(d, "a.md")])


if __name__ == "__main__":
    unittest.main()
