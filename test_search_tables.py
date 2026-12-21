"""search_tables.py 的单元测试：纯函数 + 关键容错行为"""

import io
import logging
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from openpyxl import Workbook

import search_tables
from search_tables import (
    DEFAULT_FOLDER,
    build_html,
    highlight,
    make_hit,
    parse_args,
    scan,
    search_xlsx,
)

# 测试时静音日志：故意造的坏文件会记 ERROR，那不是测试失败
logging.disable(logging.CRITICAL)


class HighlightTests(unittest.TestCase):
    """测试关键词高亮的各种边界情况"""

    def test_命中时加_mark(self):
        self.assertEqual(
            highlight("产品3 销售额", "产品3"),
            "<mark>产品3</mark> 销售额",
        )

    def test_大小写不敏感(self):
        self.assertEqual(
            highlight("Product3", "product"),
            "<mark>Product</mark>3",
        )

    def test_找不到时原样返回(self):
        self.assertEqual(highlight("产品1", "产品9"), "产品1")

    def test_html特殊字符要转义(self):
        self.assertEqual(
            highlight("<脚本>产品3", "产品3"),
            "&lt;脚本&gt;<mark>产品3</mark>",
        )

    def test_高亮内容里的特殊字符也要转义(self):
        self.assertEqual(
            highlight("a<b>c", "<b>"),
            "a<mark>&lt;b&gt;</mark>c",
        )


class MakeHitTests(unittest.TestCase):
    """测试命中记录的整理"""

    def test_整理成统一格式(self):
        hit = make_hit(
            "数据.xlsx", "1月", 4,
            ("产品", "销量"), ("产品3", 99),
            "产品3", False,
        )
        self.assertEqual(hit["file"], "数据.xlsx")
        self.assertEqual(hit["sheet"], "1月")
        self.assertEqual(hit["row"], 4)
        self.assertFalse(hit["hidden"])
        self.assertEqual(hit["pairs"], [("产品", "产品3"), ("销量", "99")])

    def test_跳过空值并保留隐藏标记(self):
        hit = make_hit(
            "数据.xlsx", "计算表", 4,
            ("产品", "备注", "销量"), ("产品3", None, ""),
            "产品3", True,
        )
        self.assertEqual(hit["pairs"], [("产品", "产品3")])
        self.assertTrue(hit["hidden"])


class BuildHtmlTests(unittest.TestCase):
    """测试两个页面各自只包含自己那组结果"""

    def setUp(self):
        self.normal = make_hit(
            "正常.xlsx", "1月", 2,
            ("产品",), ("产品3",), "产品3", False,
        )
        self.hidden = make_hit(
            "隐藏.xlsx", "计算表", 3,
            ("产品",), ("产品3",), "产品3", True,
        )

    def test_正常页只显示正常结果(self):
        html = build_html([self.normal, self.hidden], "产品3", Path("/测试"), "normal")
        self.assertIn("正常.xlsx", html)
        self.assertNotIn("隐藏.xlsx", html)
        self.assertIn("📄 正常工作表 · 1 条", html)

    def test_隐藏页只显示隐藏结果(self):
        html = build_html([self.normal, self.hidden], "产品3", Path("/测试"), "hidden")
        self.assertIn("隐藏.xlsx", html)
        self.assertNotIn("正常.xlsx", html)
        self.assertIn("🙈 隐藏工作表 · 1 条", html)

    def test_空组显示提示而不是空白(self):
        html = build_html([], "没有的词", Path("/测试"), "normal")
        self.assertIn("这一组没有找到", html)


class ScanTests(unittest.TestCase):
    """测试扫描时的容错行为"""

    def test_坏文件不中断扫描(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "正常.csv").write_text("产品,销量\n产品3,99\n", encoding="utf-8")
            (folder / "坏.csv").write_bytes(b"\xff\xfe\x00")

            hits, failed = scan(folder, "产品3")

            self.assertEqual(len(hits), 1)
            self.assertEqual(len(failed), 1)
            self.assertIn("坏.csv", failed)

    def test_跳过隐藏文件(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / ".隐藏.csv").write_text("产品\n产品3\n", encoding="utf-8")

            hits, failed = scan(folder, "产品3")

            self.assertEqual(hits, [])
            self.assertEqual(failed, [])


class XlsxSearchTests(unittest.TestCase):
    """用真实 xlsx 夹具覆盖搜索、隐藏表标记与报告归类的完整链路"""

    def make_workbook(self, folder):
        path = folder / "数据.xlsx"
        wb = Workbook()
        visible = wb.active
        visible.title = "1月"
        visible.append(["产品", "销量"])
        visible.append(["苹果", 12])
        hidden = wb.create_sheet("计算表")
        hidden.append(["项目", "数值"])
        hidden.append(["苹果", 99])
        hidden.sheet_state = "hidden"
        wb.save(path)
        wb.close()
        return path

    def test_search_xlsx_直接搜索并标记隐藏表(self):
        with tempfile.TemporaryDirectory() as d:
            hits = search_xlsx(self.make_workbook(Path(d)), "苹果")

            self.assertEqual(len(hits), 2)
            by_sheet = {h["sheet"]: h for h in hits}
            self.assertEqual(by_sheet["1月"]["row"], 2)
            self.assertFalse(by_sheet["1月"]["hidden"])
            self.assertEqual(by_sheet["1月"]["pairs"], [("产品", "苹果"), ("销量", "12")])
            self.assertEqual(by_sheet["计算表"]["row"], 2)
            self.assertTrue(by_sheet["计算表"]["hidden"])

    def test_scan_把xlsx隐藏表一起带出(self):
        with tempfile.TemporaryDirectory() as d:
            self.make_workbook(Path(d))
            hits, failed = scan(Path(d), "苹果")

            self.assertEqual(failed, [])
            self.assertEqual(len(hits), 2)
            self.assertEqual({h["hidden"] for h in hits}, {False, True})

    def test_报告按隐藏标记分成两份(self):
        with tempfile.TemporaryDirectory() as d:
            self.make_workbook(Path(d))
            hits, failed = scan(Path(d), "苹果")
            normal = build_html(hits, "苹果", Path(d), "normal")
            hidden = build_html(hits, "苹果", Path(d), "hidden")

            self.assertEqual(failed, [])
            self.assertIn("1月", normal)
            self.assertNotIn("计算表", normal)
            self.assertIn("计算表", hidden)
            self.assertNotIn("1月", hidden)

    def test_main_用真实xlsx生成两份报告(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            self.make_workbook(folder)
            with mock.patch.object(search_tables, "setup_logging"), \
                 redirect_stdout(io.StringIO()):
                code = search_tables.main(["苹果", str(folder)])

            self.assertEqual(code, 0)
            normal = (folder / search_tables.NORMAL_REPORT).read_text(encoding="utf-8")
            hidden = (folder / search_tables.HIDDEN_REPORT).read_text(encoding="utf-8")
            self.assertIn("1月", normal)
            self.assertNotIn("计算表", normal)
            self.assertIn("计算表", hidden)
            self.assertNotIn("1月", hidden)


class ParseArgsTests(unittest.TestCase):
    """测试命令行参数解析"""

    def test_省略文件夹时用默认值(self):
        args = parse_args(["产品3"])
        self.assertEqual(args.keyword, "产品3")
        self.assertEqual(args.folder, DEFAULT_FOLDER)

    def test_指定文件夹时用指定的(self):
        args = parse_args(["产品3", "~/Downloads"])
        self.assertEqual(args.keyword, "产品3")
        self.assertEqual(args.folder, Path("~/Downloads"))


class MainTests(unittest.TestCase):
    """测试命令行入口的退出码"""

    def test_普通报告写入失败时返回1(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "a.csv").write_text("产品\n产品3\n", encoding="utf-8")
            with mock.patch.object(search_tables, "setup_logging"), \
                 mock.patch.object(Path, "write_text", side_effect=OSError("只读")):
                code = search_tables.main(["产品3", str(folder)])
            self.assertEqual(code, 1)

    def test_隐藏报告写入失败时返回1(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "a.csv").write_text("产品\n产品3\n", encoding="utf-8")
            calls = []

            def fake_write_text(self, *args, **kwargs):
                calls.append(self.name)
                if self.name == search_tables.HIDDEN_REPORT:
                    raise OSError("只读")

            with mock.patch.object(search_tables, "setup_logging"), \
                 mock.patch.object(Path, "write_text", fake_write_text):
                code = search_tables.main(["产品3", str(folder)])
            self.assertEqual(code, 1)
            self.assertEqual(calls, [search_tables.NORMAL_REPORT, search_tables.HIDDEN_REPORT])

    def test_成功生成两份报告(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "a.csv").write_text("产品\n产品3\n", encoding="utf-8")
            with mock.patch.object(search_tables, "setup_logging"), \
                 redirect_stdout(io.StringIO()):
                code = search_tables.main(["产品3", str(folder)])
            self.assertEqual(code, 0)
            self.assertTrue((folder / search_tables.NORMAL_REPORT).exists())
            self.assertTrue((folder / search_tables.HIDDEN_REPORT).exists())


if __name__ == "__main__":
    unittest.main()
