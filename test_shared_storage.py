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


if __name__ == "__main__":
    unittest.main()
