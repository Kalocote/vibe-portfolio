"""双仓同源部署的共享脚本卫生检查：防止主题与存储键格式各自漂移"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class SharedStorageTests(unittest.TestCase):
    def test_theme_文件头注明双仓同源互通(self):
        head = "\n".join((ROOT / "theme.js").read_text(encoding="utf-8").splitlines()[:3])
        for token in ("同源", "vibe-todo", "vibe-portfolio"):
            with self.subTest(token=token):
                self.assertIn(token, head)

    def test_CI_门禁比对独立站_theme_js(self):
        yaml = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
        self.assertIn("raw.githubusercontent.com/Kalocote/vibe-todo/main/theme.js", yaml)
        self.assertIn("diff -u", yaml)

    def test_Pages_自有_workflow_使用_Node_24_action(self):
        yaml = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        for token in ("actions/checkout@v7", "actions/upload-pages-artifact@v5",
                      "actions/deploy-pages@v5"):
            with self.subTest(token=token):
                self.assertIn(token, yaml)
        self.assertNotIn("actions/upload-artifact@v4", yaml)


if __name__ == "__main__":
    unittest.main()
