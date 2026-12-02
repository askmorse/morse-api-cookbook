"""Offline tests for generate.py: run it on a fixture in a scratch copy of the repo.

    python -m unittest discover -s tests -p "test_*.py"
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixture-models.json"


class GenerateTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        shutil.copy(ROOT / "generate.py", self.dir)
        shutil.copy(ROOT / "README.md", self.dir)
        (self.dir / "models" / "gone").mkdir(parents=True)
        (self.dir / "models" / "gone" / "retired-uncensored.md").write_text("old page")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_generate(self):
        out = subprocess.run(
            [sys.executable, "generate.py", "--from", str(FIXTURE)],
            cwd=self.dir, capture_output=True, text=True, check=True,
        )
        return out.stdout

    def pages(self):
        return sorted(p.relative_to(self.dir / "models").as_posix() for p in (self.dir / "models").rglob("*.md"))

    def test_only_current_uncensored_chat_models_get_pages(self):
        self.run_generate()
        self.assertEqual(self.pages(), ["lab-a/model-one-uncensored.md", "lab-b/model-two-uncensored.md"])

    def test_pages_for_models_no_longer_listed_are_removed(self):
        self.run_generate()
        self.assertFalse((self.dir / "models" / "gone").exists())

    def test_rerun_is_stable(self):
        self.run_generate()
        first = {p: (self.dir / "models" / p).read_text() for p in self.pages()}
        readme = (self.dir / "README.md").read_text()
        self.run_generate()
        self.assertEqual(first, {p: (self.dir / "models" / p).read_text() for p in self.pages()})
        self.assertEqual(readme, (self.dir / "README.md").read_text())

    def test_readme_table_lists_each_model_once(self):
        self.run_generate()
        readme = (self.dir / "README.md").read_text()
        self.assertEqual(readme.count("| [Model One Uncensored](models/lab-a/model-one-uncensored.md)"), 1)
        self.assertEqual(readme.count("| [Model Two Uncensored](models/lab-b/model-two-uncensored.md)"), 1)
        self.assertNotIn("Old Uncensored", readme)
        self.assertNotIn("lab-a/model-one`", readme)

    def test_page_content(self):
        self.run_generate()
        page = (self.dir / "models" / "lab-a" / "model-one-uncensored.md").read_text()
        self.assertIn("(https://trymorse.ai/inference/models/lab-a/model-one-uncensored?src=gh-morse-cookbook)", page)
        self.assertNotIn("[trymorse.ai/inference/models/lab-a/model-one-uncensored?src", page)  # shown text stays plain
        self.assertIn("1M tokens (1,048,576)", page)
        self.assertIn("| Input | text, image |", page)
        self.assertIn("| Privacy tiers | Private, TEE |", page)
        self.assertIn('"reasoning_effort": "none"', page)  # the model's lightest effort, from the list
        self.assertIn("min_privacy", page)  # it runs on Private and TEE, so the page shows the floor
        for lang in ("```sh", "```python", "```ts"):
            self.assertIn(lang, page)
        self.assertIn("https://inference.trymorse.ai/v1", page)
        self.assertIn("MORSE_API_KEY", page)

    def test_model_without_efforts_or_tee(self):
        self.run_generate()
        page = (self.dir / "models" / "lab-b" / "model-two-uncensored.md").read_text()
        self.assertNotIn("reasoning_effort", page)
        self.assertNotIn("min_privacy", page)
        self.assertIn("| Input | text |", page)
        self.assertIn("| Tool calling | no |", page)

    def test_no_host_names_anywhere(self):
        self.run_generate()
        text = (self.dir / "README.md").read_text() + "".join(
            (self.dir / "models" / p).read_text() for p in self.pages()
        )
        self.assertNotIn("hostco-zeta", text)
        self.assertNotIn("Lab A", text)


if __name__ == "__main__":
    unittest.main()
