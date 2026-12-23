"""style.css 的卫生检查：作品站不再保留待办清单的死样式"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class CssHygieneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (ROOT / "style.css").read_text(encoding="utf-8")

    def test_不含待办清单专属规则(self):
        for selector in ("body.todo-page", ".todo-head", ".app-layout", ".add-panel",
                         ".task-list", ".sidebar-foot", "[data-tab="):
            with self.subTest(selector=selector):
                self.assertNotIn(selector, self.css)

    def test_保留作品站实际使用的样式(self):
        for selector in (".topbar", ".hero", ".feature", ".intro-list", ".data-table"):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.css)

    def test_没有未被页面或脚本使用的class_id选择器(self):
        no_comments = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        selectors = "\n".join(part[part.rfind("}") + 1:] for part in no_comments.split("{"))
        tokens = sorted(set(re.findall(r"[.#]([A-Za-z][\w-]*)", selectors)))
        sources = "\n".join(
            p.read_text(encoding="utf-8", errors="ignore")
            for p in ROOT.iterdir()
            if p.suffix in (".html", ".js")
        )
        unused = [t for t in tokens if not re.search(rf"(?<![\w-]){re.escape(t)}(?![\w-])", sources)]
        self.assertEqual(unused, [])


if __name__ == "__main__":
    unittest.main()
