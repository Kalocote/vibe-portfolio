"""report.py 的单元测试：解析、脱敏、生成、容错"""

import io
import logging
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import report

# 测试时静音日志：故意造的坏数据会记 WARNING，那不是测试失败
logging.disable(logging.CRITICAL)


class ParseMovesTests(unittest.TestCase):
    """测试从整理日志里提取记录"""

    def test_提取移动记录(self):
        text = (
            "=== 运行时间: 2026-12-01 21:00:00 ===\n"
            "已移动:  报告.pdf -> 文档\n"
            "已移动:  照片.jpg -> 图片\n"
        )
        self.assertEqual(
            report.parse_moves(text),
            [("报告.pdf", "文档"), ("照片.jpg", "图片")],
        )

    def test_忽略其他行(self):
        text = "=== 运行时间 ===\n已移动:  a.txt -> 文档\n处理失败: b.txt\n"
        self.assertEqual(report.parse_moves(text), [("a.txt", "文档")])

    def test_跳过缺少箭头的坏行(self):
        self.assertEqual(report.parse_moves("已移动: 坏行\n"), [])

    def test_跳过内容不完整的行(self):
        self.assertEqual(report.parse_moves("已移动:  -> 文档\n"), [])

    def test_文件名含箭头时按最后一个箭头切分(self):
        text = "已移动:  甲 -> 隐藏片段.pdf -> 文档\n"
        self.assertEqual(report.parse_moves(text), [("甲 -> 隐藏片段.pdf", "文档")])

    def test_空文本返回空列表(self):
        self.assertEqual(report.parse_moves(""), [])


class DesensitizeTests(unittest.TestCase):
    """测试真实文件名被替换"""

    def test_编号并保留扩展名(self):
        moves = [("真实 报告.pdf", "文档"), ("照片.JPG", "图片"), ("无扩展名", "其他")]
        self.assertEqual(
            report.desensitize(moves),
            [
                ("文件_01.pdf", "文档"),
                ("文件_02.JPG", "图片"),
                ("文件_03", "其他"),
            ],
        )

    def test_不保留原文件名(self):
        result = report.desensitize([("客户名单.xlsx", "文档")])
        self.assertEqual(result[0][0], "文件_01.xlsx")
        self.assertNotIn("客户名单", result[0][0])


class CountKindsTests(unittest.TestCase):
    """测试分类统计"""

    def test_按分类计数(self):
        safe_moves = [
            ("文件_01.pdf", "文档"),
            ("文件_02.docx", "文档"),
            ("文件_03.jpg", "图片"),
        ]
        self.assertEqual(report.count_kinds(safe_moves), {"文档": 2, "图片": 1})


class BuildHtmlTests(unittest.TestCase):
    """测试报告内容"""

    def test_包含总数和明细(self):
        safe_moves = [("文件_01.pdf", "文档")]
        counts = report.count_kinds(safe_moves)
        html = report.build_html(safe_moves, counts)

        self.assertIn("共整理 1 个文件", html)
        self.assertIn("文件_01.pdf", html)
        self.assertIn("文档 · 1", html)

    def test_分类名里的特殊字符要转义(self):
        safe_moves = [("文件_01.pdf", "<脚本>")]
        html = report.build_html(safe_moves, report.count_kinds(safe_moves))

        self.assertIn("&lt;脚本&gt;", html)
        self.assertNotIn("<脚本>", html)


class MainTests(unittest.TestCase):
    """测试命令行入口，用临时路径替掉真实日志和报告"""

    def test_生成脱敏报告且不泄露文件名(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            source = folder / "organize.log"
            output = folder / "report.html"
            source.write_text("已移动:  客户名单.xlsx -> 文档\n", encoding="utf-8")

            with mock.patch.object(report, "SOURCE_LOG", source), \
                 mock.patch.object(report, "REPORT_FILE", output), \
                 mock.patch.object(report, "setup_logging"), \
                 redirect_stdout(io.StringIO()):
                code = report.main()

            self.assertEqual(code, 0)
            html = output.read_text(encoding="utf-8")
            self.assertIn("文件_01.xlsx", html)
            self.assertNotIn("客户名单", html)

    def test_文件名含箭头也不会泄进报告(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            source = folder / "organize.log"
            output = folder / "report.html"
            source.write_text("已移动:  甲 -> 隐藏片段.pdf -> 文档\n", encoding="utf-8")

            with mock.patch.object(report, "SOURCE_LOG", source), \
                 mock.patch.object(report, "REPORT_FILE", output), \
                 mock.patch.object(report, "setup_logging"), \
                 redirect_stdout(io.StringIO()):
                code = report.main()

            self.assertEqual(code, 0)
            html = output.read_text(encoding="utf-8")
            self.assertIn("文件_01.pdf", html)
            self.assertNotIn("隐藏片段", html)

    def test_日志不存在时返回1(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)

            with mock.patch.object(report, "SOURCE_LOG", folder / "没有.log"), \
                 mock.patch.object(report, "REPORT_FILE", folder / "report.html"), \
                 mock.patch.object(report, "setup_logging"), \
                 redirect_stdout(io.StringIO()):
                code = report.main()

            self.assertEqual(code, 1)
            self.assertFalse((folder / "report.html").exists())


if __name__ == "__main__":
    unittest.main()
