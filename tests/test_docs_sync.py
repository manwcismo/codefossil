import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "codefossil"
DOCS_PACKAGE = ROOT / "docs" / "codefossil"


class TestDocsSync(unittest.TestCase):
    def test_docs_package_matches_source_package(self):
        source_files = {str(p.relative_to(PACKAGE))
                        for p in PACKAGE.rglob("*.py")}
        docs_files = {str(p.relative_to(DOCS_PACKAGE))
                      for p in DOCS_PACKAGE.rglob("*.py")}
        self.assertEqual(source_files, docs_files,
                         "run scripts/sync_docs.py")
        for rel in sorted(source_files):
            self.assertEqual((PACKAGE / rel).read_bytes(),
                             (DOCS_PACKAGE / rel).read_bytes(),
                             f"docs copy of {rel} is stale; "
                             "run scripts/sync_docs.py")

    def test_index_html_package_file_list_is_complete(self):
        html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        listed = set(re.findall(r'"(codefossil/[^"]+\.py)"', html))
        actual = {"codefossil/" + str(p.relative_to(PACKAGE))
                  for p in PACKAGE.rglob("*.py")}
        self.assertEqual(listed, actual)

    def test_nojekyll_present(self):
        self.assertTrue((ROOT / "docs" / ".nojekyll").exists())


if __name__ == "__main__":
    unittest.main()
