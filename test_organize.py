"""organize.py 的单元测试：分类、移动、跳过、容错"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import organize
import report


class ClassifyTests(unittest.TestCase):
    """测试扩展名分类"""

    def test_常见扩展名(self):
        self.assertEqual(organize.classify("a.pdf"), "文档")
        self.assertEqual(organize.classify("b.xlsx"), "表格")
        self.assertEqual(organize.classify("c.heic"), "图片")

    def test_大小写不敏感(self):
        self.assertEqual(organize.classify("照片.JPG"), "图片")
        self.assertEqual(organize.classify("表格.CSV"), "表格")

    def test_不认识的扩展名归其他(self):
        self.assertEqual(organize.classify("安装包.dmg"), "其他")

    def test_没有扩展名归其他(self):
        self.assertEqual(organize.classify("README"), "其他")


class MoveOneTests(unittest.TestCase):
    """测试移动单个文件"""

    def test_移动到对应分类文件夹(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            source = folder / "报告.pdf"
            source.write_text("内容", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                result = organize.move_one(source, folder)

            self.assertEqual(result, "moved")
            self.assertFalse(source.exists())
            moved = folder / "文档" / "报告.pdf"
            self.assertTrue(moved.exists())
            self.assertEqual(moved.read_text(encoding="utf-8"), "内容")

    def test_目标已存在时跳过且保留源文件(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            target_dir = folder / "文档"
            target_dir.mkdir()
            (target_dir / "报告.pdf").write_text("旧内容", encoding="utf-8")
            source = folder / "报告.pdf"
            source.write_text("新内容", encoding="utf-8")

            output = io.StringIO()
            with redirect_stdout(output):
                result = organize.move_one(source, folder)

            self.assertEqual(result, "skipped")
            self.assertTrue(source.exists())
            self.assertIn("跳过，(已存在): 报告.pdf", output.getvalue())

    def test_移动失败时保留源文件(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            source = folder / "报告.pdf"
            source.write_text("内容", encoding="utf-8")

            output = io.StringIO()
            with mock.patch.object(organize.shutil, "move", side_effect=OSError("磁盘已满")), \
                 redirect_stdout(output):
                result = organize.move_one(source, folder)

            self.assertEqual(result, "failed")
            self.assertTrue(source.exists())
            self.assertIn("移动失败：", output.getvalue())
            self.assertIn("磁盘已满", output.getvalue())


class OrganizeTests(unittest.TestCase):
    """测试整个文件夹的整理"""

    def test_分类移动并统计数量(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "a.pdf").write_text("a", encoding="utf-8")
            (folder / "b.xlsx").write_text("b", encoding="utf-8")
            (folder / "c.dmg").write_text("c", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                stats = organize.organize(folder)

            self.assertEqual(stats, {"moved": 3, "skipped": 0, "failed": 0})
            self.assertTrue((folder / "文档" / "a.pdf").exists())
            self.assertTrue((folder / "表格" / "b.xlsx").exists())
            self.assertTrue((folder / "其他" / "c.dmg").exists())

    def test_跳过隐藏文件和普通文件夹(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / ".隐藏.pdf").write_text("x", encoding="utf-8")
            project = folder / "项目"
            project.mkdir()
            (project / "笔记.txt").write_text("x", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                stats = organize.organize(folder)

            self.assertEqual(stats, {"moved": 0, "skipped": 0, "failed": 0})
            self.assertTrue((folder / ".隐藏.pdf").exists())
            self.assertTrue((project / "笔记.txt").exists())

    def test_app目录当成一个整体移动(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            app = folder / "示例.app"
            app.mkdir()
            (app / "内容").write_text("x", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                stats = organize.organize(folder)

            self.assertEqual(stats["moved"], 1)
            self.assertTrue((folder / "应用" / "示例.app" / "内容").exists())


class MainTests(unittest.TestCase):
    """测试命令行入口"""

    def test_输出格式能被report解析(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "报告.pdf").write_text("x", encoding="utf-8")

            output = io.StringIO()
            with redirect_stdout(output):
                code = organize.main([str(folder)])

            self.assertEqual(code, 0)
            self.assertIn("已移动:  报告.pdf -> 文档", output.getvalue())
            # report.py 依赖这个格式，格式变了报告就会悄悄变空
            self.assertEqual(
                report.parse_moves(output.getvalue()),
                [("报告.pdf", "文档")],
            )

    def test_文件夹不存在时返回1(self):
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / "没有这个文件夹"

            output = io.StringIO()
            with redirect_stdout(output):
                code = organize.main([str(missing)])

            self.assertEqual(code, 1)
            self.assertIn("文件夹不存在", output.getvalue())


class ParseArgsTests(unittest.TestCase):
    """测试命令行参数解析"""

    def test_省略文件夹时用下载文件夹(self):
        args = organize.parse_args([])
        self.assertEqual(args.folder, Path.home() / "Downloads")

    def test_指定文件夹时用指定的(self):
        args = organize.parse_args(["~/下载测试"])
        self.assertEqual(args.folder, Path("~/下载测试"))


if __name__ == "__main__":
    unittest.main()
